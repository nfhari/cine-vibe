from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..config import get_settings
from ..db import get_db
from ..deps import optional_user_id, user_id
from ..models import SeatStatus, Show, ShowSeat
from ..schemas import HoldOut, HoldRequest, SeatMap, SeatOut, ShowOut, TitleOut
from ..seats import hold_seats, now, release_expired, release_user_holds

router = APIRouter(prefix="/api/shows", tags=["shows"])


def _get_show(db: Session, show_id: int) -> Show:
    show = db.scalar(
        select(Show).options(joinedload(Show.title), joinedload(Show.venue)).where(Show.id == show_id)
    )
    if not show:
        raise HTTPException(404, "Show not found")
    return show


def show_out(show: Show) -> ShowOut:
    return ShowOut(
        id=show.id,
        starts_at=show.starts_at,
        screen=show.screen,
        format=show.format,
        price=float(show.price),
        premium_price=float(show.premium_price),
        title=TitleOut.model_validate(show.title),
        venue=show.venue,
    )


@router.get("/{show_id}", response_model=ShowOut)
def get_show(show_id: int, db: Session = Depends(get_db)):
    return show_out(_get_show(db, show_id))


@router.get("/{show_id}/seats", response_model=SeatMap)
def seat_map(
    show_id: int,
    db: Session = Depends(get_db),
    uid: str | None = Depends(optional_user_id),
):
    """Live seat map. The web app polls this every few seconds so frozen seats show up for everyone."""
    show = _get_show(db, show_id)
    if release_expired(db, show_id):
        db.commit()
    seats = db.scalars(
        select(ShowSeat).where(ShowSeat.show_id == show_id).order_by(ShowSeat.row, ShowSeat.number)
    ).all()
    out, my_exp = [], None
    for s in seats:
        mine = bool(uid) and s.status == SeatStatus.held and s.held_by == uid
        if mine:
            my_exp = s.hold_expires_at
        out.append(
            SeatOut(
                label=s.label,
                row=s.row,
                number=s.number,
                tier=s.tier,
                status=s.status,
                mine=mine,
            )
        )
    return SeatMap(
        show_id=show_id,
        rows=sorted({s.row for s in seats}),
        seats_per_row=show.venue.seats_per_row,
        seats=out,
        my_hold_expires_at=my_exp,
        server_time=now(),
        hold_seconds=get_settings().seat_hold_seconds,
    )


@router.post("/{show_id}/hold", response_model=HoldOut)
def hold(
    show_id: int,
    body: HoldRequest,
    db: Session = Depends(get_db),
    uid: str = Depends(user_id),
):
    """Feature 4/5: freeze the chosen seats for this user for 2 minutes."""
    show = _get_show(db, show_id)
    if show.starts_at <= now():
        raise HTTPException(400, "This show has already started")
    expires = hold_seats(db, show_id, uid, body.seats)
    held = db.scalars(
        select(ShowSeat).where(
            ShowSeat.show_id == show_id,
            ShowSeat.held_by == uid,
            ShowSeat.status == SeatStatus.held,
        )
    ).all()
    amount = sum(float(show.premium_price if s.tier == "premium" else show.price) for s in held)
    return HoldOut(
        show_id=show_id,
        seats=sorted(s.label for s in held),
        expires_at=expires,
        server_time=now(),
        amount=amount,
    )


@router.delete("/{show_id}/hold", status_code=204)
def release(show_id: int, db: Session = Depends(get_db), uid: str = Depends(user_id)):
    release_user_holds(db, show_id, uid)
    db.commit()
    return Response(status_code=204)
