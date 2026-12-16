"""Seat freezing (features 4 & 5).

A seat moves available -> held (frozen for one user, 2 minutes) -> booked (after payment).
Every transition is a single conditional UPDATE, so two users racing for the same seat
cannot both win: Postgres row locks make the second UPDATE re-check its WHERE clause
after the first commits, and it matches zero rows.

Expired holds need no background worker (which serverless hosts like Vercel can't run):
a held seat whose hold_expires_at has passed is treated as available everywhere, and
expired rows are swept back to `available` whenever a show's seat map is read.
"""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from .config import get_settings
from .models import SeatStatus, ShowSeat


def now() -> datetime:
    return datetime.now(UTC)


def _free_condition(at: datetime):
    return or_(
        ShowSeat.status == SeatStatus.available,
        and_(ShowSeat.status == SeatStatus.held, ShowSeat.hold_expires_at <= at),
    )


def release_expired(db: Session, show_id: int) -> int:
    res = db.execute(
        update(ShowSeat)
        .where(
            ShowSeat.show_id == show_id,
            ShowSeat.status == SeatStatus.held,
            ShowSeat.hold_expires_at <= now(),
        )
        .values(status=SeatStatus.available, held_by=None, hold_expires_at=None)
    )
    return res.rowcount


def release_user_holds(db: Session, show_id: int, user_id: str) -> int:
    res = db.execute(
        update(ShowSeat)
        .where(
            ShowSeat.show_id == show_id,
            ShowSeat.status == SeatStatus.held,
            ShowSeat.held_by == user_id,
        )
        .values(status=SeatStatus.available, held_by=None, hold_expires_at=None)
    )
    return res.rowcount


def hold_seats(db: Session, show_id: int, user_id: str, labels: list[str]) -> datetime:
    """Atomically freeze `labels` for `user_id`. All-or-nothing; raises 409 if any is taken."""
    labels = sorted({lbl.strip().upper() for lbl in labels})
    settings = get_settings()
    if len(labels) > settings.max_tickets_per_booking:
        raise HTTPException(400, f"You can book at most {settings.max_tickets_per_booking} seats")

    existing = set(
        db.scalars(select(ShowSeat.label).where(ShowSeat.show_id == show_id, ShowSeat.label.in_(labels)))
    )
    unknown = set(labels) - existing
    if unknown:
        raise HTTPException(400, f"Unknown seats: {', '.join(sorted(unknown))}")

    t = now()
    # Changing the selection keeps the original deadline, so re-clicking can't extend the 2 minutes.
    current = db.scalar(
        select(func.min(ShowSeat.hold_expires_at)).where(
            ShowSeat.show_id == show_id,
            ShowSeat.status == SeatStatus.held,
            ShowSeat.held_by == user_id,
            ShowSeat.hold_expires_at > t,
        )
    )
    expires = current or t + timedelta(seconds=settings.seat_hold_seconds)
    try:
        # A user holds one selection per show at a time: drop their previous one first.
        release_user_holds(db, show_id, user_id)
        res = db.execute(
            update(ShowSeat)
            .where(
                ShowSeat.show_id == show_id,
                ShowSeat.label.in_(labels),
                _free_condition(t),
            )
            .values(status=SeatStatus.held, held_by=user_id, hold_expires_at=expires)
        )
        if res.rowcount != len(labels):
            db.rollback()
            taken = db.scalars(
                select(ShowSeat.label).where(
                    ShowSeat.show_id == show_id,
                    ShowSeat.label.in_(labels),
                    ~_free_condition(now()),
                )
            ).all()
            raise HTTPException(
                409,
                detail={
                    "message": "Some seats were just taken by someone else",
                    "taken": sorted(taken),
                },
            )
        db.commit()
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise
    return expires


def active_hold(db: Session, show_id: int, user_id: str) -> list[ShowSeat]:
    return list(
        db.scalars(
            select(ShowSeat)
            .where(
                ShowSeat.show_id == show_id,
                ShowSeat.status == SeatStatus.held,
                ShowSeat.held_by == user_id,
                ShowSeat.hold_expires_at > now(),
            )
            .order_by(ShowSeat.row, ShowSeat.number)
            .with_for_update()
        )
    )
