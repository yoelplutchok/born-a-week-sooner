#!/usr/bin/env python3
"""Born a week sooner: ridgeline of U.S. births by week of pregnancy, 1969-2024.

Usage:
  python3 make.py stills OUTDIR          # the four still images
  python3 make.py frames FMT FRAMEDIR    # animation frames (FMT = square | story | wide)
Needs data.json beside this file, rsvg-convert on the PATH, and the macOS fonts
Avenir Next and Iowan Old Style.
"""
import json, os, subprocess, sys
from html import escape
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json")))
YEARS, WEEKS = D["years"], D["weeks"]
PCT = np.array(D["pct"])
NY = len(YEARS)
W0, W1 = 29.6, 45.6            # weeks shown on the x axis
XS = np.arange(W0, W1 + 1e-9, 0.1)
CURVES = []
for r in PCT:
    f = PchipInterpolator(WEEKS, r)
    CURVES.append(np.clip(f(XS), 0, None))
MODE = [WEEKS[int(np.argmax(r))] for r in PCT]

BG = "#0b0e1a"
BLUE, ORANGE = "#63b3ff", "#ff8552"
INK, SOFT, DIM, FAINT = "#f4f1ea", "#b7bccb", "#7c8398", "#262b3d"
SANS, SERIF = "Avenir Next", "Charter"
_FONTS = {}
FACE = {("sans", 400): ("/System/Library/Fonts/Avenir Next.ttc", 7),
        ("sans", 500): ("/System/Library/Fonts/Avenir Next.ttc", 5),
        ("sans", 600): ("/System/Library/Fonts/Avenir Next.ttc", 2),
        ("sans", 700): ("/System/Library/Fonts/Avenir Next.ttc", 0),
        ("serif", 900): ("/System/Library/Fonts/Supplemental/Charter.ttc", 5)}


def width(text, size, fam="sans", wt=400):
    key = (fam, wt)
    if key not in _FONTS:
        p, i = FACE[key]
        _FONTS[key] = ImageFont.truetype(p, 100, index=i)
    return _FONTS[key].getlength(text) * size / 100


def wrap(text, size, maxw, fam="sans", wt=400):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and width(t, size, fam, wt) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def pct(v):
    return f"{v:.0f}%"


def share(year, lo, hi=99):
    r = PCT[YEARS.index(year)]
    return float(sum(v for w, v in zip(WEEKS, r) if lo <= w <= hi))


# every number in the text comes from the data
N_MILLION = round(D["N"] / 1e6)
FIRST_39 = next(y for y, m in zip(YEARS, MODE) if m == 39)
FACTS = dict(
    w40_1969=pct(share(1969, 40, 40)), late_1969=pct(share(1969, 41)),
    w38_2006=pct(share(2006, 38, 38)), w38_2013=pct(share(2013, 38, 38)),
    w39_2006=pct(share(2006, 39, 39)), w39_2013=pct(share(2013, 39, 39)),
    w39_2024=pct(share(2024, 39, 39)), late_2024=pct(share(2024, 41)),
    ces_1996=pct(D["cesarean"]["1996"]), ces_2009=pct(D["cesarean"]["2009"]),
    ind_2024=pct(D["induced"]["2024"]),
)
TITLE = "Born a week sooner"
SUB = ("For decades, week 40 of pregnancy was the most common week to be born in the "
       "United States. Now it is week 39, and far fewer pregnancies run past their due date. "
       f"Each line is one year of births, {YEARS[0]} to {YEARS[-1]}.")
CALLOUTS = [
    (1969, "1969", BLUE,
     "Week 40 is the most common week to be born: {w40_1969} of births. "
     "Another {late_1969} come at week 41 or later."),
    (FIRST_39, str(FIRST_39), ORANGE,
     "Week 39 passes week 40. Cesarean births are rising: "
     "{ces_1996} of births in 1996, {ces_2009} by 2009."),
    (2010, "2006 to 2013", ORANGE,
     "Hospitals cut back on scheduling births before week 39 without a medical reason. "
     "Week 38 falls from {w38_2006} to {w38_2013}. Week 39 jumps from {w39_2006} to {w39_2013}."),
    (2024, "2024", ORANGE,
     "{w39_2024} of babies arrive in week 39. Only {late_2024} come at week 41 or later. "
     "Labor is induced in {ind_2024} of births."),
]
NOTE = (f"Share of each year's births by completed week of pregnancy, counted from the last menstrual "
        f"period (the one measure recorded in all {NY} years). {N_MILLION} million births. By the newer "
        f"obstetric estimate, week 39 holds {D['oe2024_39']:.0f}% of 2024 births.")
SOURCE = ("Data: NCHS birth certificates, U.S. Harmonized Vital Statistics Microdata, "
          "doi.org/10.5281/zenodo.20326150")
CREDIT = "Chart: Yoel Plutchok"

LAYOUTS = {
    # name: canvas, then every position in px at 1x
    "portrait": dict(W=1080, H=1350, pad=60, title=(60, 136, 86), sub=(60, 190, 24.5, 35, 960),
                     plot=(128, 716, 322, 1170), k=4.4, call=(748, 272, 19, 27),
                     foot=(60, 1262, 15.5, 22, 960), lab=15, legend=(128, 296)),
    "square": dict(W=1080, H=1080, pad=52, title=(52, 104, 64), sub=(52, 146, 20, 28.5, 980),
                   plot=(112, 716, 246, 938), k=3.5, call=(746, 282, 17, 23.5),
                   foot=(52, 1012, 13.2, 18.5, 976), lab=13, legend=(112, 242)),
    "story": dict(W=1080, H=1920, pad=64, title=(64, 300, 88), sub=(64, 362, 28, 40, 950),
                  plot=(136, 700, 540, 1530), k=6.6, call=(734, 282, 21, 30),
                  foot=(64, 1630, 16.5, 24, 950), lab=17, legend=(136, 606)),
    "wide": dict(W=1920, H=1080, pad=80, title=(80, 196, 86), sub=(80, 262, 26, 38, 500),
                 plot=(716, 1330, 84, 990), k=4.3, call=(1372, 476, 22, 31.5),
                 foot=(80, 838, 16, 23, 500), lab=15.5, legend=(80, 0)),
}


def build(fmt, reveal=None, title_wrap=None):
    """SVG text. reveal = how many yearly lines are drawn (float; None = all)."""
    L = LAYOUTS[fmt]
    W, H = L["W"], L["H"]
    x0, x1, top, bot = L["plot"]
    k = L["k"]
    anim = reveal is not None
    rv = NY if reveal is None else reveal
    base0 = top + PCT[0].max() * k + 6
    step = (bot - base0) / (NY - 1)

    def X(w):
        return x0 + (w - W0) / (W1 - W0) * (x1 - x0)

    def base(i):
        return base0 + i * step

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         "<defs>",
         f'<linearGradient id="gb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity=".34"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>',
         f'<linearGradient id="go" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ORANGE}" stop-opacity=".36"/><stop offset="1" stop-color="{ORANGE}" stop-opacity="0"/></linearGradient>',
         f'<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#1b2340" stop-opacity=".9"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>',
         "</defs>",
         f'<rect width="{W}" height="{H}" fill="{BG}"/>',
         f'<ellipse cx="{(x0+x1)/2:.0f}" cy="{(top+bot)/2:.0f}" rx="{(x1-x0)*0.95:.0f}" ry="{(bot-top)*0.62:.0f}" fill="url(#glow)"/>']

    def text(x, y, s, size, fill=INK, wt=400, fam=SANS, anchor="start", op=1, extra=""):
        o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{wt}" '
                 f'fill="{fill}" text-anchor="{anchor}" opacity="{op:.3f}" {extra}>{s}</text>')

    # ---- header
    tx, ty, ts = L["title"]
    tlines = [TITLE]
    if fmt == "wide":
        tlines = ["Born a week", "sooner"]
    for j, tl in enumerate(tlines):
        text(tx, ty + j * ts * 1.04, escape(tl), ts, INK, 900, SERIF, extra='letter-spacing="-0.5"')
    sx, sy, ss, slh, sw = L["sub"]
    if fmt == "wide":
        sy = ty + (len(tlines) - 1) * ts * 1.04 + 62
    sub_lines = wrap(SUB, ss, sw)
    for j, sl in enumerate(sub_lines):
        text(sx, sy + j * slh, escape(sl), ss, SOFT)
    sub_end = sy + (len(sub_lines) - 1) * slh

    # ---- legend
    lx, ly = L["legend"]
    lsz = L["lab"] + 1.5
    if fmt == "wide":
        ly = sub_end + 58
        items = [(BLUE, "Years when week 40 was the most common"),
                 (ORANGE, "Years when week 39 was the most common")]
        for j, (c, t) in enumerate(items):
            yy = ly + j * (lsz + 13)
            o.append(f'<line x1="{lx}" y1="{yy-lsz*0.32:.1f}" x2="{lx+34}" y2="{yy-lsz*0.32:.1f}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>')
            text(lx + 46, yy, t, lsz, SOFT, 500)
    else:
        for j, (c, t) in enumerate([(BLUE, "week 40 most common"), (ORANGE, "week 39 most common")]):
            yy = top + lsz * 0.9 + j * lsz * 1.7
            o.append(f'<line x1="{x0}" y1="{yy-lsz*0.32:.1f}" x2="{x0+28}" y2="{yy-lsz*0.32:.1f}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>')
            text(x0 + 38, yy, t, lsz, SOFT, 500)

    # ---- x axis (under the ridges)
    ax_y = bot + L["lab"] * 1.75
    for w in range(30, 46, 2):
        if w == 40:
            continue
        text(X(w), ax_y, str(w), L["lab"], DIM, 500, anchor="middle")
    for w, c in ((39, ORANGE), (40, BLUE)):
        text(X(w), ax_y, str(w), L["lab"] * 1.12, c, 700, anchor="middle")
    text((x0 + x1) / 2, ax_y + L["lab"] * 1.75, "week of pregnancy when the baby was born", L["lab"], DIM, 500, anchor="middle")
    o.append(f'<line x1="{x0}" y1="{bot+5:.1f}" x2="{x1}" y2="{bot+5:.1f}" stroke="{FAINT}" stroke-width="1"/>')

    # ---- ridges, oldest at the top, newest in front
    sw_line = 1.7 if fmt != "story" else 2.1
    dots = []
    for i in range(NY):
        g = min(1.0, max(0.0, rv - i))           # growth of this line, 0..1
        if g <= 0:
            break
        e = 1 - (1 - g) ** 3                     # ease out
        col = BLUE if MODE[i] == 40 else ORANGE
        grad = "gb" if MODE[i] == 40 else "go"
        b = base(i)
        ys = b - CURVES[i] * k * e
        pts = " ".join(f"{X(x):.1f},{y:.1f}" for x, y in zip(XS, ys))
        o.append(f'<path d="M{X(W0):.1f},{b+step*1.2:.1f} L{pts.replace(" ", " L")} L{X(W1):.1f},{b+step*1.2:.1f} Z" fill="{BG}"/>')
        o.append(f'<path d="M{X(W0):.1f},{b:.1f} L{pts.replace(" ", " L")} L{X(W1):.1f},{b:.1f} Z" fill="url(#{grad})"/>')
        newest = anim and (i == int(np.ceil(rv)) - 1) and rv < NY
        o.append(f'<polyline points="{pts}" fill="none" stroke="{"#ffffff" if newest else col}" '
                 f'stroke-width="{sw_line*(1.5 if newest else 1):.2f}" stroke-linejoin="round" stroke-linecap="round" opacity="{0.45+0.55*e:.2f}"/>')
        dots.append((X(MODE[i]), b - PCT[i].max() * k * e, col, e))
    # guide lines for weeks 39 and 40, over the ridges, very light
    for w, c in ((39, ORANGE), (40, BLUE)):
        o.append(f'<line x1="{X(w):.1f}" y1="{top-6:.1f}" x2="{X(w):.1f}" y2="{bot+5:.1f}" stroke="{c}" stroke-width="1" stroke-dasharray="2 5" opacity=".42"/>')
        text(X(w), top - 14, str(w), L["lab"] * 1.12, c, 700, anchor="middle")
    for (dx, dy, c, e) in dots:
        o.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{sw_line*1.75:.2f}" fill="#fff" stroke="{c}" stroke-width="{sw_line*0.9:.2f}" opacity="{e:.2f}"/>')

    # ---- year labels on the left
    cur = int(np.ceil(rv)) - 1 if anim and rv < NY else None
    for i, y in enumerate(YEARS):
        if i >= rv:
            break
        show = (y % 5 == 0) or i == 0 or i == NY - 1
        if y in (1970, 2025):
            show = False
        if cur is not None and abs(i - cur) < 4 and i != cur:
            show = False
        if i == cur:
            text(x0 - 12, base(i) + L["lab"] * 0.5, str(y), L["lab"] * 1.75, "#fff", 700, anchor="end")
        elif show:
            text(x0 - 12, base(i) + L["lab"] * 0.34, str(y), L["lab"], DIM, 500, anchor="end")

    # ---- callouts on the right
    cx, cw, cs, clh = L["call"]
    blocks = []
    for (yr, head, col, body) in CALLOUTS:
        i = YEARS.index(yr)
        lines = wrap(body.format(**FACTS), cs, cw)
        h = cs * 1.25 + len(lines) * clh
        blocks.append([i, head, col, lines, h, base(i)])
    ys_ = []
    for n, bl in enumerate(blocks):
        want = bl[5] - cs * 0.9
        if n == len(blocks) - 1:
            want = min(want, bot - bl[4] + cs * 0.5)
            want = max(want, bl[5] - bl[4] + cs * 0.4)
        ys_.append(want)
    for n in range(len(blocks) - 2, -1, -1):
        limit = ys_[n + 1] - blocks[n][4] - cs * 1.1
        if n > 0:
            ys_[n] = min(ys_[n], limit)
    for bl, y_top in zip(blocks, ys_):
        i, head, col, lines, h, by = bl
        op = 1.0 if not anim else min(1.0, max(0.0, (rv - i - 0.4) / 2.2))
        if op <= 0:
            continue
        hy = y_top + cs * 1.05
        elbow = cx - 16
        o.append(f'<path d="M{x1+6:.1f},{by:.1f} L{elbow:.1f},{by:.1f} L{elbow:.1f},{hy-cs*0.38:.1f} L{cx-6:.1f},{hy-cs*0.38:.1f}" fill="none" stroke="{col}" stroke-width="1.2" opacity="{0.75*op:.3f}"/>')
        o.append(f'<circle cx="{x1+6:.1f}" cy="{by:.1f}" r="2.6" fill="{col}" opacity="{op:.3f}"/>')
        text(cx, hy, head, cs * 1.16, col, 700, op=op)
        for j, ln in enumerate(lines):
            text(cx, hy + (j + 1) * clh + 1, escape(ln), cs, INK, 400, op=op * 0.93)

    # ---- footer
    fx, fy, fs, flh, fw = L["foot"]
    if fmt == "wide":
        fy = H - 80 - (len(wrap(NOTE, fs, fw)) + len(wrap(SOURCE, fs, fw))) * flh - 8
    yy = fy
    for ln in wrap(NOTE, fs, fw):
        text(fx, yy, escape(ln), fs, DIM)
        yy += flh
    yy += 4
    one = SOURCE + "  ·  " + CREDIT
    split = fmt == "wide" or width(one, fs) > fw
    for ln in wrap(SOURCE if split else one, fs, fw):
        text(fx, yy, escape(ln), fs, DIM)
        yy += flh
    if split:
        text(fx, yy + 2, CREDIT, fs, DIM)
    o.append("</svg>")
    return "\n".join(o)


def render(svg, png, zoom=2):
    p = png[:-4] + ".svg"
    open(p, "w").write(svg)
    subprocess.run(["rsvg-convert", "-z", str(zoom), p, "-o", png], check=True)
    os.remove(p)


def frames(fmt, outdir, fps=30):
    os.makedirs(outdir, exist_ok=True)
    per = 5.4                       # frames per year
    lead, hold = int(0.5 * fps), int(4.0 * fps)
    seq = [0.0] * lead + [min(NY, (f + 1) / per) for f in range(int(NY * per) + 12)] + [None] * hold
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda t: render(build(fmt, reveal=t[1]), os.path.join(outdir, f"f{t[0]:04d}.png"), zoom=1), enumerate(seq)))
    print(len(seq), "frames")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "stills":
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        names = {"portrait": "born_a_week_sooner_portrait_4x5.png", "square": "born_a_week_sooner_square_1x1.png",
                 "story": "born_a_week_sooner_story_9x16.png", "wide": "born_a_week_sooner_wide_16x9.png"}
        for fmt in (sys.argv[3:] or names):
            render(build(fmt), os.path.join(out, names[fmt]))
            print("wrote", names[fmt])
    elif cmd == "frames":
        frames(sys.argv[2], sys.argv[3])
