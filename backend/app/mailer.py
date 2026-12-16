"""Booking confirmation email.

With SMTP_HOST set (e.g. Gmail: smtp.gmail.com, port 587, an App Password) the ticket is
sent for real. Without it, the email is saved as an .eml file in MAIL_OUTBOX_DIR so it can
be opened in any mail app during development.

Sending runs as a FastAPI background task after the booking is committed, so a slow or
failing mail server never blocks or breaks a booking.
"""

import html
import io
import json
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path
from zoneinfo import ZoneInfo

import segno

from .config import get_settings
from .schemas import BookingOut

log = logging.getLogger("cinevibe.mail")
IST = ZoneInfo("Asia/Kolkata")


def qr_payload(b: BookingOut) -> str:
    """Same content as the QR on the ticket page, so a gate scanner reads either."""
    s = b.show
    return json.dumps(
        {
            "code": b.code,
            "title": s.title.name,
            "venue": s.venue.name,
            "screen": s.screen,
            "starts_at": s.starts_at.isoformat(),
            "seats": b.seats,
            "people": b.ticket_count,
            "name": b.customer_name,
        },
        separators=(",", ":"),
    )


def _qr_png(data: str) -> bytes:
    buf = io.BytesIO()
    segno.make(data, error="m").save(buf, kind="png", scale=6, border=2, dark="#0b0a14")
    return buf.getvalue()


def maps_link(b: BookingOut) -> str:
    v = b.show.venue
    return f"https://www.google.com/maps/dir/?api=1&destination={v.lat},{v.lng}&travelmode=driving"


def build_ticket_email(b: BookingOut) -> EmailMessage:
    cfg = get_settings()
    s, t, v = b.show, b.show.title, b.show.venue
    when = s.starts_at.astimezone(IST)
    date_txt = when.strftime("%a, %d %b %Y")
    time_txt = when.strftime("%I:%M %p").lstrip("0")
    seats = ", ".join(b.seats)
    people = f"{b.ticket_count} {'person' if b.ticket_count == 1 else 'people'}"
    ticket_url = f"{cfg.public_web_url.rstrip('/')}/ticket/{b.code}"
    maps = maps_link(b)
    # Mail apps need an absolute https image; local /posters/*.svg won't render in email.
    poster = t.poster_url if (t.poster_url or "").startswith("http") else None

    msg = EmailMessage()
    msg["Subject"] = f"Your tickets for {t.name} · {date_txt}, {time_txt} · {b.code}"
    msg["From"] = formataddr((cfg.mail_from_name, cfg.smtp_from or cfg.smtp_user or "tickets@cinevibe.local"))
    msg["To"] = formataddr((b.customer_name, b.customer_email or ""))

    msg.set_content(
        f"Hi {b.customer_name},\n\n"
        f"Your booking is confirmed.\n\n"
        f"{t.name}\n{date_txt} at {time_txt} (IST)\n{v.name}, {s.screen} ({s.format})\n"
        f"{v.address}\nSeats: {seats} ({people})\nAmount paid: Rs {b.amount:,.0f}\n"
        f"Booking code: {b.code}\n\nYour ticket and QR code: {ticket_url}\n"
        f"Directions: {maps}\n\nShow the QR code at the entrance. Enjoy the show!\nCineVibe\n"
    )

    qr_cid = make_msgid(domain="cinevibe.local")
    e = html.escape
    poster_cell = (
        f'<td width="140" valign="top" style="padding:0 18px 0 0">'
        f'<img src="{e(poster)}" width="140" alt="{e(t.name)} poster" '
        f'style="display:block;width:140px;border-radius:12px"></td>'
        if poster
        else ""
    )

    def row(label: str, value: str) -> str:
        return (
            f'<tr><td style="padding:6px 0;color:#7fa3b5;font-size:13px;width:110px">{label}</td>'
            f'<td style="padding:6px 0;color:#eaf6ff;font-size:15px;font-weight:600">{value}</td></tr>'
        )

    msg.add_alternative(
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head>
<body style="margin:0;padding:0;background:#050d14;font-family:Segoe UI,Helvetica,Arial,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#050d14;padding:24px 12px">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0"
  style="max-width:600px;width:100%;background:#0b1a26;border-radius:20px;overflow:hidden">
  <tr><td style="height:6px;background:linear-gradient(90deg,#22e1ff,#3dffa2,#c6ff3d,#ffb020,#ff7a3d);
    background-color:#22e1ff"></td></tr>
  <tr><td style="padding:26px 28px 6px">
    <div style="font-size:22px;font-weight:800;color:#3dffa2">CineVibe</div>
    <div style="font-size:15px;color:#7fa3b5;margin-top:4px">Hi {
            e(b.customer_name)
        }, your booking is confirmed.</div>
  </td></tr>
  <tr><td style="padding:18px 28px">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
      {poster_cell}
      <td valign="top">
        <div style="font-size:24px;line-height:1.15;font-weight:800;color:#ffffff">{e(t.name)}</div>
        <div style="font-size:13px;color:#7fa3b5;margin:6px 0 12px">
          {e(t.language)} · {e(t.certificate)} · {e(s.format)}</div>
        <table role="presentation" cellpadding="0" cellspacing="0">
          {row("Date", e(date_txt))}
          {row("Time", e(time_txt) + " IST")}
          {
            row(
                "Theatre",
                e(v.name)
                + "<br><span style='font-weight:400;font-size:13px;color:#9fc0cf'>"
                + e(v.address)
                + "</span>",
            )
        }
          {row("Screen", e(s.screen))}
          {row("Seats", e(seats))}
          {row("People", e(people))}
          {row("Paid", f"&#8377;{b.amount:,.0f}")}
        </table>
      </td>
    </tr></table>
  </td></tr>
  <tr><td align="center" style="padding:8px 28px 4px">
    <div style="background:#ffffff;border-radius:16px;display:inline-block;padding:12px">
      <img src="cid:{qr_cid[1:-1]}" width="200" height="200" alt="Ticket QR code" style="display:block">
    </div>
    <div style="font-size:20px;letter-spacing:3px;font-weight:800;color:#c6ff3d;margin-top:12px">{
            e(b.code)
        }</div>
    <div style="font-size:13px;color:#7fa3b5;margin-top:4px">Show this QR code at the entrance</div>
  </td></tr>
  <tr><td align="center" style="padding:20px 28px 28px">
    <a href="{
            e(ticket_url)
        }" style="display:inline-block;background:#3dffa2;color:#04121b;text-decoration:none;
      font-weight:700;padding:12px 22px;border-radius:999px;margin:4px">View ticket</a>
    <a href="{e(maps)}" style="display:inline-block;background:#12293a;color:#22e1ff;text-decoration:none;
      font-weight:700;padding:12px 22px;border-radius:999px;margin:4px;border:1px solid #22e1ff">Get directions</a>
  </td></tr>
  <tr><td style="padding:14px 28px 22px;border-top:1px solid #16324a;font-size:12px;color:#5d8195">
    Demo booking from the CineVibe app. Payment ref {e(b.payment_ref)}.
  </td></tr>
</table>
</td></tr></table>
</body></html>""",
        subtype="html",
    )
    msg.get_payload()[1].add_related(
        _qr_png(qr_payload(b)), maintype="image", subtype="png", cid=qr_cid, filename=f"{b.code}.png"
    )
    return msg


def deliver(msg: EmailMessage, code: str) -> None:
    """Send via SMTP, or save to the outbox folder when SMTP isn't configured."""
    cfg = get_settings()
    try:
        if not cfg.smtp_host:
            out = Path(cfg.mail_outbox_dir)
            out.mkdir(parents=True, exist_ok=True)
            path = out / f"{code}.eml"
            path.write_bytes(bytes(msg))
            log.info("SMTP not configured; saved ticket email to %s", path.resolve())
            return
        ctx = ssl.create_default_context()
        if cfg.smtp_port == 465:
            server: smtplib.SMTP = smtplib.SMTP_SSL(cfg.smtp_host, cfg.smtp_port, timeout=20, context=ctx)
        else:
            server = smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=20)
            server.starttls(context=ctx)
        with server:
            if cfg.smtp_user:
                server.login(cfg.smtp_user, cfg.smtp_password)
            server.send_message(msg)
        log.info("Sent ticket email for %s", code)
    except Exception:  # never let email problems affect a confirmed booking
        log.exception("Could not send ticket email for %s", code)


def send_ticket_email(b: BookingOut) -> None:
    if not b.customer_email:
        return
    try:
        msg = build_ticket_email(b)
    except Exception:
        log.exception("Could not build ticket email for %s", b.code)
        return
    deliver(msg, b.code)
