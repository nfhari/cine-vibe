import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..db import get_db
from ..deps import user_id
from ..mailer import send_ticket_email
from ..models import Booking, SeatStatus, Show
from ..schemas import BookingOut, BookingRequest
from ..seats import active_hold
from .shows import _get_show, show_out

router = APIRouter(prefix="/api/bookings", tags=["bookings"])

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I confusion on printed tickets


def _code() -> str:
    return "TKT-" + "".join(secrets.choice(_ALPHABET) for _ in range(8))


def booking_out(b: Booking) -> BookingOut:
    return BookingOut(
        id=b.id,
        code=b.code,
        customer_name=b.customer_name,
        customer_email=b.customer_email,
        ticket_count=b.ticket_count,
        seats=b.seat_labels.split(","),
        amount=float(b.amount),
        payment_ref=b.payment_ref,
        status=b.status.value,
        created_at=b.created_at,
        show=show_out(b.show),
    )


@router.post("", response_model=BookingOut, status_code=201)
def create_booking(
    body: BookingRequest,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    uid: str = Depends(user_id),
):
    """Mock payment + confirm. Only succeeds while the user's 2-minute hold is still alive."""
    show = _get_show(db, body.show_id)
    seats = active_hold(db, body.show_id, uid)  # SELECT ... FOR UPDATE
    if not seats:
        db.rollback()
        raise HTTPException(410, "Your seat hold expired. Please pick your seats again.")

    digits = "".join(c for c in body.card_number if c.isdigit())
    if len(digits) < 12 or digits.endswith("0000"):  # ...0000 simulates a declined card for demos
        db.rollback()
        raise HTTPException(402, "Payment declined")

    amount = sum(float(show.premium_price if s.tier == "premium" else show.price) for s in seats)
    booking = Booking(
        code=_code(),
        user_id=uid,
        customer_name=body.customer_name,
        customer_email=body.customer_email,
        show_id=show.id,
        ticket_count=len(seats),
        seat_labels=",".join(s.label for s in seats),
        amount=amount,
        payment_ref="MOCK-" + secrets.token_hex(6).upper(),
    )
    db.add(booking)
    db.flush()
    for s in seats:  # feature 4: paid seats become permanently disabled
        s.status, s.booking_id, s.hold_expires_at = SeatStatus.booked, booking.id, None
    db.commit()
    db.refresh(booking)
    booking.show = show
    out = booking_out(booking)
    background.add_task(send_ticket_email, out)  # runs after the response is sent
    return out


def _q():
    return select(Booking).options(
        joinedload(Booking.show).joinedload(Show.title),
        joinedload(Booking.show).joinedload(Show.venue),
    )


@router.get("", response_model=list[BookingOut])
def my_bookings(db: Session = Depends(get_db), uid: str = Depends(user_id)):
    rows = db.scalars(_q().where(Booking.user_id == uid).order_by(Booking.created_at.desc())).all()
    return [booking_out(b) for b in rows]


@router.get("/{code}", response_model=BookingOut)
def get_booking(code: str, db: Session = Depends(get_db)):
    """Used by the ticket page and by a gate scanner reading the QR code."""
    b = db.scalar(_q().where(Booking.code == code.upper()))
    if not b:
        raise HTTPException(404, "Booking not found")
    return booking_out(b)
