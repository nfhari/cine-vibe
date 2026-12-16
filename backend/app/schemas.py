from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .models import SeatStatus, TitleKind


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class VenueOut(ORM):
    id: int
    name: str
    address: str
    city: str
    lat: float
    lng: float


class TitleOut(ORM):
    id: int
    kind: TitleKind
    name: str
    tagline: str | None
    genres: list[str]
    language: str
    duration_min: int
    certificate: str
    release_date: date
    poster_url: str | None
    accent: list[str]
    cast_info: str | None
    avg_rating: float | None = None
    rating_count: int = 0
    is_upcoming: bool = False
    next_show_at: datetime | None = None

    @field_validator("genres", mode="before")
    @classmethod
    def _split_genres(cls, v):
        return [g.strip() for g in v.split(",") if g.strip()] if isinstance(v, str) else v

    @field_validator("accent", mode="before")
    @classmethod
    def _split_accent(cls, v):
        return v.split(",") if isinstance(v, str) else v


class TitleDetail(TitleOut):
    description: str | None
    my_rating: int | None = None
    show_dates: list[date] = []


class ShowSlot(ORM):
    id: int
    starts_at: datetime
    screen: str
    format: str
    price: float
    premium_price: float
    seats_left: int
    total_seats: int


class VenueShows(BaseModel):
    venue: VenueOut
    shows: list[ShowSlot]


class ShowOut(ORM):
    id: int
    starts_at: datetime
    screen: str
    format: str
    price: float
    premium_price: float
    title: TitleOut
    venue: VenueOut


class SeatOut(ORM):
    label: str
    row: str
    number: int
    tier: str
    status: SeatStatus
    mine: bool = False


class SeatMap(BaseModel):
    show_id: int
    rows: list[str]
    seats_per_row: int
    seats: list[SeatOut]
    my_hold_expires_at: datetime | None
    server_time: datetime
    hold_seconds: int


class HoldRequest(BaseModel):
    seats: list[str] = Field(min_length=1, max_length=10)


class HoldOut(BaseModel):
    show_id: int
    seats: list[str]
    expires_at: datetime
    server_time: datetime
    amount: float


class BookingRequest(BaseModel):
    show_id: int
    customer_name: str = Field(min_length=1, max_length=120)
    customer_email: EmailStr | None = None
    card_number: str = Field(min_length=12, max_length=19, description="Mock payment only")


class BookingOut(ORM):
    id: int
    code: str
    customer_name: str
    customer_email: str | None
    ticket_count: int
    seats: list[str]
    amount: float
    payment_ref: str
    status: str
    created_at: datetime
    show: ShowOut


class RatingIn(BaseModel):
    stars: int = Field(ge=1, le=5)
    review: str | None = Field(default=None, max_length=500)


class RatingOut(BaseModel):
    title_id: int
    my_rating: int
    avg_rating: float
    rating_count: int
