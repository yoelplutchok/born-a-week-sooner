#!/usr/bin/env python3
"""Build extra.json: the calendar of birth, twins by mother's age, boys per girls by week,
the mother's-age by father's-age grid, and the survival grid."""
import json, os, datetime as dt, duckdb, pandas as pd, numpy as np
ROOT = "/Users/yoelplutchok/Desktop/natality-harmonization/output"
H = f"{ROOT}/harmonized/natality_v2_harmonized_derived.parquet"
L = f"{ROOT}/harmonized/natality_v3_linked_harmonized_derived.parquet"
con = duckdb.connect()
raw = lambda y: f"{ROOT}/yearly_clean/natality_{y}_raw.parquet"
core = lambda y: f"{ROOT}/yearly_clean/natality_{y}_core.parquet"
out = {}

# ---------- 1. calendar: births on each date, 1969-1988 (the years with an exact day), weighted
rows = []
for y in range(1969, 1989):
    w = "cast(SAMPWT as int)" if y >= 1972 else "2"
    rows.append(con.sql(f"select {y} y, cast(DOB_MONTH as int) m, cast(DOB_DAY as int) d, sum({w})::double n from '{raw(y)}' group by all").df())
d = pd.concat(rows)
bad = d[(d.d < 1) | (d.d > 31)].n.sum() / d.n.sum()
def mk(r):
    try:
        return dt.date(int(r.y), int(r.m), int(r.d))
    except Exception:
        return None
d["date"] = d.apply(mk, axis=1)
d = d.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
full = pd.date_range("1969-01-01", "1988-12-31").date
assert len(d) == len(full) and list(d.date) == list(full), "a date is missing"
n = d.n.values
base = np.full(len(n), np.nan)
for i in range(len(n)):                     # same weekday, 1 to 4 weeks before and after; the middle value
    v = [n[j] for j in (i - 28, i - 21, i - 14, i - 7, i + 7, i + 14, i + 21, i + 28) if 0 <= j < len(n)]
    base[i] = np.median(v)
d["r"] = n / base
d["dow"] = [x.weekday() for x in d.date]
cal = d.groupby(["m", "d"]).r.agg(["mean", "count", "std"]).reset_index()
ordinary = d[~(((d.m == 12) & (d.d >= 17)) | ((d.m == 1) & (d.d <= 3)) | ((d.m == 7) & (d.d.between(2, 6))) | ((d.m == 11) & (d.d >= 20)) | ((d.m == 9) & (d.d <= 8)) | ((d.m == 5) & (d.d >= 24)))]
sd = float(ordinary.r.std())
def nth(y, m, dow, k):      # k-th weekday of a month (k=-1: last)
    days = [dt.date(y, m, x) for x in range(1, 32) if x <= 31 and (lambda: True)() and _ok(y, m, x) and dt.date(y, m, x).weekday() == dow]
    return days[k if k < 0 else k - 1]
def _ok(y, m, x):
    try:
        dt.date(y, m, x); return True
    except ValueError:
        return False
rr = d.set_index("date").r
hol = dict(
    thanksgiving=float(np.mean([rr[nth(y, 11, 3, 4)] for y in range(1969, 1989)])),
    labor_day=float(np.mean([rr[nth(y, 9, 0, 1)] for y in range(1969, 1989)])),
    memorial_day=float(np.mean([rr[nth(y, 5, 0, -1)] for y in range(1971, 1989)])),
    friday13=float(d[(d.d == 13) & (d.dow == 4)].r.mean()), friday13_n=int(((d.d == 13) & (d.dow == 4)).sum()),
    other_fridays=float(d[(d.d != 13) & (d.dow == 4) & d.index.isin(ordinary.index)].r.mean()))
wk = d.groupby(["y", "dow"]).n.mean().unstack()
wk = wk.div(d.groupby("y").n.mean(), axis=0) * 100
out["calendar"] = dict(days=[[int(r.m), int(r.d), round(float(r["mean"]), 4), int(r["count"])] for _, r in cal.iterrows()],
                       sd=round(sd, 4), holidays={k: (round(v, 4) if isinstance(v, float) else v) for k, v in hol.items()},
                       weekday={str(int(y)): [round(float(v), 2) for v in wk.loc[y]] for y in (1969, 1988)},
                       extremes=[[str(r.date), round(float(r.r), 3)] for _, r in pd.concat([d.nsmallest(6, "r"), d.nlargest(4, "r")]).iterrows()],
                       births=float(d.n.sum()), bad_dates=float(bad))
print("calendar: sd of an ordinary day", round(sd, 4), "holidays", out["calendar"]["holidays"])
print(cal.sort_values("mean").head(10).round(3).to_string()); print(cal.sort_values("mean").tail(8).round(3).to_string())
for md in ((2, 14), (10, 31), (2, 29), (4, 1), (12, 31), (7, 4), (3, 17)):
    print(md, cal[(cal.m == md[0]) & (cal.d == md[1])][["mean", "count"]].round(3).values.tolist())
print("weekday", out["calendar"]["weekday"])

# ---------- 2. twins per 1,000 births by mother's age band, 1971-2024 (1972-84 weighted)
band = lambda a: f"case when {a}<25 then 'a' when {a}<30 then 'b' when {a}<35 then 'c' when {a}<40 then 'd' when {a}<45 then 'e' else 'f' end"
t = con.sql(f"""select data_year y, {band('maternal_age')} b, count(*)::double n, sum(case when plurality_recode=2 then 1 else 0 end)::double tw
   from '{H}' where data_year>=1971 and data_year not between 1972 and 1984 and plurality_recode is not null group by all""").df()
for y in range(1972, 1985):
    t = pd.concat([t, con.sql(f"""select {y} y, {band('cast(DMAGE as int)')} b, sum(cast(SAMPWT as int))::double n,
       sum(case when cast(DPLURAL as int)=2 then cast(SAMPWT as int) else 0 end)::double tw from '{raw(y)}' group by all""").df()])
t["rate"] = 1000 * t.tw / t.n
T = t.pivot(index="y", columns="b", values="rate").sort_index()
TN = t.pivot(index="y", columns="b", values="n").sort_index()
out["twins_age"] = dict(years=[int(y) for y in T.index], rate={b: [round(float(v), 2) for v in T[b]] for b in T.columns},
                        births={b: [round(float(v)) for v in TN[b]] for b in TN.columns})
print(T.round(1).iloc[::4].to_string()); print("45+ births", TN["f"].iloc[::6].round(0).to_dict())

# ---------- 3. boys per 100 girls by week of pregnancy
s = pd.concat([con.sql(f"select cast(OEGEST_COMB as int) w, SEX s, count(*)::double n from '{core(y)}' where cast(OEGEST_COMB as int)<>99 group by all").df() for y in range(2014, 2025)])
S = s.groupby(["w", "s"]).n.sum().unstack()
S["ratio"] = 100 * S["M"] / S["F"]
S["n"] = S["M"] + S["F"]
s2 = con.sql(f"select gestational_age_weeks_clean w, infant_sex s, count(*)::double n from '{H}' where data_year between 1989 and 2013 and gestational_age_weeks_clean is not null group by all").df()
S2 = s2.groupby(["w", "s"]).n.sum().unstack()
S2["ratio"] = 100 * S2["M"] / S2["F"]
out["boys"] = dict(weeks=[int(w) for w in S.index], ratio=[round(float(v), 2) for v in S.ratio], n=[int(v) for v in S.n],
                   overall=round(float(100 * S["M"].sum() / S["F"].sum()), 2),
                   lmp_weeks=[int(w) for w in S2.index], lmp_ratio=[round(float(v), 2) for v in S2.ratio])
print(S[["ratio", "n"]].round(1).T.to_string()); print("overall", out["boys"]["overall"]); print(S2.ratio.round(1).to_dict())

# ---------- 4. mother's age by father's age, 1975 (weighted) and 2024
g75 = con.sql(f"select cast(DMAGE as int) m, cast(DFAGE as int) f, sum(cast(SAMPWT as int))::double n from '{raw(1975)}' group by all").df()
g24 = con.sql(f"select maternal_age m, coalesce(father_age, 99) f, count(*)::double n from '{H}' where data_year=2024 group by all").df()
def grid(g):
    tot = g.n.sum()
    k = g[g.f != 99].copy()
    known = k.n.sum()
    M = k.pivot_table(index="f", columns="m", values="n", aggfunc="sum").fillna(0)
    mm, ff = list(range(14, 47)), list(range(15, 61))
    Z = [[round(float(100 * M.loc[f, m] / known), 5) if (f in M.index and m in M.columns) else 0.0 for m in mm] for f in ff]
    top = k.sort_values("n").iloc[-1]
    gap = k.f - k.m
    return dict(m=mm, f=ff, z=Z, known=float(known), no_father=round(float(100 * (1 - known / tot)), 2), top=[int(top.m), int(top.f), round(float(100 * top.n / known), 2)],
                mom_older=round(float(100 * k.n[gap < 0].sum() / known), 2), same=round(float(100 * k.n[gap == 0].sum() / known), 2),
                dad10=round(float(100 * k.n[gap >= 10].sum() / known), 2), gap=round(float((gap * k.n).sum() / known), 2),
                mean_m=round(float((k.m * k.n).sum() / known), 2), mean_f=round(float((k.f * k.n).sum() / known), 2),
                shown=round(float(100 * k.n[k.m.between(14, 46) & k.f.between(15, 60)].sum() / known), 2))
out["parents"] = {"1975": grid(g75), "2024": grid(g24)}
print({y: {k: v for k, v in out["parents"][y].items() if k not in ("m", "f", "z")} for y in ("1975", "2024")})

# ---------- 5. survival to the first birthday by birth weight and week (last-menstrual-period weeks in both eras)
wb = lambda c: f"cast(floor(least(greatest({c}, 250), 4999) / 250) * 250 as int)"
a = con.sql(f"""select gestational_age_weeks_clean w, {wb('birthweight_grams_clean')} b,
     sum(case when link_segment='den' then coalesce(record_weight,1) else 0 end)::double births,
     sum(case when link_segment='num' then coalesce(record_weight,1) else 0 end)::double deaths
   from '{L}' where data_year between 1983 and 1985 and not is_foreign_resident and birthweight_grams_clean is not null and gestational_age_weeks_clean is not null group by all""").df()
chk = []
rows = []
for y in (2021, 2022, 2023):
    f = f"{ROOT}/linked/linked_{y}_denomplus.parquet"
    cols = [c[0] for c in con.sql(f"describe select * from '{f}'").fetchall()]
    res = "RESTATUS" if "RESTATUS" in cols else None
    assert res, cols
    chk.append(con.sql(f"select {y} y, count(*) births, sum(case when cast(FLGND as varchar)='1' then 1 else 0 end) deaths from '{f}' where cast(RESTATUS as int)<>4").df())
    rows.append(con.sql(f"""select cast(COMBGEST as int) w, {wb('cast(DBWT as int)')} b, count(*)::double births,
        sum(case when cast(FLGND as varchar)='1' then 1 else 0 end)::double deaths from '{f}'
        where cast(RESTATUS as int)<>4 and cast(DBWT as int) between 1 and 9998 and cast(COMBGEST as int)<>99 group by all""").df())
print("2021-23 residents, must match the harmonized totals (3,664,292 / 19,965; 3,667,758 / 20,268; 3,596,017 / 19,743):\n", pd.concat(chk).to_string())
b = pd.concat(rows).groupby(["w", "b"]).sum().reset_index()
def sg(g):
    weeks, bands = list(range(22, 44)), list(range(500, 5000, 250))
    B = g.pivot_table(index="b", columns="w", values="births", aggfunc="sum").fillna(0)
    D = g.pivot_table(index="b", columns="w", values="deaths", aggfunc="sum").fillna(0)
    get = lambda T_, bb, ww: float(T_.loc[bb, ww]) if (bb in T_.index and ww in T_.columns) else 0.0
    return dict(weeks=weeks, bands=bands, births=[[round(get(B, bb, ww)) for ww in weeks] for bb in bands],
                surv=[[(round(100 * (1 - get(D, bb, ww) / get(B, bb, ww)), 2) if get(B, bb, ww) >= 150 else None) for ww in weeks] for bb in bands])
out["survgrid"] = {"then": sg(a), "now": sg(b), "then_label": "1983–85", "now_label": "2021–23"}
G = out["survgrid"]
for wk_, bd in ((24, 500), (25, 750), (26, 750), (27, 1000), (28, 1000), (30, 1500), (34, 2250), (39, 3250)):
    i, j = G["then"]["bands"].index(bd), G["then"]["weeks"].index(wk_)
    print(wk_, bd, "then", G["then"]["surv"][i][j], G["then"]["births"][i][j], "now", G["now"]["surv"][i][j], G["now"]["births"][i][j])

json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "extra.json"), "w"), allow_nan=False)
print("wrote extra.json")
