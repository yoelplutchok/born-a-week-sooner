#!/usr/bin/env python3
"""Five more charts: the calendar of birth, twins by mother's age, boys per girls by week,
the parents' ages grid, and the survival grid. Uses extra.json and the helpers in charts.py."""
import json, os
import numpy as np
import charts as C
from charts import T, BG, INK, SOFT, DIM, RULE, GRID, COL, width, wrap, pc

XD = json.load(open(os.path.join(C.HERE, "extra.json")))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NEUTRAL = "#ebe6da"


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    pa, pb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def R(o, x, y, w, h, fill, extra=""):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" {extra}/>')


# ------------------------------------------------------------------ 1. calendar
def calendar_spec():
    c = XD["calendar"]
    val = {(m, d): (r - 1) * 100 for m, d, r, n in c["days"]}
    h = c["holidays"]
    low = lambda m, d: f"{-val[(m, d)]:.0f}%"
    hi = max(val.items(), key=lambda kv: kv[1])
    f = dict(xmas=low(12, 25), ny=low(1, 1), eve=low(12, 24), july4=low(7, 4), val14=f"{val[(2, 14)]:.0f}%", hall=low(10, 31),
             hi=f"{hi[1]:.0f}%", hid=f"{MONTHS[hi[0][0]-1]} {hi[0][1]}", thanks=f"{(1-h['thanksgiving'])*100:.0f}%", labor=f"{(1-h['labor_day'])*100:.0f}%",
             memorial=f"{(1-h['memorial_day'])*100:.0f}%", f13=f"{(1-h['friday13'])*100:.0f}%", f13n=str(h["friday13_n"]),
             sun69=f"{c['weekday']['1969'][6]:.0f}%", sun88=f"{c['weekday']['1988'][6]:.0f}%", sat69=f"{c['weekday']['1969'][5]:.0f}%", sat88=f"{c['weekday']['1988'][5]:.0f}%",
             n=f"{c['births']/1e6:.0f}", sep=f"{val[(9, 20)]:.0f}%", leap=low(2, 29))
    S = dict(name="calendar", facts=f, val=val, title="The days babies are not born",
             sub=(f"Each square is one day of the year. Blue days have fewer births than a normal day, and red days have more. "
                  f"Christmas Day has {f['xmas']} fewer. The days just after it have up to {f['hi']} more."),
             note=(f"Births on each date from 1969 to 1988, the years when the public files give the exact day ({f['n']} million births). Each day is compared "
                   f"with the same weekday in the four weeks before and after it, then averaged over the 20 years. Numbers are percent above or below a normal day. "
                   f"Thanksgiving, Labor Day and Memorial Day move each year, so they are spread over several squares. On the day itself births are "
                   f"{f['thanks']}, {f['labor']} and {f['memorial']} below normal."))
    S["draw"] = lambda o, rect, fs: calendar_chart(o, rect, S, fs)
    return S


def calendar_chart(o, rect, S, fs):
    x0, y0, x1, y1 = rect
    val = S["val"]
    wide = (x1 - x0) / (y1 - y0) > 1.1
    leg = fs * 4.8
    if wide:
        left, top = fs * 2.9, fs * 1.6
        cw = (x1 - x0 - left) / 31
        ch = min((y1 - y0 - top - leg) / 12, cw * 1.5)
    else:
        left, top = fs * 2.0, fs * 1.6
        cw = (x1 - x0 - left) / 12
        ch = min((y1 - y0 - top - leg) / 31, cw * 0.62)
    gx = x0 + left + ((x1 - x0 - left) - cw * (31 if wide else 12)) / 2
    gy = y0 + top
    pad = max(0.8, cw * 0.03)
    for m in range(1, 13):
        for d in range(1, 32):
            cx, cy = (gx + (d - 1) * cw, gy + (m - 1) * ch) if wide else (gx + (m - 1) * cw, gy + (d - 1) * ch)
            if (m, d) not in val:
                continue
            v = val[(m, d)]
            col = mix(NEUTRAL, COL["A"] if v < 0 else COL["B"], abs(v) / 15) if abs(v) >= 1 else NEUTRAL
            R(o, cx + pad, cy + pad, cw - 2 * pad, ch - 2 * pad, col)
            if abs(v) >= 3.5 and ch >= fs * 1.0 and cw >= fs * 1.9:
                T(o, cx + cw / 2, cy + ch / 2 + fs * 0.3, f"{'+' if v > 0 else '−'}{abs(v):.0f}", fs * 0.84, "#ffffff" if abs(v) >= 7 else INK, 700, anchor="middle")
    for m in range(1, 13):
        if wide:
            T(o, gx - fs * 0.6, gy + (m - 0.5) * ch + fs * 0.34, MONTHS[m - 1], fs, SOFT, 500, anchor="end")
        else:
            T(o, gx + (m - 0.5) * cw, gy - fs * 0.55, MONTHS[m - 1], fs, SOFT, 500, anchor="middle")
    for d in ((1, 5, 10, 15, 20, 25, 31) if wide else range(1, 32)):
        if wide:
            T(o, gx + (d - 0.5) * cw, gy - fs * 0.55, d, fs, DIM, 400, anchor="middle")
        elif d == 1 or d % 5 == 0 or d == 31:
            T(o, gx - fs * 0.6, gy + (d - 0.5) * ch + fs * 0.34, d, fs, DIM, 400, anchor="end")
    # legend
    ly = gy + (12 if wide else 31) * ch + fs * 1.3
    bw, n = fs * 1.5, 11
    lx = gx
    T(o, lx, ly + fs * 0.95, "Fewer births", fs, SOFT, 500)
    lx += width("Fewer births", fs, wt=500) + fs * 0.8
    for i in range(n):
        v = -15 + 30 * i / (n - 1)
        R(o, lx + i * bw, ly, bw - 1, fs * 1.2, mix(NEUTRAL, COL["A"] if v < 0 else COL["B"], abs(v) / 15) if abs(v) >= 1 else NEUTRAL)
    for v, a in ((-15, "start"), (0, "middle"), (15, "end")):
        px = lx + (v + 15) / 30 * (n * bw - 1)
        T(o, px, ly + fs * 2.4, ("−15%" if v < 0 else "normal" if v == 0 else "+15%"), fs * 0.9, DIM, 400, anchor=a)
    T(o, lx + n * bw + fs * 0.8, ly + fs * 0.95, "More births", fs, SOFT, 500)


# ------------------------------------------------------------------ 2. twins by mother's age
def twins_age_spec():
    t = XD["twins_age"]
    yrs = t["years"]
    f45, n45 = t["rate"]["f"], t["births"]["f"]
    ip = int(np.argmax(f45))
    dec = lambda a, b: sum(r * n for y, r, n in zip(yrs, f45, n45) if a <= y <= b) / sum(n for y, n in zip(yrs, n45) if a <= y <= b)
    f = dict(pk=f"{f45[ip]:.0f}", pky=str(yrs[ip]), now=f"{f45[-1]:.0f}", e80=f"{dec(1980, 1989):.0f}", share=f"{f45[ip]/10:.0f}%",
             u25_0=f"{t['rate']['a'][0]:.0f}", u25_1=f"{t['rate']['a'][-1]:.0f}", n45_0=f"{round(n45[yrs.index(1980)], -2):,.0f}", n45_1=f"{round(n45[-1], -2):,.0f}",
             e40=f"{max(t['rate']['e']):.0f}", e40y=str(yrs[int(np.argmax(t['rate']['e']))]))
    names = [("f", "45 and older", COL["B"], 0.26), ("e", "40 to 44", COL["B2"], 0.19), ("d", "35 to 39", "#b58a52", 0.17),
             ("c", "30 to 34", COL["A"], 0.17), ("b", "25 to 29", COL["A2"], 0.17), ("a", "Under 25", COL["G"], 0.17)]
    return dict(
        name="twins_age", facts=f, title="For mothers of 45 and older, one baby in five was a twin",
        sub=(f"Twins per 1,000 births, by the mother's age. For mothers of 45 and older the rate was about {f['e80']} in the 1980s. "
             f"It reached {f['pk']} in {f['pky']} and was {f['now']} in 2024."),
        note=(f"Babies born as twins per 1,000 births to mothers of each age, {yrs[0]} to {yrs[-1]}. Mothers of 45 and older had about {f['n45_0']} babies in 1980 "
              f"and {f['n45_1']} in 2024, so their early years jump around. Before 1985 some states filed a 50% sample of births, and those years are weighted."),
        split=[1.0],
        panels=[dict(title="Twins per 1,000 births, by age of the mother", xmin=yrs[0], xmax=yrs[-1], ymin=0, ymax=265, yticks=[0, 50, 100, 150, 200], yfmt=str,
                     xticks=[1980, 1990, 2000, 2010, 2020], right=10.5,
                     series=[dict(years=yrs, vals=t["rate"][k], color=c, label=f"{nm}  {t['rate'][k][-1]:.0f}", w=w) for k, nm, c, w in names],
                     notes=[dict(yr=yrs[ip], v=f45[ip], lines=[f["pk"], f"peak, {yrs[ip]}"], dy=-2.3, color=COL["B"])])])


# ------------------------------------------------------------------ 3. boys per 100 girls by week
def boys_spec():
    b = XD["boys"]
    wk = list(range(22, 42))
    oe = [b["ratio"][b["weeks"].index(w)] for w in wk]
    lmp = [b["lmp_ratio"][b["lmp_weeks"].index(w)] for w in wk]
    n = {w: b["n"][b["weeks"].index(w)] for w in b["weeks"]}
    r = {w: b["ratio"][b["weeks"].index(w)] for w in b["weeks"]}
    boys = lambda ws: sum(n[w] * r[w] / (100 + r[w]) for w in ws)
    girls = lambda ws: sum(n[w] * 100 / (100 + r[w]) for w in ws)
    pre = 100 * boys(range(22, 37)) / girls(range(22, 37))
    f = dict(pre=f"{pre:.0f}", w40=f"{r[40]:.1f}", w39=f"{r[39]:.0f}", all=f"{b['overall']:.0f}", w32=f"{r[32]:.0f}", lmp41=f"{lmp[wk.index(41)]:.0f}", lmp32=f"{lmp[wk.index(32)]:.0f}")
    return dict(
        name="boys", facts=f, title="Boys come early",
        sub=(f"Boys per 100 girls, by the week of pregnancy when they were born. Among babies born before 37 weeks there are {f['pre']} boys for every 100 girls. "
             f"At 40 weeks there are {f['w40']}."),
        note=(f"Overall, {f['all']} boys are born for every 100 girls. The red line counts weeks by the clinician's estimate (the obstetric estimate). "
              f"The grey line counts weeks from the last menstrual period. The two agree up to week 40. After week 41 they differ, and those weeks are not shown."),
        split=[1.0],
        panels=[dict(title="Boys born per 100 girls", xmin=22, xmax=41, ymin=95, ymax=120, legend=[(COL["B"], "Births 2014–2024, weeks by the clinician's estimate"), (COL["G"], "Births 1989–2013, weeks from the last period")], yticks=[95, 100, 105, 110, 115, 120], yfmt=str,
                     xticks=[22, 24, 26, 28, 30, 32, 34, 36, 38, 40], right=2.0, xlabel="Week of pregnancy when the baby was born",
                     refs=[(100, "equal numbers")],
                     series=[dict(years=wk, vals=lmp, color=COL["G"], w=0.15), dict(years=wk, vals=oe, color=COL["B"], dots=True, w=0.2)],
                     notes=[dict(yr=32, v=r[32], lines=[f"{f['w32']} boys", "per 100 girls"], dy=-2.5, color=COL["B"]),
                            dict(yr=40, v=r[40], lines=[f["w40"]], dx=-0.3, dy=1.9, anchor="end", color=COL["B"])])])


# ------------------------------------------------------------------ 4. parents' ages grid
def parents_spec():
    p = XD["parents"]
    a, b = p["1975"], p["2024"]
    f = dict(top0m=str(a["top"][0]), top0f=str(a["top"][1]), top1m=str(b["top"][0]), top1f=str(b["top"][1]), older0=pc(a["mom_older"]), older1=pc(b["mom_older"]),
             same0=pc(a["same"]), same1=pc(b["same"]), gap0=f"{a['gap']:.1f}", gap1=f"{b['gap']:.1f}", d10_0=pc(a["dad10"]), d10_1=pc(b["dad10"]),
             known0=pc(100 - a["no_father"]), known1=pc(100 - b["no_father"]), mf0=f"{a['mean_f']:.1f}", mf1=f"{b['mean_f']:.1f}")
    S = dict(name="parents", facts=f, title="Parents are older, and closer in age",
             sub=(f"Each square pairs a mother's age with a father's age. Darker squares had more births. In 1975 the most common pair was a mother of {f['top0m']} "
                  f"and a father of {f['top0f']}. In 2024 it was a mother of {f['top1m']} and a father of {f['top1f']}."),
             note=(f"Births with the father's age on the certificate ({f['known0']} of births in 1975 and {f['known1']} in 2024). Fathers were on average {f['gap0']} years older "
                   f"than mothers in 1975 and {f['gap1']} in 2024. The 1975 figures are weighted for states that filed a 50% sample of births."))
    S["draw"] = lambda o, rect, fs: parents_chart(o, rect, S, fs)
    return S


def parents_chart(o, rect, S, fs):
    x0, y0, x1, y1 = rect
    P = XD["parents"]
    mm = [m for m in P["1975"]["m"] if 15 <= m <= 45]
    ff = [x for x in P["1975"]["f"] if 15 <= x <= 55]
    nx, ny = len(mm), len(ff)
    left, gap, top, bot = fs * 3.0, fs * 2.6, fs * 2.2, fs * 9.2
    cs = min(((x1 - x0) - 2 * left - gap) / (2 * nx), ((y1 - y0) - top - bot) / ny)
    pw, ph = cs * nx, cs * ny
    ox = x0 + ((x1 - x0) - (2 * pw + 2 * left + gap)) / 2
    zmax = max(max(max(r) for r in P[y]["z"]) for y in ("1975", "2024"))
    for k, yr in enumerate(("1975", "2024")):
        G = P[yr]
        gx, gy = ox + left + k * (pw + left + gap), y0 + top
        T(o, gx, gy - fs * 0.8, yr, fs * 1.35, INK, 700)
        R(o, gx, gy, pw, ph, NEUTRAL)
        for j, fa in enumerate(ff):
            row = G["z"][G["f"].index(fa)]
            for i, ma in enumerate(mm):
                z = row[G["m"].index(ma)]
                if z > 0.004:
                    R(o, gx + i * cs, gy + (ny - 1 - j) * cs, cs + 0.3, cs + 0.3, mix(NEUTRAL, "#163f5f", (z / zmax) ** 0.55))
        # same-age diagonal
        X = lambda a_: gx + (a_ - mm[0] + 0.5) * cs
        Y = lambda a_: gy + (ny - 1 - (a_ - ff[0]) + 0.5) * cs
        o.append(f'<line x1="{X(15):.1f}" y1="{Y(15):.1f}" x2="{X(45):.1f}" y2="{Y(45):.1f}" stroke="{COL["B"]}" stroke-width="{fs*0.11:.2f}" stroke-dasharray="5 4"/>')
        T(o, X(44.5), Y(47.5), "same age", fs * 0.92, COL["B"], 700, anchor="end")
        tm, tf = G["top"][0], G["top"][1]
        R(o, X(tm) - cs / 2, Y(tf) - cs / 2, cs, cs, "none", f'stroke="{BG}" stroke-width="{fs*0.14:.2f}"')
        for a_ in (20, 30, 40):
            T(o, X(a_), gy + ph + fs * 1.4, a_, fs, DIM, 400, anchor="middle")
        for a_ in (20, 30, 40, 50):
            T(o, gx - fs * 0.55, Y(a_) + fs * 0.34, a_, fs, DIM, 400, anchor="end")
            o.append(f'<line x1="{gx - fs*0.3:.1f}" y1="{Y(a_):.1f}" x2="{gx:.1f}" y2="{Y(a_):.1f}" stroke="{RULE}"/>')
        T(o, gx + pw / 2, gy + ph + fs * 3.0, "Mother's age", fs, DIM, 400, anchor="middle")
        if k == 0:
            o.append(f'<text x="{gx - fs*2.4:.1f}" y="{gy + ph/2:.1f}" font-family="{C.SANS}" font-size="{fs:.2f}" fill="{DIM}" text-anchor="middle" transform="rotate(-90 {gx - fs*2.4:.1f} {gy + ph/2:.1f})">Father\'s age</text>')
        lines = [(f"Most common: mother {tm}, father {tf}", INK, 700), (f"Mother older than father: {G['mom_older']:.0f}%", SOFT, 400),
                 (f"Same age: {G['same']:.0f}%", SOFT, 400)]
        q = 0
        for ln, col, wt in lines:
            for part in wrap(ln, fs * 0.97, pw + left * 0.5, wt=wt):
                T(o, gx, gy + ph + fs * (4.7 + q * 1.32), part, fs * 0.97, col, wt)
                q += 1


# ------------------------------------------------------------------ 5. survival grid
BINS = [(25, "#8f2d14", "under 25%"), (50, "#c14f2c", "25–50%"), (75, "#e39a5b", "50–75%"), (90, "#f0d29b", "75–90%"),
        (97, "#c3d6e0", "90–97%"), (99.5, "#6f9dbd", "97–99.5%"), (101, "#2a6592", "99.5% or more")]


def survgrid_spec():
    g = XD["survgrid"]
    cell = lambda k, w, b: g[k]["surv"][g[k]["bands"].index(b)][g[k]["weeks"].index(w)]
    f = dict(a24=pc(cell("then", 24, 500)), b24=pc(cell("now", 24, 500)), a26=pc(cell("then", 26, 750)), b26=pc(cell("now", 26, 750)),
             a28=pc(cell("then", 28, 1000)), b28=pc(cell("now", 28, 1000)), then=g["then_label"], now=g["now_label"])
    S = dict(name="survgrid", facts=f, title="The edge of survival moved",
             sub=(f"Each square is a week of pregnancy and a weight at birth. Its colour shows how many of those babies were alive on their first birthday. "
                  f"At 24 weeks and 500 to 749 grams, {f['a24']} survived in {f['then']} and {f['b24']} in {f['now']}."),
             note=("Babies born alive to U.S. residents, followed to age one (NCHS linked birth and infant death files). Weeks are counted from the last menstrual "
                   "period in both periods. Only common pairings are shown: a square is left blank if it holds fewer than 3% of the babies of that weight, or fewer than 150 births."))
    S["draw"] = lambda o, rect, fs: survgrid_chart(o, rect, S, fs)
    return S


def survgrid_chart(o, rect, S, fs):
    x0, y0, x1, y1 = rect
    g = XD["survgrid"]
    weeks = [w for w in g["then"]["weeks"] if 22 <= w <= 42]
    bands = [b for b in g["then"]["bands"] if 500 <= b <= 4500]
    nx, ny = len(weeks), len(bands)
    side = (x1 - x0) / (y1 - y0) > 1.6
    left, top, bot, leg, gap = fs * 4.6, fs * 2.0, fs * 3.4, fs * 4.4, fs * 2.2
    if side:
        cw = ((x1 - x0) - 2 * left - gap) / (2 * nx)
        ch = min(((y1 - y0) - top - bot - leg) / ny, cw * 1.05)
    else:
        cw = ((x1 - x0) - left) / nx
        ch = min(((y1 - y0) - 2 * (top + bot) - leg) / (2 * ny), cw * 0.9)
    col = lambda v: next(c for lim, c, _ in BINS if v < lim)
    def shown(G, b, w):          # at least 3% of the babies of that weight were born in that week
        row = G["births"][G["bands"].index(b)]
        return row[G["weeks"].index(w)] >= 0.03 * sum(row)
    for k, key in enumerate(("then", "now")):
        G = g[key]
        gx = x0 + left + (k * (cw * nx + left + gap) if side else 0)
        gy = y0 + top + (0 if side else k * (ch * ny + top + bot))
        T(o, gx, gy - fs * 0.75, g[key + "_label"], fs * 1.3, INK, 700)
        for j, b in enumerate(bands):
            row = G["surv"][G["bands"].index(b)]
            for i, w in enumerate(weeks):
                v = row[G["weeks"].index(w)]
                cx, cy = gx + i * cw, gy + (ny - 1 - j) * ch
                if v is None or not shown(G, b, w):
                    continue
                R(o, cx + 0.6, cy + 0.6, cw - 1.2, ch - 1.2, col(v))
                if v < 97 and cw >= fs * 1.75 and ch >= fs * 1.05:
                    T(o, cx + cw / 2, cy + ch / 2 + fs * 0.3, f"{v:.0f}", fs * 0.8, "#ffffff" if v < 50 else INK, 700, anchor="middle")
        for i, w in enumerate(weeks):
            if w % 2 == 0:
                T(o, gx + (i + 0.5) * cw, gy + ny * ch + fs * 1.35, w, fs, DIM, 400, anchor="middle")
        T(o, gx + nx * cw / 2, gy + ny * ch + fs * 2.9, "Week of pregnancy when the baby was born", fs, DIM, 400, anchor="middle")
        if side and k == 1:
            continue
        for j, b in enumerate(bands):
            if b % 1000 == 500 or b == 500:
                lab = f"{b:,} g" if b < 4500 else "4,500 g+"
                T(o, gx - fs * 0.5, gy + (ny - 1 - j + 0.5) * ch + fs * 0.34, lab, fs, DIM, 400, anchor="end")
    # legend
    ly = y1 - leg + fs * 1.6
    T(o, x0 + left, ly - fs * 0.5, "Alive on the first birthday", fs, SOFT, 700)
    lx = x0 + left
    sw = fs * 1.05
    for lim, c, name in BINS:
        w_ = sw + fs * 0.5 + width(name, fs * 0.95) + fs * 1.3
        if lx + w_ > x1:
            lx, ly = x0 + left, ly + fs * 1.6
        R(o, lx, ly + fs * 0.25, sw, sw, c)
        T(o, lx + sw + fs * 0.45, ly + fs * 1.15, name, fs * 0.95, SOFT, 400)
        lx += w_


SPECS2 = {"calendar": calendar_spec, "twins_age": twins_age_spec, "boys": boys_spec, "parents": parents_spec, "survgrid": survgrid_spec}
FILES2 = {"calendar": "days_babies_are_not_born", "twins_age": "twins_by_mothers_age", "boys": "boys_come_early",
          "parents": "parents_ages", "survgrid": "edge_of_survival"}

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in (sys.argv[2:] or SPECS2):
        S = SPECS2[name]()
        for fmt in C.FORMATS:
            C.render(C.poster(S, fmt), os.path.join(out, f"{FILES2[name]}_{C.NAMES[fmt]}.png"))
        print("wrote", name, {k: v for k, v in S["facts"].items()})
