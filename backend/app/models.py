"""Database schema.

titles      - anything you can buy a ticket for: movies, music shows, stand-up comedy (kind)
venues      - theatres / auditoriums with address + lat/lng for the Google Maps view
shows       - one screening/performance of a title at a venue at a time
show_seats  - one row per seat per show; status drives seat freezing (feature 4/5)
bookings    - a paid booking; its `code` is encoded in the QR ticket (feature 6)
ratings     - one rating per user per title (feature 8)
"""

import enum
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class TitleKind(enum.StrEnum):
    movie = "movie"
    music = "music"
    comedy = "comedy"


class SeatStatus(enum.StrEnum):
    available = "available"
    held = "held"  # frozen for one user until hold_expires_at
    booked = "booked"  # paid, permanently disabled


class BookingStatus(enum.StrEnum):
    confirmed = "confirmed"
    cancelled = "cancelled"


class Title(Base):
    __tablename__ = "titles"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[TitleKind] = mapped_column(Enum(TitleKind, name="title_kind"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    tagline: Mapped[str | None] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    genres: Mapped[str] = mapped_column(String(200), default="")  # comma separated
    language: Mapped[str] = mapped_column(String(50), default="English")
    duration_min: Mapped[int] = mapped_column(Integer, default=120)
    certificate: Mapped[str] = mapped_column(String(10), default="UA")
    release_date: Mapped[date] = mapped_column(Date, index=True)
    poster_url: Mapped[str | None] = mapped_column(String(500))
    accent: Mapped[str] = mapped_column(String(40), default="#7c3aed,#ec4899")  # poster gradient
    cast_info: Mapped[str | None] = mapped_column(String(300))  # cast / artist / comedian

    shows: Mapped[list["Show"]] = relationship(back_populates="title")
    ratings: Mapped[list["Rating"]] = relationship(back_populates="title")


class Venue(Base):
    __tablename__ = "venues"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    address: Mapped[str] = mapped_column(String(400))
    city: Mapped[str] = mapped_column(String(100), index=True)
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    seat_rows: Mapped[int] = mapped_column(Integer, default=10)
    seats_per_row: Mapped[int] = mapped_column(Integer, default=14)


class Show(Base):
    __tablename__ = "shows"

    id: Mapped[int] = mapped_column(primary_key=True)
    title_id: Mapped[int] = mapped_column(ForeignKey("titles.id", ondelete="CASCADE"), index=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="CASCADE"), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    screen: Mapped[str] = mapped_column(String(50), default="Screen 1")
    format: Mapped[str] = mapped_column(String(20), default="2D")
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    premium_price: Mapped[float] = mapped_column(Numeric(10, 2))  # last rows

    title: Mapped[Title] = relationship(back_populates="shows")
    venue: Mapped[Venue] = relationship()
    seats: Mapped[list["ShowSeat"]] = relationship(back_populates="show", cascade="all, delete-orphan")


class ShowSeat(Base):
    __tablename__ = "show_seats"
    __table_args__ = (
        UniqueConstraint("show_id", "label", name="uq_show_seat"),
        Index("ix_show_seats_hold", "show_id", "status", "hold_expires_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(8))  # e.g. "C7"
    row: Mapped[str] = mapped_column(String(3))
    number: Mapped[int] = mapped_column(Integer)
    tier: Mapped[str] = mapped_column(String(20), default="regular")  # regular | premium
    status: Mapped[SeatStatus] = mapped_column(
        Enum(SeatStatus, name="seat_status"), default=SeatStatus.available
    )
    held_by: Mapped[str | None] = mapped_column(String(64))
    hold_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id", ondelete="SET NULL"))

    show: Mapped[Show] = relationship(back_populates="seats")


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_email: Mapped[str | None] = mapped_column(String(200))
    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id"))
    ticket_count: Mapped[int] = mapped_column(Integer)
    seat_labels: Mapped[str] = mapped_column(String(300))  # "C7,C8"
    amount: Mapped[float] = mapped_column(Numeric(10, 2))
    payment_ref: Mapped[str] = mapped_column(String(64))
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status"), default=BookingStatus.confirmed
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    show: Mapped[Show] = relationship()


class Rating(Base):
    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("title_id", "user_id", name="uq_rating_user_title"),
        CheckConstraint("stars BETWEEN 1 AND 5", name="ck_rating_stars"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title_id: Mapped[int] = mapped_column(ForeignKey("titles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(String(64))
    stars: Mapped[int] = mapped_column(Integer)
    review: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    title: Mapped[Title] = relationship(back_populates="ratings")
