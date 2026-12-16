"""Generate illustrated SVG posters for the demo titles.

    python -m app.posters ../frontend/public/posters

Each poster is 600x900: a gradient sky in the app's aurora palette, a genre motif
(skyline, planet, train, forest, stage...), film grain, the title, tagline and a
billing block. The seed points each title's poster_url at /posters/<slug>.svg,
which the frontend serves as a static file. Replace them with real artwork any time.
"""

import math
import random
import re
import sys
from html import escape
from pathlib import Path

PALETTE = [  # keep in sync with frontend/src/lib/palette.js
    ("#00d4ff", "#0a5cff"),
    ("#3dffa2", "#00a3a3"),
    ("#c6ff3d", "#00c98d"),
    ("#ffb020", "#ff6a00"),
    ("#00e0c6", "#1e6bff"),
    ("#ffd23f", "#3dffa2"),
    ("#ff7a3d", "#ffc93d"),
    ("#22e1ff", "#3dffa2"),
]
INK = "#061018"
FONT = "'Arial Black','Segoe UI Black','Helvetica Neue',Impact,sans-serif"
BODY = "'Segoe UI','Helvetica Neue',Arial,sans-serif"


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def accent_for(title_id: int) -> tuple[str, str]:
    return PALETTE[title_id % len(PALETTE)]


# ---------- motifs: each returns SVG drawn in the lower/middle part of the canvas ----------


def _stars(r: random.Random, n: int = 60, top: int = 520) -> str:
    return "".join(
        f'<circle cx="{r.randint(0, 600)}" cy="{r.randint(0, top)}" r="{r.choice([0.8, 1.2, 1.8, 2.4])}" fill="#fff" opacity="{r.uniform(0.3, 0.9):.2f}"/>'
        for _ in range(n)
    )


def skyline(r, a, b):
    out = [_stars(r, 40, 380), f'<circle cx="430" cy="250" r="70" fill="{a}" opacity="0.9"/>']
    out.append(f'<path d="M120 900 L300 330 L480 900Z" fill="{a}" opacity="0.14"/>')  # searchlight
    x = -10
    while x < 610:
        w, h = r.randint(40, 90), r.randint(180, 420)
        out.append(f'<rect x="{x}" y="{900 - h - 120}" width="{w}" height="{h + 120}" fill="{INK}"/>')
        for wy in range(900 - h - 100, 860, 26):
            for wx in range(x + 8, x + w - 10, 18):
                if r.random() < 0.35:
                    out.append(
                        f'<rect x="{wx}" y="{wy}" width="8" height="12" fill="{a}" opacity="{r.uniform(0.4, 0.95):.2f}"/>'
                    )
        x += w + r.randint(2, 10)
    out.append(
        f'<path d="M285 560 q15 -40 30 0 l8 120 h-18 l-5 -70 -5 70 h-18z" fill="{INK}" stroke="{a}" stroke-width="2"/>'
    )
    return "".join(out)


def planet(r, a, b):
    return (
        _stars(r, 120, 900)
        + '<circle cx="300" cy="430" r="170" fill="url(#g2)"/>'
        + f'<ellipse cx="300" cy="430" rx="270" ry="56" fill="none" stroke="{a}" stroke-width="10" opacity="0.85" transform="rotate(-18 300 430)"/>'
        + '<circle cx="470" cy="210" r="22" fill="#fff" opacity="0.85"/>'
        + f'<path d="M120 640 l18 -10 l6 18 l-16 8z" fill="#fff"/><path d="M60 700 h180" stroke="{a}" stroke-width="2" stroke-dasharray="4 10" opacity="0.6"/>'
    )


def rain_noir(r, a, b):
    rain = "".join(
        f'<line x1="{x}" y1="{y}" x2="{x - 8}" y2="{y + 34}" stroke="#fff" stroke-width="1.4" opacity="0.35"/>'
        for x, y in ((r.randint(0, 620), r.randint(0, 880)) for _ in range(140))
    )
    return (
        '<circle cx="420" cy="230" r="85" fill="#fff" opacity="0.9"/><circle cx="450" cy="210" r="80" fill="url(#g1)"/>'
        + rain
        + f'<rect x="0" y="720" width="600" height="180" fill="{INK}"/>'
        + f'<path d="M250 720 q50 -70 100 0z" fill="{INK}" stroke="{a}" stroke-width="3"/><rect x="298" y="700" width="4" height="70" fill="{a}"/>'
        + f'<path d="M285 760 q15 -30 30 0 l6 100 h-42z" fill="{INK}"/>'
        + f'<ellipse cx="300" cy="880" rx="200" ry="14" fill="{a}" opacity="0.35"/>'
    )


def train(r, a, b):
    cars = "".join(
        f'<rect x="{x}" y="600" width="150" height="90" rx="12" fill="{INK}" stroke="{a}" stroke-width="3"/>'
        + "".join(
            f'<rect x="{x + 14 + i * 34}" y="618" width="24" height="26" rx="4" fill="{a}" opacity="0.85"/>'
            for i in range(4)
        )
        for x in (-60, 100, 260, 420)
    )
    return (
        _stars(r, 50, 450)
        + '<circle cx="150" cy="260" r="60" fill="#fff" opacity="0.85"/>'
        + f'<path d="M0 560 C150 520 300 600 600 540 V900 H0Z" fill="{b}" opacity="0.35"/>'
        + cars
        + f'<rect x="0" y="700" width="600" height="8" fill="{a}"/><rect x="0" y="708" width="600" height="200" fill="{INK}"/>'
        + "".join(
            f'<rect x="{x}" y="712" width="30" height="6" fill="{a}" opacity="0.5"/>'
            for x in range(0, 600, 50)
        )
    )


def forest(r, a, b):
    trees = []
    for layer, (y0, op) in enumerate(((560, 0.45), (640, 0.7), (720, 1.0))):
        for x in range(-40, 640, 60 - layer * 8):
            h = r.randint(160, 300)
            col = INK if layer == 2 else b
            trees.append(
                f'<path d="M{x} {y0 + 180} L{x + 30} {y0 + 180 - h} L{x + 60} {y0 + 180}Z" fill="{col}" opacity="{op}"/>'
            )
    return (
        f'<circle cx="300" cy="300" r="120" fill="{a}" opacity="0.9"/>'
        + "".join(trees)
        + f'<rect x="0" y="880" width="600" height="20" fill="{INK}"/>'
        + "".join(
            f'<circle cx="{r.randint(40, 560)}" cy="{r.randint(560, 860)}" r="2" fill="{a}"/>'
            for _ in range(30)
        )
    )


def kites(r, a, b):
    rays = "".join(
        f'<path d="M300 700 L{300 + 700 * math.cos(t / 10 * 3.1416 + 3.1416)} {700 + 700 * math.sin(t / 10 * 3.1416 + 3.1416)} L{300 + 700 * math.cos((t + 0.5) / 10 * 3.1416 + 3.1416)} {700 + 700 * math.sin((t + 0.5) / 10 * 3.1416 + 3.1416)}Z" fill="#fff" opacity="0.08"/>'
        for t in range(10)
    )
    ks = ""
    for x, y, s, c in ((140, 240, 1.2, a), (420, 180, 0.9, "#fff"), (330, 380, 0.7, b), (480, 420, 0.5, a)):
        ks += (
            f'<g transform="translate({x} {y}) scale({s}) rotate(15)"><path d="M0 -60 L45 0 L0 70 L-45 0Z" fill="{c}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M0 -60 V70 M-45 0 H45" stroke="{INK}" stroke-width="3"/><path d="M0 70 q20 60 -10 120 t10 120" fill="none" stroke="#fff" stroke-width="2"/></g>'
        )
    return (
        rays
        + f'<circle cx="300" cy="700" r="110" fill="{a}"/>'
        + ks
        + f'<path d="M0 760 Q300 700 600 770 V900 H0Z" fill="{INK}"/>'
    )


def romance(r, a, b):
    return (
        f'<circle cx="300" cy="420" r="190" fill="{a}" opacity="0.95"/>'
        + "".join(
            f'<circle cx="{r.randint(30, 570)}" cy="{r.randint(60, 560)}" r="{r.randint(3, 8)}" fill="#fff" opacity="0.6"/>'
            for _ in range(26)
        )
        + f'<path d="M0 700 Q300 610 600 700 V900 H0Z" fill="{INK}"/>'
        + f'<path d="M230 700 q0 -90 40 -100 q-25 -10 -20 -40 q10 -30 35 -10 q15 20 -5 45 q35 15 30 105z" fill="{INK}"/>'
        + f'<path d="M330 700 q-5 -95 35 -105 q-25 -12 -15 -42 q15 -25 35 -5 q10 25 -10 45 q30 20 25 107z" fill="{INK}"/>'
        + '<path d="M300 560 c-20 -30 -60 -5 -30 25 l30 28 l30 -28 c30 -30 -10 -55 -30 -25z" fill="#fff"/>'
    )


def bubbles(r, a, b):
    out = []
    for _ in range(18):
        cx, cy, rr = r.randint(0, 600), r.randint(80, 820), r.randint(20, 90)
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="{r.choice([a, b, "#fff"])}" opacity="{r.uniform(0.25, 0.8):.2f}"/>'
        )
    pix = "".join(
        f'<rect x="{220 + (i % 8) * 20}" y="{400 + (i // 8) * 20}" width="18" height="18" fill="#fff"/>'
        for i, on in enumerate("0110011011111111111111110111111000111100000110000000000000000000")
        if on == "1"
    )
    return "".join(out) + pix


def temple(r, a, b):
    return (
        f'<circle cx="300" cy="380" r="150" fill="{a}"/>'
        + "".join(
            f'<path d="M300 380 L{300 + int(400 * c)} {380 + int(400 * s)}" stroke="{a}" stroke-width="3" opacity="0.4"/>'
            for c, s in ((r.uniform(-1, 1), r.uniform(-1, 0.2)) for _ in range(24))
        )
        + f'<path d="M0 720 L120 520 L220 640 L330 480 L460 660 L600 540 V900 H0Z" fill="{b}" opacity="0.55"/>'
        + f'<path d="M220 760 h160 v-80 l-20 -20 v-60 l-20 -20 v-50 l-40 -60 l-40 60 v50 l-20 20 v60 l-20 20z" fill="{INK}"/>'
        + '<path d="M140 250 q60 -40 120 0 q-60 20 -120 0z M150 250 l-20 20 h140 l-20 -20" fill="#fff" opacity="0.9"/>'
        + f'<rect x="0" y="760" width="600" height="140" fill="{INK}"/>'
    )


def stage(r, a, b):
    beams = "".join(
        f'<path d="M{x} 0 L{x - 140} 760 L{x + 140} 760Z" fill="{c}" opacity="0.18"/>'
        for x, c in ((120, a), (300, "#fff"), (480, b))
    )
    bars = "".join(
        f'<rect x="{40 + i * 26}" y="{560 - (h := r.randint(40, 260))}" width="16" height="{h}" rx="4" fill="{a if i % 2 else "#fff"}" opacity="0.85"/>'
        for i in range(20)
    )
    crowd = "".join(
        f'<circle cx="{x}" cy="{800 + r.randint(-10, 10)}" r="{r.randint(22, 30)}" fill="{INK}"/>'
        for x in range(0, 640, 40)
    )
    hands = "".join(f'<path d="M{x} 790 l-10 -60 l8 -4 l12 58z" fill="{INK}"/>' for x in range(30, 600, 90))
    return beams + bars + f'<rect x="0" y="760" width="600" height="140" fill="{INK}"/>' + crowd + hands


def mic(r, a, b):
    return (
        f'<circle cx="300" cy="420" r="230" fill="#fff" opacity="0.12"/><circle cx="300" cy="420" r="160" fill="{a}" opacity="0.9"/>'
        + f'<rect x="268" y="300" width="64" height="110" rx="32" fill="{INK}"/>'
        + "".join(
            f'<line x1="272" y1="{y}" x2="328" y2="{y}" stroke="{a}" stroke-width="3"/>'
            for y in range(318, 380, 12)
        )
        + f'<rect x="294" y="410" width="12" height="340" fill="{INK}"/><path d="M220 770 h160 l-20 -20 h-120z" fill="{INK}"/>'
        + f'<path d="M0 770 H600 V900 H0Z" fill="{INK}"/>'
        + "".join(
            f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="44" fill="#fff" opacity="0.8" transform="rotate({rot} {x} {y})">HA</text>'
            for x, y, rot in ((70, 220, -15), (440, 200, 12), (90, 620, 10), (450, 640, -10))
        )
    )


MOTIFS = {
    "action": skyline,
    "spy": skyline,
    "crime": skyline,
    "sci-fi": planet,
    "thriller": rain_noir,
    "neo-noir": rain_noir,
    "mystery": rain_noir,
    "adventure": forest,
    "sports": kites,
    "drama": kites,
    "romance": romance,
    "comedy": romance,
    "animation": bubbles,
    "family": bubbles,
    "fantasy": temple,
    "mythology": temple,
}
OVERRIDES = {"godavari-express": train, "kaval": forest, "malabar-mist": forest, "the-last-arcade": bubbles}


def pick_motif(kind: str, genres: str, slug: str):
    if slug in OVERRIDES:
        return OVERRIDES[slug]
    if kind == "music":
        return stage
    if kind == "comedy":
        return mic
    for g in genres.lower().split(","):
        if g.strip() in MOTIFS:
            return MOTIFS[g.strip()]
    return skyline


def _title_lines(name: str) -> list[str]:
    words, lines, cur = name.upper().split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > 11:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return [*lines, cur]


def render(
    title_id: int, kind: str, name: str, tagline: str, genres: str, language: str, cast: str, cert: str
) -> str:
    slug = slugify(name)
    a, b = accent_for(title_id)
    r = random.Random(slug)
    art = pick_motif(kind, genres, slug)(r, a, b)
    lines = _title_lines(name)
    size = min(104, int(540 / (0.72 * max(len(line) for line in lines))))
    ty = 62 + size * 0.8
    title_svg = "".join(
        f'<text x="300" y="{ty + i * (size * 0.95):.0f}" text-anchor="middle" font-family="{FONT}" font-weight="900" '
        f'font-size="{size}" fill="#fff" letter-spacing="-1" filter="url(#shadow)">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )
    tag_y = ty + len(lines) * size * 0.95 + 4
    credit = escape(cast.upper())
    label = {"movie": "IN CINEMAS", "music": "LIVE IN CONCERT", "comedy": "LIVE STAND-UP"}[kind]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 900" width="600" height="900">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" stop-color="{INK}"/><stop offset="0.55" stop-color="{b}"/><stop offset="1" stop-color="{a}"/></linearGradient>
  <radialGradient id="g1" cx="0.3" cy="0.3"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>
  <radialGradient id="g2" cx="0.35" cy="0.3"><stop offset="0" stop-color="#fff"/><stop offset="0.25" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>
  <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{INK}" stop-opacity="0.85"/><stop offset="0.3" stop-color="{INK}" stop-opacity="0"/><stop offset="0.75" stop-color="{INK}" stop-opacity="0"/><stop offset="1" stop-color="{INK}" stop-opacity="0.95"/></linearGradient>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="140%"><feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#000" flood-opacity="0.55"/></filter>
  <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.08 0"/></filter>
</defs>
<rect width="600" height="900" fill="url(#sky)"/>
{art}
<rect width="600" height="900" fill="url(#fade)"/>
<rect width="600" height="900" filter="url(#grain)"/>
<text x="300" y="40" text-anchor="middle" font-family="{BODY}" font-size="16" font-weight="700" letter-spacing="6" fill="{a}">{escape(language.upper())} · {escape(genres.split(",")[0].upper())}</text>
{title_svg}
<text x="300" y="{tag_y + 30:.0f}" text-anchor="middle" font-family="{BODY}" font-size="22" font-style="italic" font-weight="600" fill="#fff" filter="url(#shadow)">{escape(tagline)}</text>
<text x="300" y="820" text-anchor="middle" font-family="{BODY}" font-size="15" font-weight="700" letter-spacing="2" fill="#fff" opacity="0.85">{credit}</text>
<rect x="196" y="840" width="208" height="34" rx="17" fill="{a}"/>
<text x="300" y="863" text-anchor="middle" font-family="{BODY}" font-size="14" font-weight="800" letter-spacing="3" fill="{INK}">{label}</text>
<text x="560" y="866" text-anchor="end" font-family="{BODY}" font-size="14" font-weight="800" fill="#fff" opacity="0.7">{escape(cert)}</text>
</svg>
"""


def main(out_dir: str) -> None:
    from .seed import TITLES

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for i, (kind, name, tag, genres, lang, _mins, cert, _off, _accent, cast, _desc) in enumerate(
        TITLES, start=1
    ):
        (out / f"{slugify(name)}.svg").write_text(
            render(i, kind, name, tag, genres, lang, cast, cert), encoding="utf-8"
        )
    print(f"Wrote {len(TITLES)} posters to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../frontend/public/posters")
