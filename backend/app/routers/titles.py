from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import optional_user_id, user_id
from ..models import Rating, SeatStatus, Show, ShowSeat, Title, TitleKind, Venue
from ..schemas import (
    RatingIn,
    RatingOut,
    ShowSlot,
    TitleDetail,
    TitleOut,
    VenueOut,
    VenueShows,
)
from ..seats import now

router = APIRouter(prefix="/api/titles", tags=["titles"])


def _rating_stats(db: Session, title_ids: list[int]) -> dict[int, tuple[float, int]]:
    if not title_ids:
        return {}
    rows = db.execute(
        select(Rating.title_id, func.avg(Rating.stars), func.count(Rating.id))
        .where(Rating.title_id.in_(title_ids))
        .group_by(Rating.title_id)
    ).all()
    return {tid: (round(float(avg), 1), cnt) for tid, avg, cnt in rows}


def _next_shows(db: Session, title_ids: list[int], city: str | None = None) -> dict[int, datetime]:
    if not title_ids:
        return {}
    stmt = select(Show.title_id, func.min(Show.starts_at)).where(
        Show.title_id.in_(title_ids), Show.starts_at > now()
    )
    if city:
        stmt = stmt.join(Venue, Venue.id == Show.venue_id).where(Venue.city.ilike(city))
    return dict(db.execute(stmt.group_by(Show.title_id)).all())


def _to_out(t: Title, stats, nxt, cls=TitleOut, **extra):
    avg, cnt = stats.get(t.id, (None, 0))
    return cls.model_validate(t).model_copy(
        update={
            "avg_rating": avg,
            "rating_count": cnt,
            "is_upcoming": t.release_date > date.today(),
            "next_show_at": nxt.get(t.id),
            **extra,
        }
    )


@router.get("", response_model=list[TitleOut])
def list_titles(
    kind: TitleKind | None = None,
    status: Literal["now", "upcoming"] | None = Query(
        None, description="now = running, upcoming = not released yet"
    ),
    q: str | None = Query(None, max_length=100, description="Search name, genre, language or cast"),
    city: str | None = Query(None, max_length=100, description="Only titles playing in this city"),
    language: str | None = Query(None, max_length=50, description="e.g. Telugu, Hindi"),
    db: Session = Depends(get_db),
):
    stmt = select(Title)
    if language:
        stmt = stmt.where(Title.language.ilike(language))
    if city:
        # Playing in the city, or not released yet (upcoming titles have no shows to filter on).
        in_city = (
            select(Show.title_id)
            .join(Venue, Venue.id == Show.venue_id)
            .where(Venue.city.ilike(city), Show.starts_at > now())
        )
        stmt = stmt.where(or_(Title.id.in_(in_city), Title.release_date > date.today()))
    if kind:
        stmt = stmt.where(Title.kind == kind)
    today = date.today()
    if status == "now":
        stmt = stmt.where(Title.release_date <= today).order_by(Title.release_date.desc())
    elif status == "upcoming":
        stmt = stmt.where(Title.release_date > today).order_by(Title.release_date)
    else:
        stmt = stmt.order_by(Title.release_date.desc())
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Title.name.ilike(like),
                Title.genres.ilike(like),
                Title.language.ilike(like),
                Title.cast_info.ilike(like),
            )
        )
    titles = db.scalars(stmt).all()
    ids = [t.id for t in titles]
    stats, nxt = _rating_stats(db, ids), _next_shows(db, ids, city)
    return [_to_out(t, stats, nxt) for t in titles]


def _get_title(db: Session, title_id: int) -> Title:
    t = db.get(Title, title_id)
    if not t:
        raise HTTPException(404, "Title not found")
    return t


@router.get("/{title_id}", response_model=TitleDetail)
def get_title(
    title_id: int,
    db: Session = Depends(get_db),
    uid: str | None = Depends(optional_user_id),
):
    t = _get_title(db, title_id)
    my = None
    if uid:
        my = db.scalar(select(Rating.stars).where(Rating.title_id == title_id, Rating.user_id == uid))
    starts = db.scalars(
        select(Show.starts_at)
        .where(Show.title_id == title_id, Show.starts_at > now())
        .order_by(Show.starts_at)
    ).all()
    dates = sorted({s.astimezone(UTC).date() for s in starts})
    return _to_out(
        t,
        _rating_stats(db, [t.id]),
        _next_shows(db, [t.id]),
        TitleDetail,
        my_rating=my,
        show_dates=dates,
    )


@router.get("/{title_id}/shows", response_model=list[VenueShows])
def title_shows(
    title_id: int,
    on: date | None = Query(None, description="Day (UTC) to list; defaults to every upcoming show"),
    city: str | None = None,
    db: Session = Depends(get_db),
):
    """Feature 2: theatres and timings where this title is playing."""
    _get_title(db, title_id)
    stmt = (
        select(Show, Venue)
        .join(Venue, Venue.id == Show.venue_id)
        .where(Show.title_id == title_id, Show.starts_at > now())
        .order_by(Venue.name, Show.starts_at)
    )
    if on:
        start = datetime.combine(on, time.min, tzinfo=UTC)
        stmt = stmt.where(Show.starts_at >= start, Show.starts_at < start + timedelta(days=1))
    if city:
        stmt = stmt.where(Venue.city.ilike(city))
    rows = db.execute(stmt).all()

    show_ids = [s.id for s, _ in rows]
    free: dict[int, int] = defaultdict(int)
    total: dict[int, int] = defaultdict(int)
    if show_ids:
        t = now()
        for sid, status, exp, cnt in db.execute(
            select(
                ShowSeat.show_id,
                ShowSeat.status,
                ShowSeat.hold_expires_at,
                func.count(),
            )
            .where(ShowSeat.show_id.in_(show_ids))
            .group_by(ShowSeat.show_id, ShowSeat.status, ShowSeat.hold_expires_at)
        ):
            total[sid] += cnt
            if status == SeatStatus.available or (status == SeatStatus.held and exp and exp <= t):
                free[sid] += cnt

    grouped: dict[int, VenueShows] = {}
    for show, venue in rows:
        vs = grouped.setdefault(venue.id, VenueShows(venue=VenueOut.model_validate(venue), shows=[]))
        vs.shows.append(
            ShowSlot(
                id=show.id,
                starts_at=show.starts_at,
                screen=show.screen,
                format=show.format,
                price=float(show.price),
                premium_price=float(show.premium_price),
                seats_left=free[show.id],
                total_seats=total[show.id],
            )
        )
    return list(grouped.values())


@router.post("/{title_id}/ratings", response_model=RatingOut)
def rate_title(
    title_id: int,
    body: RatingIn,
    db: Session = Depends(get_db),
    uid: str = Depends(user_id),
):
    """Feature 8: one rating per user per title; rating again updates it."""
    t = _get_title(db, title_id)
    if t.release_date > date.today():
        raise HTTPException(400, "You can rate once it has been released")
    r = db.scalar(select(Rating).where(Rating.title_id == title_id, Rating.user_id == uid))
    if r:
        r.stars, r.review = body.stars, body.review
    else:
        db.add(Rating(title_id=title_id, user_id=uid, stars=body.stars, review=body.review))
    db.commit()
    avg, cnt = _rating_stats(db, [title_id])[title_id]
    return RatingOut(title_id=title_id, my_rating=body.stars, avg_rating=avg, rating_count=cnt)


cities_router = APIRouter(prefix="/api", tags=["titles"])


@cities_router.get("/languages", response_model=list[str])
def list_languages(db: Session = Depends(get_db)):
    return list(db.scalars(select(Title.language).distinct().order_by(Title.language)))


@cities_router.get("/cities", response_model=list[str])
def list_cities(db: Session = Depends(get_db)):
    return list(db.scalars(select(Venue.city).distinct().order_by(Venue.city)))
