import re

from fastapi import Header, HTTPException

_USER_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def user_id(
    x_user_id: str = Header(..., description="Guest id the web app stores in localStorage"),
) -> str:
    """Identifies the browser/user. Swap for real auth (JWT) later without touching the routes."""
    if not _USER_RE.match(x_user_id):
        raise HTTPException(400, "Invalid X-User-Id header")
    return x_user_id


def optional_user_id(x_user_id: str | None = Header(None)) -> str | None:
    return x_user_id if x_user_id and _USER_RE.match(x_user_id) else None
