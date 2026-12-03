#!/usr/bin/env python3
"""All charts for "Born a week sooner", in the light style.

  python3 charts.py stills OUTDIR            every chart as PNG in four shapes
  python3 charts.py frames NAME FMT DIR      animation frames for a ridgeline (NAME = weeks | age)

Needs data.json and more.json beside this file, rsvg-convert on the PATH, and the macOS
fonts Charter and Helvetica Neue.
"""
import json, os, subprocess, sys
from html import escape
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WD = json.load(open(os.path.join(HERE, "data.json")))
MD = json.load(open(os.path.join(HERE, "more.json")))

BG, INK, SOFT, DIM, RULE, GRID = "#f3f0e8", "#1b1a18", "#4a4741", "#7d796f", "#bfb9aa", "#dfdacd"
COL = {"A": "#2a6592", "B": "#c14f2c", "G": "#8a857a", "B2": "#d9903f", "A2": "#6f9dbd"}
SANS, SERIF = "Helvetica Neue, Helvetica, Arial, sans-serif", "Charter, Georgia, serif"
FACE = {("sans", 400): ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
        ("sans", 500): ("/System/Library/Fonts/HelveticaNeue.ttc", 10),
        ("sans", 700): ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
        ("serif", 400): ("/System/Library/Fonts/Supplemental/Charter.ttc", 0),
        ("serif", 700): ("/System/Library/Fonts/Supplemental/Charter.ttc", 3)}
_F = {}
SOURCE = ("Data: NCHS birth certificates, from the U.S. Harmonized Vital Statistics Microdata "
          "(doi.org/10.5281/zenodo.20326150). Chart: Yoel Plutchok.")


def width(s, size, fam="sans", wt=400):
    if (fam, wt) not in _F:
        p, i = FACE[(fam, wt)]
        _F[(fam, wt)] = ImageFont.truetype(p, 100, index=i)
    return _F[(fam, wt)].getlength(s) * size / 100


def wrap(s, size, maxw, fam="sans", wt=400):
    lines, cur = [], ""
    for word in s.split():
        t = (cur + " " + word).strip()
        if cur and width(t, size, fam, wt) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + ([cur] if cur else [])


def T(o, x, y, s, size, fill=INK, wt=400, fam="sans", anchor="start", op=1.0):
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{SANS if fam == "sans" else SERIF}" font-size="{size:.2f}" '
             f'font-weight="{wt}" fill="{fill}" text-anchor="{anchor}"' + (f' opacity="{op:.3f}"' if op < 1 else "") + f'>{escape(str(s))}</text>')


def pc(v, d=0):
    return f"{v:.{d}f}%"


def lboz(g):
    oz = g / 28.349523
    lb, r = int(oz // 16), round(oz % 16)
    if r == 16:
        lb, r = lb + 1, 0
    return f"{lb} lb {r} oz"


# ------------------------------------------------------------------ ridgelines
def weeks_spec():
    yrs, wk, pct = WD["years"], WD["weeks"], np.array(WD["pct"])
    mode = [wk[int(np.argmax(r))] for r in pct]
    sh = lambda y, lo, hi=99: float(sum(v for w, v in zip(wk, pct[yrs.index(y)]) if lo <= w <= hi))
    first39 = next(y for y, m in zip(yrs, mode) if m == 39)
    f = dict(w40_1969=pc(sh(1969, 40, 40)), late_1969=pc(sh(1969, 41)), w38_2006=pc(sh(2006, 38, 38)),
             w38_2013=pc(sh(2013, 38, 38)), w39_2006=pc(sh(2006, 39, 39)), w39_2013=pc(sh(2013, 39, 39)),
             w39_2024=pc(sh(2024, 39, 39)), late_2024=pc(sh(2024, 41)), ces_1996=pc(WD["cesarean"]["1996"]),
             ces_2009=pc(WD["cesarean"]["2009"]), ind_2024=pc(WD["induced"]["2024"]), ces_1989=pc(WD["cesarean"]["1989"]))
    i95 = yrs.index(first39)
    gap = (pct[i95][wk.index(39)] - pct[i95][wk.index(40)]) / 100 * WD["n_year"][i95]
    f.update(gap=f"{round(gap, -2):,.0f}", mean0=f"{WD['mean'][str(yrs[0])]:.1f}", mean1=f"{WD['mean'][str(yrs[-1])]:.1f}",
             days=f"{(WD['mean'][str(yrs[0])] - WD['mean'][str(yrs[-1])]) * 7:.0f}", nrep=str(round(WD["N_rep"] / 1e6)),
             oe_late=pc(WD["oe2024_late"]), first39=str(first39))
    return dict(
        name="weeks", years=yrs, xs=wk, pct=pct, x0=29.6, x1=45.6, facts=f,
        colors=["A" if m == 40 else "B" for m in mode], dotx=mode,
        legend=[("A", "Years when week 40 was the most common"), ("B", "Years when week 39 was the most common")],
        ticks=[30, 32, 34, 36, 38, 42, 44], hi={39: "B", 40: "A"}, xlabel="Week of pregnancy when the baby was born",
        title="Born a week sooner",
        sub=("For decades, the most common week to be born in the United States was week 40 of pregnancy. "
             f"Since {first39} it has been week 39. Each line is one year of births, {yrs[0]} to {yrs[-1]}."),
        callouts=[(1969, "1969", "A", "Week 40 is the most common week to be born, with {w40_1969} of births. Another {late_1969} come at week 41 or later."),
                  (first39, str(first39), "B", "Week 39 passes week 40 for the first time, by about {gap} births. It has stayed ahead every year since."),
                  (2010, "2006 to 2013", "B", "Hospitals cut back on scheduling births before week 39 without a medical reason. Week 38 falls from {w38_2006} to {w38_2013}. Week 39 jumps from {w39_2006} to {w39_2013}."),
                  (2024, "2024", "B", "{w39_2024} of babies arrive in week 39. Only {late_2024} come at week 41 or later. Labor is induced in {ind_2024} of births.")],
        note=(f"Share of each year's births by completed week of pregnancy, counted from the last menstrual period, the one "
              f"measure recorded in all {len(yrs)} years. {round(WD['N'] / 1e6)} million birth records. By the newer obstetric estimate, "
              f"week 39 holds {WD['oe2024_39']:.0f}% of 2024 births."))


def age_spec():
    a = MD["age"]
    yrs, ages, pct = a["years"], a["ages"], np.array(a["pct"])
    g = lambda k, y: a[k][yrs.index(y)]
    cross = next(y for y in yrs if g("a30", y) > g("u25", y))
    teen_pk = yrs[int(np.argmax(a["teen"]))]
    f = dict(teen_pk=pc(g("teen", teen_pk)), u25_pk=pc(g("u25", teen_pk)), a30_2024=pc(g("a30", 2024)), teen_2024=pc(g("teen", 2024)),
             first_2024=f"{g('first', 2024):.1f}", first_1970=f"{g('first', 1970):.1f}", u25_1975=pc(g("u25", 1975)))
    return dict(
        name="age", years=yrs, xs=ages, pct=pct, x0=13.0, x1=46.0, facts=f, cross=cross, teen_pk=teen_pk,
        colors=["A" if g("u25", y) >= g("a30", y) else "B" for y in yrs], dotx=a["median"],
        legend=[("A", "Years with more births to mothers under 25"), ("B", "Years with more births to mothers 30 and older"),
                ("dot", "Median age")],
        ticks=[15, 20, 35, 40, 45], hi={25: "A", 30: "B"}, xlabel="Mother's age when the baby was born",
        title="Motherhood after 30",
        sub=(f"In 1975, most American babies ({f['u25_1975']}) had a mother under 25. In 2024, most ({f['a30_2024']}) had a mother "
             f"of 30 or older. Each line is one year of births, {yrs[0]} to {yrs[-1]}."),
        callouts=[(yrs[0], "The diagonal ridge", "A", "This is the baby boom. Women born in the 1946–47 surge in births are in their early twenties, one year older on each line."),
                  (teen_pk, str(teen_pk), "A", "Teen births peak. Mothers under 20 have {teen_pk} of all babies, and {u25_pk} of babies have a mother under 25."),
                  (cross, str(cross), "B", "For the first time, more babies are born to mothers 30 and older than to mothers under 25."),
                  (2024, "2024", "B", "{a30_2024} of babies have a mother of 30 or older. Teen mothers have {teen_2024}. First-time mothers average {first_2024} years old, up from {first_1970} in 1970.")],
        note=(f"Share of each year's births by the mother's age in completed years. {round(a['rows'] / 1e6)} million birth records. "
              "Before 1985 some states filed a 50% sample of births, and those years are weighted."))


def curves_of(S):
    if "_c" not in S:
        xs = np.arange(S["x0"], S["x1"] + 1e-9, 0.1)
        S["_xs"] = xs
        S["_c"] = [np.clip(PchipInterpolator(S["xs"], r)(xs), 0, None) for r in S["pct"]]
        S["_dot"] = [float(PchipInterpolator(S["xs"], r)(d)) for r, d in zip(S["pct"], S["dotx"])]
    return S["_xs"], S["_c"]


def ridge_chart(o, rect, S, fs, reveal=None, callouts=True, legend=True, thin=1):
    rx0, ry0, rx1, ry1 = rect
    xs, C = curves_of(S)
    yrs = S["years"]
    NY = len(yrs)
    anim = reveal is not None
    rv = NY if reveal is None else reveal
    px0 = rx0 + fs * 3.3
    cw = min((rx1 - rx0) * 0.36, fs * 19) if callouts else 0
    px1 = rx1 - cw - fs * 2.4 if callouts else rx1 - fs * 0.6
    # legend, flowing left to right
    lx, ly = px0, ry0 + fs * 0.95
    if not legend:
        ly = ry0 - fs * 0.9
    for key, t in (S["legend"] if legend else []):
        w = fs * 2.5 + width(t, fs, wt=500)
        if lx + w > rx1 and lx > px0:
            lx, ly = px0, ly + fs * 1.6
        if key == "dot":
            o.append(f'<circle cx="{lx + fs*0.5:.1f}" cy="{ly - fs*0.33:.1f}" r="{fs*0.26:.2f}" fill="{BG}" stroke="{INK}" stroke-width="{fs*0.11:.2f}"/>')
            T(o, lx + fs * 1.3, ly, t, fs, SOFT, 500)
            lx += w - fs * 0.6 + fs * 1.7
        else:
            o.append(f'<line x1="{lx:.1f}" y1="{ly - fs*0.33:.1f}" x2="{lx + fs*1.7:.1f}" y2="{ly - fs*0.33:.1f}" stroke="{COL[key]}" stroke-width="{fs*0.2:.2f}" stroke-linecap="round"/>')
            T(o, lx + fs * 2.2, ly, t, fs, SOFT, 500)
            lx += w + fs * 1.7
    top, bot = ly + fs * 2.9, ry1 - fs * 3.5
    pmax, peak0, rows = max(float(c.max()) for c in C), float(C[0].max()), S.get("rows", 9.5)
    step = (bot - top - 6) / ((NY - 1) + peak0 * rows / pmax)
    k = rows * step / pmax
    base0 = top + peak0 * k + 6
    X = lambda v: px0 + (v - S["x0"]) / (S["x1"] - S["x0"]) * (px1 - px0)
    base = lambda i: base0 + i * step
    sw = fs * 0.105
    # x axis
    ay = bot + fs * 1.75
    for t in S["ticks"]:
        T(o, X(t), ay, t, fs, DIM, 400, anchor="middle")
    o.append(f'<line x1="{px0:.1f}" y1="{bot + 5:.1f}" x2="{px1:.1f}" y2="{bot + 5:.1f}" stroke="{RULE}" stroke-width="1"/>')
    T(o, (px0 + px1) / 2, ay + fs * 1.65, S["xlabel"], fs, DIM, 400, anchor="middle")
    dots = []
    cur = int(np.ceil(rv)) - 1 if anim and rv < NY else None
    for i in range(NY):
        g = min(1.0, max(0.0, rv - i))
        if g <= 0:
            break
        e = 1 - (1 - g) ** 3
        c, b = COL[S["colors"][i]], base(i)
        pts = [f"{X(x):.1f},{b - v * k * e:.1f}" for x, v in zip(xs[::thin], C[i][::thin])]
        d = " L".join(pts)
        o.append(f'<path d="M{X(S["x0"]):.1f},{b + step*1.2:.1f} L{d} L{X(S["x1"]):.1f},{b + step*1.2:.1f} Z" fill="{BG}"/>')
        o.append(f'<path d="M{X(S["x0"]):.1f},{b:.1f} L{d} L{X(S["x1"]):.1f},{b:.1f} Z" fill="{c}" opacity=".13"/>')
        hot = i == cur
        o.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{INK if hot else c}" stroke-width="{sw*(1.7 if hot else 1):.2f}" '
                 f'stroke-linejoin="round" stroke-linecap="round" opacity="{0.4 + 0.6*e:.2f}"/>')
        dots.append((X(S["dotx"][i]), b - S["_dot"][i] * k * e, c, e))
    for xv, key in S["hi"].items():
        o.append(f'<line x1="{X(xv):.1f}" y1="{top - 6:.1f}" x2="{X(xv):.1f}" y2="{bot + 5:.1f}" stroke="{COL[key]}" stroke-width="1" stroke-dasharray="2 5" opacity=".55"/>')
        T(o, X(xv), top - fs * 0.95, xv, fs * 1.1, COL[key], 700, anchor="middle")
        T(o, X(xv), ay, xv, fs * 1.1, COL[key], 700, anchor="middle")
    for dx, dy, c, e in dots:
        o.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{sw*1.55:.2f}" fill="{BG}" stroke="{c}" stroke-width="{sw*0.95:.2f}" opacity="{e:.2f}"/>')
    for i, y in enumerate(yrs):
        if i >= rv:
            break
        show = (y % 5 == 0 and y - yrs[0] > 2 and yrs[-1] - y > 2) or i in (0, NY - 1)
        if cur is not None and abs(i - cur) < 4 and i != cur:
            show = False
        if i == cur:
            T(o, px0 - fs * 0.7, base(i) + fs * 0.5, y, fs * 1.6, INK, 700, anchor="end")
        elif show:
            T(o, px0 - fs * 0.7, base(i) + fs * 0.34, y, fs, DIM, 400, anchor="end")
    if not callouts:
        return
    cx, cs = px1 + fs * 2.4, fs * 1.22
    clh = cs * 1.42
    blocks = []
    for yr, head, key, body in S["callouts"]:
        i = yrs.index(yr)
        lines = wrap(body.format(**S["facts"]), cs, cw)
        blocks.append([i, head, COL[key], lines, cs * 1.25 + len(lines) * clh, base(i)])
    ys = [b[5] - cs * 0.9 for b in blocks]
    ys[-1] = max(min(ys[-1], bot - blocks[-1][4] + cs * 0.5), blocks[-1][5] - blocks[-1][4] + cs * 0.4)
    for n in range(len(blocks) - 2, 0, -1):
        ys[n] = min(ys[n], ys[n + 1] - blocks[n][4] - cs * 1.1)
    for n in range(1, len(blocks) - 1):
        ys[n] = max(ys[n], ys[n - 1] + blocks[n - 1][4] + cs * 0.9)
    S["_callout_layout"] = [(i, head, col, lines, yt, by) for (i, head, col, lines, h, by), yt in zip(blocks, ys)]
    for (i, head, col, lines, h, by), yt in zip(blocks, ys):
        op = 1.0 if not anim else min(1.0, max(0.0, (rv - i - 0.4) / 2.2))
        if op <= 0:
            continue
        hy, elbow = yt + cs * 1.05, cx - fs * 1.1
        o.append(f'<path d="M{px1 + 6:.1f},{by:.1f} L{elbow:.1f},{by:.1f} L{elbow:.1f},{hy - cs*0.36:.1f} L{cx - 6:.1f},{hy - cs*0.36:.1f}" fill="none" stroke="{col}" stroke-width="1.2" opacity="{0.8*op:.3f}"/>')
        o.append(f'<circle cx="{px1 + 6:.1f}" cy="{by:.1f}" r="2.6" fill="{col}" opacity="{op:.3f}"/>')
        T(o, cx, hy, head, cs * 1.12, col, 700, op=op)
        for j, ln in enumerate(lines):
            T(o, cx, hy + (j + 1) * clh + 1, ln, cs, INK, 400, op=op)


# ------------------------------------------------------------------ line charts
def spread(items, gap):
    """items = [target_y, ...]; returns ys moved apart so none is closer than gap."""
    order = sorted(range(len(items)), key=lambda i: items[i])
    ys = list(items)
    for a, b in zip(order, order[1:]):
        if ys[b] - ys[a] < gap:
            ys[b] = ys[a] + gap
    shift = max(0, (ys[order[-1]] - items[order[-1]]) / 2) if len(order) > 1 else 0
    return [y - shift for y in ys]


def line_panel(o, rect, P, fs):
    x0, y0, x1, y1 = rect
    L, R = x0 + P.get("left", 3.6) * fs, x1 - P.get("right", 1.0) * fs
    Tp, B = y0 + fs * 2.6, y1 - fs * (3.7 if P.get("xlabel") else 2.1)
    T(o, x0, y0 + fs * 1.05, P["title"], fs * 1.1, INK, 700)
    if P.get("legend"):
        lx, ly = x0, y0 + fs * 2.75
        for col_, name in P["legend"]:
            w_ = fs * 2.3 + width(name, fs * 0.97) + fs * 1.6
            if lx + w_ > x1 and lx > x0:
                lx, ly = x0, ly + fs * 1.5
            o.append(f'<line x1="{lx:.1f}" y1="{ly - fs*0.33:.1f}" x2="{lx + fs*1.6:.1f}" y2="{ly - fs*0.33:.1f}" stroke="{col_}" stroke-width="{fs*0.2:.2f}" stroke-linecap="round"/>')
            T(o, lx + fs * 2.1, ly, name, fs * 0.97, SOFT, 400)
            lx += w_
        Tp = ly + fs * 1.6
    X = lambda yr: L + (yr - P["xmin"]) / (P["xmax"] - P["xmin"]) * (R - L)
    Y = lambda v: B - (v - P["ymin"]) / (P["ymax"] - P["ymin"]) * (B - Tp)
    for t in P["yticks"]:
        base_ = t == P["ymin"]
        o.append(f'<line x1="{L:.1f}" y1="{Y(t):.1f}" x2="{R:.1f}" y2="{Y(t):.1f}" stroke="{RULE if base_ else GRID}" stroke-width="1"/>')
        T(o, L - fs * 0.6, Y(t) + fs * 0.34, P["yfmt"](t), fs, DIM, 400, anchor="end")
    for t in P["xticks"]:
        T(o, X(t), B + fs * 1.55, t, fs, DIM, 400, anchor="middle")
        o.append(f'<line x1="{X(t):.1f}" y1="{B:.1f}" x2="{X(t):.1f}" y2="{B + fs*0.35:.1f}" stroke="{RULE}" stroke-width="1"/>')
    if P.get("xlabel"):
        T(o, (L + R) / 2, B + fs * 3.2, P["xlabel"], fs, DIM, 400, anchor="middle")
    for (v, label) in P.get("refs", []):
        o.append(f'<line x1="{L:.1f}" y1="{Y(v):.1f}" x2="{R:.1f}" y2="{Y(v):.1f}" stroke="{INK}" stroke-width="1" stroke-dasharray="4 4"/>')
        T(o, L + fs * 0.4, Y(v) - fs * 0.5, label, fs * 0.95, SOFT, 400)
    for (a, b, lines) in P.get("gaps", []):
        o.append(f'<rect x="{X(a):.1f}" y="{Tp:.1f}" width="{X(b) - X(a):.1f}" height="{B - Tp:.1f}" fill="{GRID}" opacity=".55"/>')
        for j, ln in enumerate(lines):
            T(o, (X(a) + X(b)) / 2, B - fs * (0.8 + 1.25 * (len(lines) - 1 - j)), ln, fs * 0.86, DIM, 400, anchor="middle")
    ends = []
    for s in P["series"]:
        seg, prev = [], None
        d = ""
        for yr, v in zip(s["years"], s["vals"]):
            if v is None:
                prev = None
                continue
            d += ("M" if prev is None or yr - prev > 1 else "L") + f"{X(yr):.1f},{Y(v):.1f} "
            prev = yr
        o.append(f'<path d="{d}" fill="none" stroke="{s["color"]}" stroke-width="{fs*s.get("w", 0.19):.2f}" stroke-linejoin="round" stroke-linecap="round"/>')
        if s.get("dots"):
            for yr, v in zip(s["years"], s["vals"]):
                if v is not None:
                    o.append(f'<circle cx="{X(yr):.1f}" cy="{Y(v):.1f}" r="{fs*0.24:.2f}" fill="{BG}" stroke="{s["color"]}" stroke-width="{fs*0.13:.2f}"/>')
        if s.get("label"):
            ends.append((Y(s["vals"][-1]), s))
    if ends:
        ys = spread([e[0] for e in ends], fs * 1.3)
        for (ty, s), ly in zip(ends, ys):
            ex = X(s["years"][-1])
            o.append(f'<circle cx="{ex:.1f}" cy="{ty:.1f}" r="{fs*0.24:.2f}" fill="{s["color"]}"/>')
            if abs(ly - ty) > 1:
                o.append(f'<line x1="{ex + fs*0.4:.1f}" y1="{ty:.1f}" x2="{ex + fs*0.9:.1f}" y2="{ly:.1f}" stroke="{s["color"]}" stroke-width="1"/>')
            T(o, ex + fs * 1.1, ly + fs * 0.34, s["label"], fs, s["color"], 700)
    for n in P.get("notes", []):
        px, py = X(n["yr"]), Y(n["v"])
        col = n.get("color", INK)
        o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{fs*0.27:.2f}" fill="{BG}" stroke="{col}" stroke-width="{fs*0.14:.2f}"/>')
        tx, ty = px + n.get("dx", 0) * fs, py + n.get("dy", -1) * fs
        for j, ln in enumerate(n["lines"]):
            T(o, tx, ty + j * fs * 1.25, ln, fs, INK if j else col, 700 if j == 0 else 400, anchor=n.get("anchor", "middle"))


def twins_spec():
    t = MD["twins"]
    yrs, tw, tr = t["years"], t["twin"], t["trip"]
    ip, jp = int(np.argmax(tw)), int(np.argmax(tr))
    f = dict(t0=f"{tw[0]:.1f}", tp=f"{tw[ip]:.1f}", tpy=yrs[ip], t1=f"{tw[-1]:.1f}", r0=f"{tr[0]:.0f}", rp=f"{tr[jp]:.0f}",
             rpy=yrs[jp], r1=f"{tr[-1]:.0f}", drop=pc(100 * (1 - tr[-1] / tr[jp])), ratio=tw[ip] / tw[0], rratio=tr[jp] / tr[0])
    return dict(
        name="twins", facts=f, title="Twins nearly doubled. Triplets soared, then fell.",
        sub=(f"Twin births rose from {f['t0']} per 1,000 births in {yrs[0]} to a peak of {f['tp']} in {f['tpy']}. Births of triplets "
             f"or more peaked in {f['rpy']} and have fallen {f['drop']} since."),
        note=f"Babies born as twins, and as triplets or more, per births that year, {yrs[0]} to {yrs[-1]}. Before 1985 some states filed a 50% sample of births, and those years are weighted.",
        split=[0.52, 0.48],
        panels=[dict(title="Twins per 1,000 births", xmin=yrs[0], xmax=yrs[-1], ymin=0, ymax=40, yticks=[0, 10, 20, 30, 40], yfmt=str,
                     xticks=[1980, 1990, 2000, 2010, 2020], right=2.2,
                     series=[dict(years=yrs, vals=tw, color=COL["A"])],
                     notes=[dict(yr=yrs[0], v=tw[0], lines=[f["t0"], str(yrs[0])], dx=0.2, dy=-2.4, anchor="start", color=COL["A"]),
                            dict(yr=yrs[ip], v=tw[ip], lines=[f["tp"], f"peak, {yrs[ip]}"], dy=-2.4, color=COL["A"]),
                            dict(yr=yrs[-1], v=tw[-1], lines=[f["t1"], str(yrs[-1])], dx=0, dy=1.9, anchor="end", color=COL["A"])]),
                dict(title="Triplets or more per 100,000 births", xmin=yrs[0], xmax=yrs[-1], ymin=0, ymax=220, yticks=[0, 50, 100, 150, 200], yfmt=str,
                     xticks=[1980, 1990, 2000, 2010, 2020], right=2.2,
                     series=[dict(years=yrs, vals=tr, color=COL["B"])],
                     notes=[dict(yr=yrs[0], v=tr[0], lines=[f["r0"], str(yrs[0])], dx=0.2, dy=-2.4, anchor="start", color=COL["B"]),
                            dict(yr=yrs[jp], v=tr[jp], lines=[f["rp"], f"peak, {yrs[jp]}"], dx=-0.9, dy=-0.6, anchor="end", color=COL["B"]),
                            dict(yr=yrs[-1], v=tr[-1], lines=[f["r1"], str(yrs[-1])], dx=0, dy=-2.4, anchor="end", color=COL["B"])])])


def weight_spec():
    b = MD["bw"]
    yrs, v = b["years"], b["all"]
    ip = int(np.argmax(v))
    w39 = b["wk39"]
    f = dict(pk=f"{v[ip]:,.0f}", pky=yrs[ip], pklb=lboz(v[ip]), now=f"{v[-1]:,.0f}", nowlb=lboz(v[-1]), diff=f"{v[ip] - v[-1]:.0f}",
             oz=f"{(v[ip] - v[-1]) / 28.349523:.1f}", s_pk=f"{b['single'][ip]:,.0f}", s_now=f"{b['single'][-1]:,.0f}",
             w39_85=f"{w39['1985']:,.0f}", w39_24=f"{w39['2024']:,.0f}", first=f"{v[0]:,.0f}")
    return dict(
        name="weight", facts=f, title="Newborns weigh four ounces less than in the 1980s",
        sub=(f"The average weight at birth peaked at {f['pk']} grams ({f['pklb']}) in {f['pky']}. In 2024 it was {f['now']} grams "
             f"({f['nowlb']}). A baby born in week 39 weighs what it did in 1985. Much of the drop comes from babies being born earlier."),
        note=(f"Mean weight of all babies born alive with a recorded weight, {yrs[0]} to {yrs[-1]}. Single babies only: {f['s_pk']} grams in {f['pky']} "
              f"and {f['s_now']} in 2024. Single babies born in week 39: {f['w39_85']} grams in 1985 and {f['w39_24']} in 2024. "
              "Before 1985 some states filed a 50% sample of births, and those years are weighted."),
        split=[1.0],
        panels=[dict(title="Average weight at birth, in grams", xmin=yrs[0], xmax=yrs[-1], ymin=3200, ymax=3400, yticks=[3200, 3250, 3300, 3350, 3400],
                     yfmt=lambda t: f"{t:,}", xticks=[1970, 1980, 1990, 2000, 2010, 2020], right=2.2, left=4.3,
                     series=[dict(years=yrs, vals=v, color=COL["A"])],
                     notes=[dict(yr=yrs[0], v=v[0], lines=[f"{f['first']} g", str(yrs[0])], dx=0.6, dy=1.6, anchor="start", color=COL["A"]),
                            dict(yr=yrs[ip], v=v[ip], lines=[f"{f['pk']} g ({f['pklb']})", f"peak, {yrs[ip]}"], dy=-2.4, color=COL["A"]),
                            dict(yr=yrs[-1], v=v[-1], lines=[f"{f['now']} g ({f['nowlb']})", str(yrs[-1])], dx=0.2, dy=1.8, anchor="end", color=COL["A"])])])


def survival_spec(short=False):
    s = MD["surv"]
    yrs = s["years"]
    full = list(range(yrs[0], yrs[-1] + 1))
    ser = lambda k: [s["bands"][k][yrs.index(y)] if y in yrs else None for y in full]
    B = {k: ser(k) for k in s["bands"]}
    lab = lambda k, d=0: f"{B[k][-1]:.{d}f}%"
    nm = (lambda a, b: b) if short else (lambda a, b: a)
    f = dict(s0=pc(B["b_500"][0]), s1=pc(B["b_500"][-1]), m0=pc(B["c_750"][0]), m1=pc(B["c_750"][-1]),
             k0=pc(B["d_1000"][0]), k1=pc(B["d_1000"][-1]), imr0=f"{s['imr'][str(yrs[0])]:.1f}", imr1=f"{s['imr'][str(yrs[-1])]:.1f}")
    return dict(
        name="survival", facts=f, title="The smallest babies now survive",
        sub=(f"Share of babies alive on their first birthday, by weight at birth. Of babies born at 500 to 749 grams, about a pound and a half, "
             f"{f['s0']} survived in {yrs[0]} and {f['s1']} in {yrs[-1]}."),
        note=(f"Babies born alive to U.S. residents, followed to age one, by weight at birth (NCHS linked birth and infant death files, {yrs[0]} to {yrs[-1]}). "
              "No linked files exist for 1992 to 1994. Babies under 500 grams are not shown."),
        split=[1.0],
        panels=[dict(title="Percent alive on the first birthday, by weight at birth", xmin=yrs[0], xmax=yrs[-1], ymin=0, ymax=100, yticks=[0, 25, 50, 75, 100], yfmt=lambda t: f"{t}%",
                     xticks=[1985, 1995, 2005, 2015] if short else [1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020], right=11.9 if short else 13.6, gaps=[(1991.5, 1994.5, ["no files", "1992–94"])],
                     series=[dict(years=full, vals=B["f_2500"], color=COL["G"], label=nm("2,500 g or more", "2,500 g+") + f"  {lab('f_2500', 1)}"),
                             dict(years=full, vals=B["e_1500"], color=COL["A2"], label="1,500–2,499 g" + f"  {lab('e_1500', 1)}"),
                             dict(years=full, vals=B["d_1000"], color=COL["A"], label="1,000–1,499 g" + f"  {lab('d_1000')}"),
                             dict(years=full, vals=B["c_750"], color=COL["B2"], label="750–999 g" + f"  {lab('c_750')}"),
                             dict(years=full, vals=B["b_500"], color=COL["B"], label="500–749 g" + f"  {lab('b_500')}")],
                     notes=[dict(yr=yrs[0], v=B["b_500"][0], lines=[f["s0"]], dx=0.3, dy=1.6, anchor="start", color=COL["B"]),
                            dict(yr=yrs[0], v=B["c_750"][0], lines=[f["m0"]], dx=0.3, dy=1.6, anchor="start", color=COL["B2"]),
                            dict(yr=yrs[0], v=B["d_1000"][0], lines=[f["k0"]], dx=0.3, dy=1.6, anchor="start", color=COL["A"])])])


def line_chart(o, rect, S, fs):
    x0, y0, x1, y1 = rect
    gap, y = fs * 1.6, y0
    h = (y1 - y0) - gap * (len(S["panels"]) - 1)
    for P, frac in zip(S["panels"], S["split"]):
        line_panel(o, (x0, y, x1, y + h * frac), P, fs)
        y += h * frac + gap


def bars_spec():
    yrs, wk, pct = WD["years"], WD["weeks"], np.array(WD["pct"])
    g = lambda y, w: float(pct[yrs.index(y)][wk.index(w)])
    return dict(weeks=list(range(34, 45)), a=[g(1969, w) for w in range(34, 45)], b=[g(2024, w) for w in range(34, 45)])


def bars_chart(o, rect, S, fs):
    x0, y0, x1, y1 = rect
    L, R, Tp, B = x0 + fs * 3.2, x1 - fs * 0.5, y0 + fs * 2.4, y1 - fs * 3.6
    lx = L
    for key, t in (("G", "1969"), ("B", "2024")):
        o.append(f'<rect x="{lx:.1f}" y="{y0 + fs*0.2:.1f}" width="{fs*1.0:.1f}" height="{fs*1.0:.1f}" fill="{COL[key]}"/>')
        T(o, lx + fs * 1.4, y0 + fs * 1.08, t, fs, SOFT, 500)
        lx += fs * 5
    Y = lambda v: B - v / 32 * (B - Tp)
    for t in (0, 10, 20, 30):
        o.append(f'<line x1="{L:.1f}" y1="{Y(t):.1f}" x2="{R:.1f}" y2="{Y(t):.1f}" stroke="{RULE if t == 0 else GRID}" stroke-width="1"/>')
        T(o, L - fs * 0.6, Y(t) + fs * 0.34, f"{t}%", fs, DIM, 400, anchor="end")
    n = len(S["weeks"])
    bw = (R - L) / n
    for j, w in enumerate(S["weeks"]):
        xa = L + j * bw + bw * 0.12
        ww = bw * 0.36
        for q, (v, key) in enumerate(((S["a"][j], "G"), (S["b"][j], "B"))):
            o.append(f'<rect x="{xa + q*(ww + bw*0.04):.1f}" y="{Y(v):.1f}" width="{ww:.1f}" height="{B - Y(v):.1f}" fill="{COL[key]}"/>')
            if w in (38, 39, 40, 41):
                T(o, xa + q * (ww + bw * 0.04) + ww / 2, Y(v) - fs * 0.45, f"{v:.0f}", fs * 0.9, COL[key] if key == "B" else SOFT, 700, anchor="middle")
        T(o, xa + ww + bw * 0.02, B + fs * 1.5, w, fs, INK if w in (39, 40) else DIM, 700 if w in (39, 40) else 400, anchor="middle")
    T(o, (L + R) / 2, B + fs * 3.15, "Week of pregnancy when the baby was born", fs, DIM, 400, anchor="middle")


# ------------------------------------------------------------------ posters
FORMATS = {"portrait": dict(W=1080, H=1350, pad=62, ts=66, ss=24.5, fo=15, lab=15.5),
           "square": dict(W=1080, H=1080, pad=52, ts=52, ss=20.5, fo=13.2, lab=13.6),
           "story": dict(W=1080, H=1920, pad=64, ts=72, ss=27.5, fo=16.5, lab=17.5, safe=(230, 200)),
           "wide": dict(W=1920, H=1080, pad=84, ts=62, ss=25, fo=15.5, lab=16.5, col=520)}
NAMES = {"portrait": "portrait_4x5", "square": "square_1x1", "story": "story_9x16", "wide": "wide_16x9"}


def frame(fmt, S):
    F = FORMATS[fmt]
    W, H, pad = F["W"], F["H"], F["pad"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', f'<rect width="{W}" height="{H}" fill="{BG}"/>']
    st, sb = F.get("safe", (0, 0))
    colw = F.get("col", W - 2 * pad)
    y = pad + st + (H * 0.1 if fmt == "wide" else 0)
    for ln in wrap(S["title"], F["ts"], colw, "serif", 700):
        y += F["ts"] * (0.86 if y == pad + st + (H * 0.1 if fmt == "wide" else 0) else 1.1)
        T(o, pad, y, ln, F["ts"], INK, 700, "serif")
    y += F["ss"] * 0.75
    for ln in wrap(S["sub"], F["ss"], colw, "serif", 400):
        y += F["ss"] * 1.42
        T(o, pad, y, ln, F["ss"], SOFT, 400, "serif")
    foot = wrap(S["note"], F["fo"], colw) + [None] + wrap(SOURCE, F["fo"], colw)
    fh = sum(F["fo"] * (0.5 if ln is None else 1.42) for ln in foot)
    fy = H - pad - sb - fh
    yy = fy
    for ln in foot:
        if ln is None:
            yy += F["fo"] * 0.5
            continue
        yy += F["fo"] * 1.42
        T(o, pad, yy - F["fo"] * 0.3, ln, F["fo"], DIM, 400)
    if fmt == "wide":
        rect = (pad + colw + 72, pad * 0.8, W - pad, H - pad * 0.8)
    else:
        rect = (pad, y + F["ss"] * 1.6, W - pad, fy - F["fo"] * 0.6)
    return o, rect, F["lab"]


def poster(S, fmt, reveal=None):
    o, rect, fs = frame(fmt, S)
    if "draw" in S:
        S["draw"](o, rect, fs * 1.04)
    elif "pct" in S:
        ridge_chart(o, rect, S, fs, reveal=reveal)
    else:
        line_chart(o, rect, S, fs * 1.08)
    return "\n".join(o + ["</svg>"])


def figure(S, W, H, fs, cls, callouts=True):
    """Chart alone, for the web page (no title, no legend, transparent background)."""
    o = [f'<svg class="{cls}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(S.get("title", "Chart"))}">']
    rect = (2, 2, W - 2, H - 2)
    if "draw" in S:
        S["draw"](o, rect, fs)
    elif "pct" in S:
        ridge_chart(o, rect, S, fs, callouts=callouts, legend=False, thin=3)
    elif "weeks" in S:
        bars_chart(o, rect, S, fs)
    else:
        line_chart(o, rect, S, fs)
    return "\n".join(o + ["</svg>"])


def render(svg, png, zoom=2):
    p = png[:-4] + ".svg"
    open(p, "w").write(svg)
    subprocess.run(["rsvg-convert", "-z", str(zoom), p, "-o", png], check=True)
    os.remove(p)


SPECS = {"weeks": weeks_spec, "age": age_spec, "twins": twins_spec, "weight": weight_spec, "survival": survival_spec}
FILES = {"weeks": "born_a_week_sooner", "age": "motherhood_after_30", "twins": "twins_and_triplets",
         "weight": "four_ounces_lighter", "survival": "smallest_babies_survive"}

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "stills":
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        for name in (sys.argv[3:] or SPECS):
            S = SPECS[name]()
            for fmt in FORMATS:
                render(poster(S, fmt), os.path.join(out, f"{FILES[name]}_{NAMES[fmt]}.png"))
            print("wrote", name)
    elif cmd == "frames":
        from concurrent.futures import ThreadPoolExecutor
        S, fmt, outdir = SPECS[sys.argv[2]](), sys.argv[3], sys.argv[4]
        os.makedirs(outdir, exist_ok=True)
        NY, per = len(S["years"]), 5.4
        curves_of(S)
        seq = [0.0] * 15 + [min(NY, (f + 1) / per) for f in range(int(NY * per) + 12)] + [None] * 120
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(lambda t: render(poster(S, fmt, reveal=t[1]), os.path.join(outdir, f"f{t[0]:04d}.png"), zoom=1), enumerate(seq)))
        print(len(seq), "frames")
