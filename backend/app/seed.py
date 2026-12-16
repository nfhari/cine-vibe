"""Create tables and load demo data.

    alembic upgrade head && python -m app.seed   # seed demo data if the DB is empty
    python -m app.seed --reset                   # drop tables, recreate and reseed (dev/tests only)

Titles and venues are fictional unless real films are loaded with `python -m app.tmdb_sync`.
"""

import random
import sys
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import insert, select

from .db import Base, SessionLocal, engine
from .models import Rating, Show, ShowSeat, Title, TitleKind, Venue
from .posters import slugify

IST = ZoneInfo("Asia/Kolkata")
T = date.today()

TITLES = [
    # kind, name, tagline, genres, language, minutes, cert, release offset days, accent, cast, description
    (
        "movie",
        "Neon Monsoon",
        "Some storms only come out at night.",
        "Thriller,Neo-noir",
        "Hindi",
        142,
        "UA",
        -10,
        "#ff2e93,#7c3aed",
        "Aarav Mehta, Kiara Sen",
        "A rookie cop in a rain-soaked megacity chases a hacker who can switch off the lights of any street she wants.",
    ),
    (
        "movie",
        "Orbit of Us",
        "Two astronauts. One way home.",
        "Sci-Fi,Drama",
        "English",
        131,
        "U",
        -5,
        "#00d4ff,#5b21b6",
        "Maya Rao, Leo Hart",
        "Stranded on a failing station, an engineer and a botanist race to rebuild a lander before the sun sets on their orbit.",
    ),
    (
        "movie",
        "Dhol Baaje",
        "Shaadi season just got loud.",
        "Comedy,Romance",
        "Hindi",
        128,
        "U",
        -17,
        "#ffb800,#ff4d6d",
        "Rohan Kapoor, Ishita Nair",
        "A wedding DJ with stage fright gets booked for the biggest wedding of the year: his ex's.",
    ),
    (
        "movie",
        "Kaval",
        "The forest remembers.",
        "Action,Adventure",
        "Tamil",
        156,
        "UA",
        -3,
        "#22c55e,#0f766e",
        "Vikram Selvan, Anu Thomas",
        "A forest ranger uncovers a smuggling ring hiding in the oldest teak forest of the Western Ghats.",
    ),
    (
        "movie",
        "Pixel Hearts",
        "Love, buffering.",
        "Animation,Family",
        "English",
        98,
        "U",
        -24,
        "#a855f7,#22d3ee",
        "Voices of Zoe Park, Sam Iyer",
        "Two game characters from rival apps fall in love when their phones are left on the same charger.",
    ),
    (
        "movie",
        "Ghost Protocol Zero",
        "Off the grid. On the clock.",
        "Action,Spy",
        "Telugu",
        149,
        "UA",
        -1,
        "#f97316,#111827",
        "Arjun Varma, Nithya Reddy",
        "A retired field agent has 24 hours to clear her name after a mission she never ran goes public.",
    ),
    (
        "movie",
        "Saffron Skies",
        "Chase the kite, catch the dream.",
        "Drama,Sports",
        "Hindi",
        136,
        "U",
        9,
        "#fb923c,#facc15",
        "Kabir Das, Meera Joshi",
        "A Jaipur kid trains for the international kite festival against all odds.",
    ),
    (
        "movie",
        "The Last Arcade",
        "Insert coin to continue.",
        "Sci-Fi,Mystery",
        "English",
        118,
        "UA",
        16,
        "#ec4899,#06b6d4",
        "Nina Cole, Dev Patel Jr.",
        "Every night at 3 a.m., an abandoned arcade machine predicts the next day's headlines.",
    ),
    (
        "movie",
        "Malabar Mist",
        "Some secrets grow in the hills.",
        "Mystery,Drama",
        "Malayalam",
        140,
        "UA",
        23,
        "#10b981,#6366f1",
        "Fahad Ali, Parvathy Menon",
        "A tea estate heir returns home to find the plantation records rewritten.",
    ),
    (
        "movie",
        "Turbo Tiffin",
        "Lunch, delivered at 300 km/h.",
        "Comedy,Action",
        "Kannada",
        125,
        "U",
        30,
        "#eab308,#ef4444",
        "Rakshit Gowda, Sapna Shetty",
        "Bengaluru's fastest dabbawala enters an illegal street race to save his family business.",
    ),
    (
        "music",
        "Bassline Bloom Live",
        "An open-air electronic night.",
        "Electronic,EDM",
        "Instrumental",
        240,
        "A",
        -30,
        "#8b5cf6,#14f195",
        "DJ Ritviq, Nova Pulse",
        "Four hours of house, techno and visuals under the stars.",
    ),
    (
        "music",
        "Unplugged Evenings: Indie Folk",
        "Acoustic sets, warm lights.",
        "Indie,Folk",
        "Hindi",
        150,
        "U",
        -30,
        "#f59e0b,#be185d",
        "The Chai Collective",
        "An intimate acoustic evening with indie folk bands from across the country.",
    ),
    (
        "music",
        "Sufi Night Raag",
        "Qawwali under the dome.",
        "Sufi,Classical",
        "Urdu",
        180,
        "U",
        -30,
        "#d946ef,#1e3a8a",
        "Ustaad Faiz Ensemble",
        "A night of qawwali and Sufi poetry with a twelve-piece ensemble.",
    ),
    (
        "music",
        "Hip-Hop Cypher Fest",
        "Mic drops all night.",
        "Hip-Hop,Rap",
        "Multi",
        200,
        "UA",
        12,
        "#facc15,#111827",
        "MC Kaafi, Lil Dosa, Rhymebox",
        "Battle rounds, live beats and showcases from the street scene.",
    ),
    (
        "comedy",
        "Overthinking Out Loud",
        "Stand-up about everything and nothing.",
        "Stand-up,Observational",
        "English",
        75,
        "A",
        -30,
        "#38bdf8,#f472b6",
        "Tanvi Kulkarni",
        "A brand-new hour on group chats, gym memberships and adulting.",
    ),
    (
        "comedy",
        "Middle Class Mafia",
        "Bargaining is a contact sport.",
        "Stand-up,Family",
        "Hindi",
        80,
        "UA",
        -30,
        "#f43f5e,#fde047",
        "Rahul Bhasin",
        "Stories from a family that reuses gift wrap since 1994.",
    ),
    (
        "comedy",
        "Crowd Work Chaos",
        "No script. No mercy.",
        "Crowd work,Improv",
        "Hinglish",
        90,
        "A",
        -30,
        "#22c55e,#a855f7",
        "Sid & The Front Row",
        "Every show is different because you are the material.",
    ),
    (
        "comedy",
        "Startup Roast Night",
        "Your pitch deck is the punchline.",
        "Roast,Stand-up",
        "English",
        85,
        "A",
        7,
        "#06b6d4,#f97316",
        "Aditi Rao, Kunal Bose, Neel M.",
        "Comedians roast real (anonymised) startup pitch decks.",
    ),
    # More Telugu titles (Hyderabad gets extra screens for these via HOME_CITY).
    (
        "movie",
        "Rayalaseema Rising",
        "One village. One last stand.",
        "Action,Drama",
        "Telugu",
        158,
        "UA",
        -6,
        "#ffb020,#ff6a00",
        "Ravi Teja Rao, Keerthi Varma",
        "A college topper returns to his drought-hit village and takes on the water mafia.",
    ),
    (
        "movie",
        "Kotha Kaburlu",
        "Old city. New gossip.",
        "Romance,Comedy",
        "Telugu",
        132,
        "U",
        -12,
        "#3dffa2,#00a3a3",
        "Siddhu Naidu, Sreeleela Rao",
        "Two rival radio jockeys in Hyderabad fake a relationship to save their failing late-night show.",
    ),
    (
        "movie",
        "Godavari Express",
        "The last train doesn't stop.",
        "Thriller,Mystery",
        "Telugu",
        141,
        "UA",
        -3,
        "#00d4ff,#0a5cff",
        "Naveen Krishna, Anjali Devi",
        "A railway cop has one night on a sleeper train to find who swapped a passenger's identity.",
    ),
    (
        "movie",
        "Pushpaka Yatra",
        "A flying chariot. A lost kingdom.",
        "Fantasy,Adventure",
        "Telugu",
        165,
        "U",
        -20,
        "#c6ff3d,#00c98d",
        "Prabhas Kumar, Tamannaah S.",
        "A kite maker finds a mythic flying chariot in his grandfather's shed and a map to a vanished city.",
    ),
    (
        "movie",
        "Biryani Wars",
        "Dum. Drama. Dhamaka.",
        "Comedy,Family",
        "Telugu",
        128,
        "U",
        -8,
        "#ffd23f,#ff7a3d",
        "Brahmanandam Jr., Priya Reddy",
        "Two feuding Hyderabadi biryani families must cater the same wedding, on the same day.",
    ),
    (
        "movie",
        "Nizam Nights",
        "The city has secrets after dark.",
        "Crime,Thriller",
        "Telugu",
        147,
        "A",
        6,
        "#22e1ff,#3dffa2",
        "Vijay Deverakonda R., Rashmika M.",
        "A food-delivery rider stumbles onto a heist planned in the old city's palace lanes.",
    ),
    (
        "movie",
        "Agni Kshetra",
        "Where gods walk among men.",
        "Mythology,Action",
        "Telugu",
        172,
        "UA",
        14,
        "#ff7a3d,#ffb020",
        "NTR Kalyan, Pooja Hegde S.",
        "A temple guardian discovers he is bound to an ancient fire that is waking up.",
    ),
    (
        "music",
        "Tollywood Beats Live",
        "Chart-toppers, full band, full volume.",
        "Film music,Live",
        "Telugu",
        210,
        "U",
        -30,
        "#00e0c6,#1e6bff",
        "Thaman Band, Sid Sriram & friends",
        "A live night of the biggest Telugu film songs of the last decade.",
    ),
    (
        "comedy",
        "Hyderabadi Hasya Hungama",
        "Ekdum kirrak comedy.",
        "Stand-up,Regional",
        "Telugu",
        85,
        "UA",
        -30,
        "#ffd23f,#3dffa2",
        "Saikiran & Gang",
        "Stand-up in Telugu and Dakhni about traffic, mothers-in-law and Irani chai.",
    ),
]

# Fictional venues placed at real neighbourhoods so the map pin and navigation work.
# (name, address, city, lat, lng, rows, seats per row, type)
VENUES = [
    # Bengaluru
    (
        "Starlight Cinemas Koramangala",
        "80 Feet Rd, 4th Block, Koramangala, Bengaluru 560034",
        "Bengaluru",
        12.9352,
        77.6245,
        10,
        14,
        "cinema",
    ),
    (
        "Galaxy Screens Indiranagar",
        "100 Feet Rd, HAL 2nd Stage, Indiranagar, Bengaluru 560038",
        "Bengaluru",
        12.9719,
        77.6412,
        9,
        12,
        "cinema",
    ),
    (
        "Retro Reel Whitefield",
        "ITPL Main Rd, Whitefield, Bengaluru 560066",
        "Bengaluru",
        12.9698,
        77.7500,
        11,
        16,
        "cinema",
    ),
    (
        "Moonlight Multiplex Jayanagar",
        "11th Main Rd, 4th Block, Jayanagar, Bengaluru 560011",
        "Bengaluru",
        12.9250,
        77.5938,
        10,
        14,
        "cinema",
    ),
    (
        "The Laugh Lounge",
        "Church St, Shanthala Nagar, Bengaluru 560001",
        "Bengaluru",
        12.9755,
        77.6050,
        8,
        12,
        "club",
    ),
    (
        "Open Air Arena",
        "Palace Grounds, Jayamahal Rd, Bengaluru 560006",
        "Bengaluru",
        13.0010,
        77.5920,
        12,
        18,
        "arena",
    ),
    # Hyderabad
    (
        "Charminar Talkies Banjara Hills",
        "Road No. 1, Banjara Hills, Hyderabad 500034",
        "Hyderabad",
        17.4126,
        78.4482,
        10,
        14,
        "cinema",
    ),
    (
        "Cyber Screens Hitech City",
        "Madhapur Main Rd, Hitech City, Hyderabad 500081",
        "Hyderabad",
        17.4435,
        78.3772,
        11,
        16,
        "cinema",
    ),
    (
        "Pearl Picture Palace Gachibowli",
        "Old Mumbai Hwy, Gachibowli, Hyderabad 500032",
        "Hyderabad",
        17.4401,
        78.3489,
        9,
        12,
        "cinema",
    ),
    (
        "Biryani Box Office Kukatpally",
        "KPHB Colony Rd, Kukatpally, Hyderabad 500072",
        "Hyderabad",
        17.4849,
        78.3887,
        10,
        14,
        "cinema",
    ),
    (
        "Punchline Cafe Jubilee Hills",
        "Road No. 36, Jubilee Hills, Hyderabad 500033",
        "Hyderabad",
        17.4318,
        78.4071,
        8,
        12,
        "club",
    ),
    (
        "Skyline Arena Madhapur",
        "Hitex Rd, Izzat Nagar, Hyderabad 500084",
        "Hyderabad",
        17.4710,
        78.3770,
        12,
        18,
        "arena",
    ),
]

# Regional films get more screens in their home city.
HOME_CITY = {"Telugu": "Hyderabad", "Kannada": "Bengaluru"}

MOVIE_TIMES = [time(10, 30), time(14, 0), time(18, 30), time(21, 45)]
EVENT_TIMES = [time(19, 30)]
DAYS = 4


def _seat_rows(show_id: int, rows: int, per_row: int) -> list[dict]:
    out = []
    for r in range(rows):
        row = chr(ord("A") + r)
        tier = "premium" if r >= rows - 3 else "regular"  # last three rows are recliners
        for n in range(1, per_row + 1):
            out.append(
                {
                    "show_id": show_id,
                    "label": f"{row}{n}",
                    "row": row,
                    "number": n,
                    "tier": tier,
                    "status": "available",
                }
            )
    return out


def demo_titles() -> list[dict]:
    """The built-in fictional catalogue as Title field dicts."""
    out = []
    for kind, name, tag, genres, lang, mins, cert, off, accent, cast, desc in TITLES:
        out.append(
            {
                "kind": kind,
                "name": name,
                "tagline": tag,
                "genres": genres,
                "language": lang,
                "duration_min": mins,
                "certificate": cert,
                "release_date": T + timedelta(days=off),
                "accent": accent,
                "cast_info": cast,
                "description": desc,
                # Static SVG served by the frontend (see app/posters.py).
                "poster_url": f"/posters/{slugify(name)}.svg",
            }
        )
    return out


def seed(reset: bool = False, movies: list[dict] | None = None, events: list[dict] | None = None) -> None:
    """Load demo data. `movies` (Title field dicts, e.g. from app.tmdb_sync) replaces the
    fictional films; `events` likewise replaces the music and comedy shows. Venues and
    showtimes are always demo data."""
    if reset:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    rnd = random.Random(42)
    with SessionLocal() as db:
        if db.scalar(select(Title.id).limit(1)):
            print("Already seeded; use --reset to reseed.")
            return
        venues = [
            Venue(name=n, address=a, city=c, lat=la, lng=ln, seat_rows=r, seats_per_row=p)
            for n, a, c, la, ln, r, p, _ in VENUES
        ]
        vtype = {v.name: kind for (_, *_rest, kind), v in zip(VENUES, venues, strict=True)}
        db.add_all(venues)
        rows = demo_titles()
        if movies is not None:
            rows = movies + [r for r in rows if r["kind"] != "movie"]
        if events is not None:
            rows = [r for r in rows if r["kind"] == "movie"] + events
        titles = [Title(**{**r, "kind": TitleKind(r["kind"])}) for r in rows]
        db.add_all(titles)
        db.flush()

        def of(city: str, kind: str) -> list[Venue]:
            return [v for v in venues if v.city == city and vtype[v.name] == kind]

        cities = sorted({v.city for v in venues})
        shows: list[Show] = []
        for t in titles:
            start_day = max(T, t.release_date)
            if t.kind == TitleKind.movie:
                if t.release_date > T + timedelta(days=DAYS):
                    continue  # upcoming: listed with release date, no shows yet
                where = []
                for city in cities:
                    n = 3 if HOME_CITY.get(t.language) == city else 2
                    if t.release_date > T:
                        n -= 1
                    where += rnd.sample(of(city, "cinema"), n)
                times, base = MOVIE_TIMES, 180
            elif t.kind == TitleKind.music:
                where, times, base = [v for c in cities for v in of(c, "arena")], EVENT_TIMES, 999
            else:
                where = [v for c in cities for v in of(c, "club")]
                times, base = [time(19, 0), time(21, 30)], 499
            for d in range(DAYS):
                day = T + timedelta(days=d)
                if day < start_day:
                    continue
                if t.kind != TitleKind.movie and d % 2:  # live shows every other day
                    continue
                for v in where:
                    for tm in rnd.sample(times, k=min(len(times), 3)):
                        starts = datetime.combine(day, tm, tzinfo=IST).astimezone(UTC)
                        fmt = rnd.choice(["2D", "3D", "IMAX"]) if t.kind == TitleKind.movie else "LIVE"
                        bump = {"2D": 0, "3D": 60, "IMAX": 140, "LIVE": 0}[fmt]
                        shows.append(
                            Show(
                                title_id=t.id,
                                venue_id=v.id,
                                starts_at=starts,
                                screen=f"Screen {rnd.randint(1, 5)}"
                                if t.kind == TitleKind.movie
                                else "Main Stage",
                                format=fmt,
                                price=base + bump,
                                premium_price=round((base + bump) * 1.6),
                            )
                        )
        db.add_all(shows)
        db.flush()

        vmap = {v.id: v for v in venues}
        seat_rows = []
        for s in shows:
            v = vmap[s.venue_id]
            seat_rows += _seat_rows(s.id, v.seat_rows, v.seats_per_row)
        db.execute(insert(ShowSeat), seat_rows)
        # Mark a few seats as already booked so the map looks alive.
        db.execute(ShowSeat.__table__.update().where(ShowSeat.id % 9 == 0).values(status="booked"))

        for t in titles:
            if t.release_date <= T:
                for i in range(rnd.randint(12, 60)):
                    db.add(
                        Rating(
                            title_id=t.id,
                            user_id=f"seed-user-{i:04d}",
                            stars=rnd.choices([2, 3, 4, 5], [1, 3, 6, 5])[0],
                        )
                    )
        db.commit()
        print(
            f"Seeded {len(titles)} titles, {len(venues)} venues, {len(shows)} shows, {len(seat_rows)} seats."
        )


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
