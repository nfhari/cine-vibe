from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://app:app@localhost:5432/moviebooking"
    seat_hold_seconds: int = 120  # feature 5: release unpaid seats after 2 minutes
    max_tickets_per_booking: int = 10
    cors_origins: str = "http://localhost:5273,http://localhost:5274"
    seed_demo_data: bool = True
    tmdb_api_key: str = ""
    # Booking confirmation email. Leave SMTP_HOST empty to save emails to MAIL_OUTBOX_DIR.
    smtp_host: str = ""
    smtp_port: int = 587  # 587 = STARTTLS, 465 = SSL
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""  # defaults to SMTP_USER
    mail_from_name: str = "CineVibe Tickets"
    mail_outbox_dir: str = "outbox"
    public_web_url: str = "http://localhost:5273"  # used for the "View ticket" link  # optional: real films via `python -m app.tmdb_sync`

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
