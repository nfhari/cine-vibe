"""Replace the fictional films with real ones from TMDB (themoviedb.org).

    python -m app.tmdb_sync            # fetch real films and reload the demo data

Needs a free TMDB key in backend/.env as TMDB_API_KEY: either the "API Key" (v3) or the
"API Read Access Token" (v4) from https://www.themoviedb.org/settings/api.

Films come from TMDB's India release calendar: what released in the last few weeks is
"now showing", what releases in the next few months is "upcoming". Posters are TMDB's
official artwork. Music and stand-up shows are demo listings headlined by real performers,
with the performer's TMDB photo as the poster. Theatres and showtimes stay demo data.
This reloads the database, so existing bookings are cleared.
"""

import sys
from datetime import date, timedelta

import httpx

from .config import get_settings
from .seed import seed

API = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/w500"
REGION = "IN"

LANGS = {"te": "Telugu", "hi": "Hindi", "kn": "Kannada", "ta": "Tamil", "ml": "Malayalam", "en": "English"}
# How many films per language: (now showing, upcoming)
QUOTA = {"te": (8, 3), "hi": (5, 2), "kn": (4, 2), "ta": (4, 2), "ml": (3, 1), "en": (5, 2)}
NOW_WINDOW_DAYS = 45
UPCOMING_WINDOW_DAYS = 120

# Accent pairs from the Aurora palette, used only where the UI needs a colour per title.
# Music and stand-up shows headlined by real performers; the poster is their TMDB profile
# photo. The shows themselves are demo listings, not real events.
# (kind, performer, language, genres, minutes, certificate, days from today it opens)
PERFORMERS = [
    ("music", "Devi Sri Prasad", "Telugu", "Film music,Live", 210, "U", -30),
    ("music", "S. Thaman", "Telugu", "Film music,Live", 200, "U", -30),
    ("music", "Sid Sriram", "Telugu", "Playback,Live", 180, "U", -30),
    ("music", "Arijit Singh", "Hindi", "Bollywood,Live", 180, "U", -30),
    ("music", "Shreya Ghoshal", "Hindi", "Bollywood,Live", 180, "U", -30),
    ("music", "Anirudh Ravichander", "Tamil", "Film music,Live", 200, "U", -30),
    ("music", "Vijay Prakash", "Kannada", "Playback,Live", 170, "U", -30),
    ("music", "A.R. Rahman", "Multi", "Film music,Orchestral", 210, "U", 12),
    ("comedy", "Zakir Khan", "Hindi", "Stand-up,Storytelling", 80, "UA", -30),
    ("comedy", "Anubhav Singh Bassi", "Hindi", "Stand-up,Storytelling", 80, "A", -30),
    ("comedy", "Kenny Sebastian", "English", "Stand-up,Observational", 75, "UA", -30),
    ("comedy", "Biswa Kalyan Rath", "English", "Stand-up,Observational", 75, "A", -30),
    ("comedy", "Danish Sait", "Kannada", "Stand-up,Characters", 80, "UA", -30),
    ("comedy", "Abish Mathew", "English", "Stand-up,Crowd work", 75, "A", 7),
]
PROFILE_IMG = "https://image.tmdb.org/t/p/h632"

ACCENTS = ["#22e1ff,#3dffa2", "#3dffa2,#c6ff3d", "#ffb020,#ff7a3d", "#c6ff3d,#22e1ff", "#ff7a3d,#ffd23f"]


class TmdbError(RuntimeError):
    pass


def make_client(key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    key = key.strip()
    if key.startswith("eyJ"):  # v4 read access token (a JWT)
        headers, params = {"Authorization": f"Bearer {key}"}, {}
    else:
        headers, params = {}, {"api_key": key}
    return httpx.Client(base_url=API, headers=headers, params=params, timeout=20, transport=transport)


def _get(client: httpx.Client, path: str, **params) -> dict:
    r = client.get(path, params=params)
    if r.status_code == 401:
        raise TmdbError("TMDB rejected the key (401). Check TMDB_API_KEY in backend/.env.")
    r.raise_for_status()
    return r.json()


def _discover(client: httpx.Client, lang: str, start: date, end: date, want: int) -> list[dict]:
    out: list[dict] = []
    for page in (1, 2):
        data = _get(
            client,
            "/discover/movie",
            region=REGION,
            with_original_language=lang,
            with_release_type="2|3",  # theatrical releases
            **{"release_date.gte": start.isoformat(), "release_date.lte": end.isoformat()},
            sort_by="popularity.desc",
            include_adult="false",
            page=page,
        )
        out += [m for m in data.get("results", []) if m.get("poster_path")]
        if len(out) >= want or page >= data.get("total_pages", 1):
            break
    return out[:want]


def _india_release(details: dict) -> tuple[date | None, str | None]:
    """India theatrical release date and certificate, if TMDB has them."""
    for country in details.get("release_dates", {}).get("results", []):
        if country.get("iso_3166_1") != REGION:
            continue
        rels = sorted(
            (r for r in country.get("release_dates", []) if r.get("type") in (2, 3)),
            key=lambda r: r["release_date"],
        )
        cert = next(
            (r["certification"] for r in country.get("release_dates", []) if r.get("certification")), None
        )
        when = date.fromisoformat(rels[0]["release_date"][:10]) if rels else None
        return when, cert
    return None, None


def _to_title(details: dict, lang: str, i: int) -> dict:
    released, cert = _india_release(details)
    released = released or date.fromisoformat(details["release_date"])
    cast = [c["name"] for c in details.get("credits", {}).get("cast", [])[:3]]
    return {
        "kind": "movie",
        "name": details["title"][:200],
        "tagline": (details.get("tagline") or None) and details["tagline"][:300],
        "description": details.get("overview") or None,
        "genres": ",".join(g["name"] for g in details.get("genres", [])[:3])[:200],
        "language": LANGS[lang],
        "duration_min": details.get("runtime") or 140,
        "certificate": (cert or "UA")[:10],
        "release_date": released,
        "poster_url": IMG + details["poster_path"],
        "accent": ACCENTS[i % len(ACCENTS)],
        "cast_info": ", ".join(cast)[:300] or None,
    }


def fetch_movies(client: httpx.Client, today: date | None = None) -> list[dict]:
    today = today or date.today()
    seen: set[int] = set()
    movies: list[dict] = []
    for lang, (n_now, n_up) in QUOTA.items():
        picks = _discover(client, lang, today - timedelta(days=NOW_WINDOW_DAYS), today, n_now)
        picks += _discover(
            client, lang, today + timedelta(days=1), today + timedelta(days=UPCOMING_WINDOW_DAYS), n_up
        )
        for m in picks:
            if m["id"] in seen:
                continue
            seen.add(m["id"])
            details = _get(client, f"/movie/{m['id']}", append_to_response="credits,release_dates")
            if not details.get("poster_path") or not details.get("release_date"):
                continue
            movies.append(_to_title(details, lang, len(movies)))
    if not movies:
        raise TmdbError("TMDB returned no films for India in the current window.")
    return movies


def fetch_events(client: httpx.Client, today: date | None = None) -> list[dict]:
    """Demo music and stand-up shows, each with the performer's TMDB photo as its poster
    (or the app's generated poster when TMDB has no photo)."""
    today = today or date.today()
    out = []
    for i, (kind, who, lang, genres, mins, cert, off) in enumerate(PERFORMERS):
        found = _get(client, "/search/person", query=who, include_adult="false").get("results", [])
        photo = next((p["profile_path"] for p in found if p.get("profile_path")), None)
        out.append(
            {
                "kind": kind,
                "name": f"{who} Live",
                "tagline": "Demo listing in this app, not a real event.",
                "description": f"{who} headlines this {'concert' if kind == 'music' else 'stand-up night'}. "
                "Demo listing for the CineVibe app: the show, dates and tickets are not real.",
                "genres": genres,
                "language": lang,
                "duration_min": mins,
                "certificate": cert,
                "release_date": today + timedelta(days=off),
                "poster_url": PROFILE_IMG + photo if photo else None,
                "accent": ACCENTS[i % len(ACCENTS)],
                "cast_info": who,
            }
        )
    return out


def main() -> None:
    key = get_settings().tmdb_api_key
    if not key:
        sys.exit(
            "Set TMDB_API_KEY in backend/.env first (free key: https://www.themoviedb.org/settings/api)."
        )
    with make_client(key) as client:
        try:
            movies = fetch_movies(client)
            events = fetch_events(client)
        except (TmdbError, httpx.HTTPError) as e:
            sys.exit(f"TMDB sync failed, database left unchanged: {e}")
    by_lang: dict[str, int] = {}
    for m in movies:
        by_lang[m["language"]] = by_lang.get(m["language"], 0) + 1
    print("Fetched from TMDB:", ", ".join(f"{k} {v}" for k, v in by_lang.items()))
    photos = sum(1 for e in events if e["poster_url"])
    print(f"Performers: {photos} of {len(events)} have a TMDB photo")
    seed(reset=True, movies=movies, events=events)


if __name__ == "__main__":
    main()
