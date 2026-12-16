from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app.db import SessionLocal
from app.models import ShowSeat

from .conftest import headers

ALICE, BOB = headers("alice-0001"), headers("bob-00002")


def _a_movie_show(client):
    movie = client.get("/api/titles", params={"kind": "movie", "status": "now"}).json()[0]
    venues = client.get(f"/api/titles/{movie['id']}/shows").json()
    return movie, venues[0]["shows"][0]["id"]


def _free(client, show_id, n):
    seats = client.get(f"/api/shows/{show_id}/seats").json()["seats"]
    return [s["label"] for s in seats if s["status"] == "available"][:n]


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_sections_and_search(client):
    now = client.get("/api/titles", params={"kind": "movie", "status": "now"}).json()
    upcoming = client.get("/api/titles", params={"kind": "movie", "status": "upcoming"}).json()
    assert now and upcoming
    assert all(not t["is_upcoming"] for t in now) and all(t["is_upcoming"] for t in upcoming)
    assert client.get("/api/titles", params={"kind": "music"}).json()
    assert client.get("/api/titles", params={"kind": "comedy"}).json()
    hits = client.get("/api/titles", params={"q": "neon"}).json()
    assert [t["name"] for t in hits] == ["Neon Monsoon"]
    assert client.get("/api/titles", params={"q": "tamil"}).json()[0]["language"] == "Tamil"


def test_theatres_and_timings_include_map_coordinates(client):
    movie, _ = _a_movie_show(client)
    venues = client.get(f"/api/titles/{movie['id']}/shows").json()
    v = venues[0]["venue"]
    assert v["address"] and isinstance(v["lat"], float) and isinstance(v["lng"], float)
    slot = venues[0]["shows"][0]
    assert slot["seats_left"] <= slot["total_seats"]


def test_hold_freezes_seats_for_others(client):
    _, show_id = _a_movie_show(client)
    seats = _free(client, show_id, 2)
    r = client.post(f"/api/shows/{show_id}/hold", json={"seats": seats}, headers=ALICE)
    assert r.status_code == 200, r.text
    assert r.json()["seats"] == sorted(seats)

    # Bob sees them as held, and cannot take them.
    bob_view = {s["label"]: s for s in client.get(f"/api/shows/{show_id}/seats", headers=BOB).json()["seats"]}
    assert all(bob_view[lbl]["status"] == "held" and not bob_view[lbl]["mine"] for lbl in seats)
    r = client.post(f"/api/shows/{show_id}/hold", json={"seats": seats[:1]}, headers=BOB)
    assert r.status_code == 409 and r.json()["detail"]["taken"] == seats[:1]

    # Alice sees them as hers with an expiry ~2 minutes out.
    alice = client.get(f"/api/shows/{show_id}/seats", headers=ALICE).json()
    exp = datetime.fromisoformat(alice["my_hold_expires_at"])
    assert timedelta(seconds=100) < exp - datetime.now(UTC) <= timedelta(seconds=120)
    # Changing the selection keeps the same deadline (no extending the 2 minutes by re-clicking).
    r = client.post(f"/api/shows/{show_id}/hold", json={"seats": seats[:1]}, headers=ALICE)
    assert datetime.fromisoformat(r.json()["expires_at"]) == exp
    view = {s["label"]: s["status"] for s in client.get(f"/api/shows/{show_id}/seats").json()["seats"]}
    assert view[seats[1]] == "available"
    client.delete(f"/api/shows/{show_id}/hold", headers=ALICE)


def test_expired_hold_is_released_and_cannot_be_paid(client):
    _, show_id = _a_movie_show(client)
    seats = _free(client, show_id, 2)
    assert client.post(f"/api/shows/{show_id}/hold", json={"seats": seats}, headers=ALICE).status_code == 200

    # Simulate the 2 minutes passing.
    with SessionLocal() as db:
        db.execute(
            update(ShowSeat)
            .where(ShowSeat.show_id == show_id, ShowSeat.label.in_(seats))
            .values(hold_expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
        db.commit()

    r = client.post(
        "/api/bookings",
        json={
            "show_id": show_id,
            "customer_name": "Alice",
            "card_number": "4242424242424242",
        },
        headers=ALICE,
    )
    assert r.status_code == 410
    view = {s["label"]: s["status"] for s in client.get(f"/api/shows/{show_id}/seats").json()["seats"]}
    assert all(view[lbl] == "available" for lbl in seats)
    # And Bob can now take them.
    assert client.post(f"/api/shows/{show_id}/hold", json={"seats": seats}, headers=BOB).status_code == 200
    client.delete(f"/api/shows/{show_id}/hold", headers=BOB)


def test_booking_disables_seats_and_returns_ticket(client):
    movie, show_id = _a_movie_show(client)
    seats = _free(client, show_id, 3)
    hold = client.post(f"/api/shows/{show_id}/hold", json={"seats": seats}, headers=ALICE).json()
    r = client.post(
        "/api/bookings",
        json={
            "show_id": show_id,
            "customer_name": "Alice",
            "customer_email": "a@example.com",
            "card_number": "4242 4242 4242 4242",
        },
        headers=ALICE,
    )
    assert r.status_code == 201, r.text
    b = r.json()
    assert (
        b["code"].startswith("TKT-")
        and b["ticket_count"] == 3
        and b["seats"] == sorted(seats, key=lambda lbl: (lbl[0], int(lbl[1:])))
    )
    assert b["amount"] == hold["amount"]
    assert b["show"]["title"]["name"] == movie["name"]

    view = {s["label"]: s["status"] for s in client.get(f"/api/shows/{show_id}/seats").json()["seats"]}
    assert all(view[lbl] == "booked" for lbl in seats)
    assert (
        client.post(f"/api/shows/{show_id}/hold", json={"seats": seats[:1]}, headers=BOB).status_code == 409
    )
    assert client.get(f"/api/bookings/{b['code']}").json()["id"] == b["id"]
    assert [x["code"] for x in client.get("/api/bookings", headers=ALICE).json()][0] == b["code"]


def test_declined_payment_keeps_hold(client):
    _, show_id = _a_movie_show(client)
    seats = _free(client, show_id, 1)
    client.post(f"/api/shows/{show_id}/hold", json={"seats": seats}, headers=BOB)
    r = client.post(
        "/api/bookings",
        json={
            "show_id": show_id,
            "customer_name": "Bob",
            "card_number": "4000000000000000",
        },
        headers=BOB,
    )
    assert r.status_code == 402
    mine = [s for s in client.get(f"/api/shows/{show_id}/seats", headers=BOB).json()["seats"] if s["mine"]]
    assert [s["label"] for s in mine] == seats
    client.delete(f"/api/shows/{show_id}/hold", headers=BOB)


def test_concurrent_holds_only_one_wins(client):
    _, show_id = _a_movie_show(client)
    seat = _free(client, show_id, 1)
    users = [headers(f"racer-{i:04d}") for i in range(8)]
    with ThreadPoolExecutor(8) as pool:
        codes = list(
            pool.map(
                lambda h: (
                    client.post(f"/api/shows/{show_id}/hold", json={"seats": seat}, headers=h).status_code
                ),
                users,
            )
        )
    assert codes.count(200) == 1 and codes.count(409) == 7


def test_rating_upsert(client):
    movie, _ = _a_movie_show(client)
    before = movie["rating_count"]
    r1 = client.post(f"/api/titles/{movie['id']}/ratings", json={"stars": 5}, headers=ALICE).json()
    r2 = client.post(f"/api/titles/{movie['id']}/ratings", json={"stars": 3}, headers=ALICE).json()
    assert r1["rating_count"] == r2["rating_count"] == before + 1 and r2["my_rating"] == 3
    assert client.get(f"/api/titles/{movie['id']}", headers=ALICE).json()["my_rating"] == 3
    assert (
        client.post(f"/api/titles/{movie['id']}/ratings", json={"stars": 6}, headers=ALICE).status_code == 422
    )
    upcoming = client.get("/api/titles", params={"status": "upcoming"}).json()[0]
    assert (
        client.post(f"/api/titles/{upcoming['id']}/ratings", json={"stars": 4}, headers=ALICE).status_code
        == 400
    )


def test_requires_user_header(client):
    _, show_id = _a_movie_show(client)
    assert client.post(f"/api/shows/{show_id}/hold", json={"seats": ["A1"]}).status_code == 422


def test_cities_filter_titles_and_shows(client):
    assert client.get("/api/cities").json() == ["Bengaluru", "Hyderabad"]
    for city in ("Hyderabad", "Bengaluru"):
        now = client.get("/api/titles", params={"kind": "movie", "status": "now", "city": city}).json()
        assert now
        venues = client.get(f"/api/titles/{now[0]['id']}/shows", params={"city": city}).json()
        assert venues and all(v["venue"]["city"] == city for v in venues)
    upcoming = client.get("/api/titles", params={"status": "upcoming", "city": "Hyderabad"}).json()
    assert upcoming  # upcoming titles stay listed in every city
    assert (
        client.get("/api/titles", params={"kind": "music", "status": "now", "city": "Nowhere"}).json() == []
    )


def test_telugu_titles_and_language_filter(client):
    assert "Telugu" in client.get("/api/languages").json()
    telugu = client.get(
        "/api/titles", params={"language": "telugu", "kind": "movie", "status": "now", "city": "Hyderabad"}
    ).json()
    assert len(telugu) >= 5 and all(t["language"] == "Telugu" for t in telugu)
    # Telugu films get 3 Hyderabad cinemas each.
    venues = client.get(f"/api/titles/{telugu[0]['id']}/shows", params={"city": "Hyderabad"}).json()
    assert len(venues) == 3
