import email
from email import policy

from app import mailer
from app.config import get_settings

from .conftest import headers
from .test_api import _a_movie_show, _free

CAROL = headers("carol-0003")


def _book(client, email_addr):
    _, show_id = _a_movie_show(client)
    seats = _free(client, show_id, 2)
    assert client.post(f"/api/shows/{show_id}/hold", json={"seats": seats}, headers=CAROL).status_code == 200
    r = client.post(
        "/api/bookings",
        json={
            "show_id": show_id,
            "customer_name": "Carol",
            "customer_email": email_addr,
            "card_number": "4242424242424242",
        },
        headers=CAROL,
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_booking_emails_ticket_to_outbox_without_smtp(client, _mail_outbox):
    b = _book(client, "carol@example.com")
    path = _mail_outbox / f"{b['code']}.eml"
    assert path.exists()
    msg = email.message_from_bytes(path.read_bytes(), policy=policy.default)
    assert b["code"] in msg["Subject"] and msg["To"] == "Carol <carol@example.com>"
    html = msg.get_body(("html",)).get_content()
    for s in b["seats"]:
        assert s in html
    assert b["show"]["venue"]["name"] in html and "google.com/maps/dir" in html
    assert f"/ticket/{b['code']}" in html and "2 people" in html
    qr = [p for p in msg.walk() if p.get_content_type() == "image/png"]
    assert len(qr) == 1 and qr[0].get_content()[:4] == b"\x89PNG"
    assert f"cid:{qr[0]['Content-ID'][1:-1]}" in html
    assert b["code"] in msg.get_body(("plain",)).get_content()


def test_no_email_address_means_no_email(client, _mail_outbox):
    b = _book(client, None)
    assert not (_mail_outbox / f"{b['code']}.eml").exists()


def test_smtp_send_and_failure_never_breaks_booking(client, monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            assert (host, port) == ("smtp.example.com", 587)

        def starttls(self, context):
            pass

        def login(self, user, pw):
            assert (user, pw) == ("me@example.com", "app-pass")

        def send_message(self, msg):
            sent.append(msg)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    cfg = get_settings()
    for k, v in {
        "smtp_host": "smtp.example.com",
        "smtp_user": "me@example.com",
        "smtp_password": "app-pass",
    }.items():
        monkeypatch.setattr(cfg, k, v)
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    b = _book(client, "carol@example.com")
    assert len(sent) == 1 and b["code"] in sent[0]["Subject"]
    assert "me@example.com" in sent[0]["From"]

    def broken(*a, **k):
        raise OSError("mail server down")

    monkeypatch.setattr(mailer.smtplib, "SMTP", broken)
    assert _book(client, "carol@example.com")["code"].startswith("TKT-")  # booking still succeeds
