from datetime import date

import httpx

from app.db import SessionLocal
from app.models import Show, Title, TitleKind
from app.seed import seed
from app.tmdb_sync import IMG, LANGS, PERFORMERS, PROFILE_IMG, fetch_events, fetch_movies, make_client

TODAY = date(2026, 12, 16)


def fake_tmdb(request: httpx.Request) -> httpx.Response:
    p = request.url.path
    q = request.url.params
    assert q.get("api_key") == "k3y"
    if p.endswith("/search/person"):
        has = q["query"] != "Danish Sait"
        return httpx.Response(
            200, json={"results": [{"id": 9, "profile_path": "/face.jpg" if has else None}]}
        )
    if p.endswith("/discover/movie"):
        lang = q["with_original_language"]
        upcoming = q["release_date.gte"] > TODAY.isoformat()
        mid = (1000 if upcoming else 0) + list(LANGS).index(lang) + 1
        rd = "2027-01-10" if upcoming else "2026-12-05"
        return httpx.Response(
            200,
            json={
                "total_pages": 1,
                "results": [{"id": mid, "poster_path": f"/p{mid}.jpg", "release_date": rd}],
            },
        )
    mid = int(p.rsplit("/", 1)[1])
    upcoming = mid > 1000
    return httpx.Response(
        200,
        json={
            "id": mid,
            "title": f"Film {mid}",
            "tagline": "",
            "overview": "Real plot.",
            "runtime": 151,
            "genres": [{"name": "Action"}, {"name": "Drama"}],
            "release_date": "2026-11-01",
            "poster_path": f"/p{mid}.jpg",
            "credits": {"cast": [{"name": "A"}, {"name": "B"}]},
            "release_dates": {
                "results": [
                    {
                        "iso_3166_1": "IN",
                        "release_dates": [
                            {
                                "type": 3,
                                "certification": "UA",
                                "release_date": ("2027-01-10" if upcoming else "2026-12-05")
                                + "T00:00:00.000Z",
                            }
                        ],
                    }
                ]
            },
        },
    )


def test_tmdb_sync_loads_real_films_and_performers():
    with make_client("k3y", transport=httpx.MockTransport(fake_tmdb)) as c:
        movies = fetch_movies(c, today=TODAY)
        events = fetch_events(c)
    assert len(events) == len(PERFORMERS)
    assert events[0]["poster_url"] == PROFILE_IMG + "/face.jpg"
    assert next(e for e in events if e["cast_info"] == "Danish Sait")["poster_url"] is None
    assert len(movies) == 12  # 6 languages x (1 now + 1 upcoming)
    m = movies[0]
    assert m["language"] == "Telugu" and m["poster_url"].startswith(IMG)
    assert m["release_date"] == date(2026, 12, 5) and m["tagline"] is None
    assert m["cast_info"] == "A, B" and m["duration_min"] == 151

    try:
        seed(reset=True, movies=movies, events=events)
        with SessionLocal() as db:
            films = db.query(Title).filter(Title.kind == TitleKind.movie).all()
            assert {f.name for f in films} == {x["name"] for x in movies}
            live = db.query(Title).filter(Title.kind != TitleKind.movie).all()
            assert {t.name for t in live} == {e["name"] for e in events}
            assert all(
                db.query(Show).filter(Show.title_id == t.id).count()
                for t in live
                if t.release_date <= date.today()
            )
            now = [f for f in films if f.release_date <= date.today()]
            assert now and all(db.query(Show).filter(Show.title_id == f.id).count() for f in now)
    finally:
        seed(reset=True)
