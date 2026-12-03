#!/usr/bin/env python3
"""Build more.json: mother's age, twins and triplets, birth weight, and survival by birth weight.
1972-1984: some states filed a 50% sample, so those years use the yearly files with the NCHS
sample weight (SAMPWT). Linked file: 1983-1988 = numerator rows / denominator rows (weighted
1983-1984), 1989+ = per-birth flag, U.S. residents, as the dataset's documentation says."""
import json, os, duckdb, pandas as pd
ROOT = "/Users/yoelplutchok/Desktop/natality-harmonization/output"
H = f"{ROOT}/harmonized/natality_v2_harmonized_derived.parquet"
L = f"{ROOT}/harmonized/natality_v3_linked_harmonized_derived.parquet"
con = duckdb.connect()
WY = range(1972, 1985)
raw = lambda y: f"{ROOT}/yearly_clean/natality_{y}_raw.parquet"

# ---------- mother's age (single years), all births
age = con.sql(f"select data_year y, maternal_age a, count(*)::double n from '{H}' where data_year not between 1972 and 1984 group by all").df()
first = con.sql(f"select data_year y, avg(maternal_age) v from '{H}' where live_birth_order_recode=1 and data_year not between 1972 and 1984 group by all").df()
chk = []
for y in WY:
    age = pd.concat([age, con.sql(f"select {y} y, cast(DMAGE as int) a, sum(cast(SAMPWT as int))::double n from '{raw(y)}' group by all").df()])
    first = pd.concat([first, con.sql(f"select {y} y, sum(cast(DMAGE as int)*cast(SAMPWT as int))/sum(cast(SAMPWT as int)) v from '{raw(y)}' where cast(DLIVBORD as int)=1").df()])
    chk.append(con.sql(f"select {y} y, avg(cast(DMAGE as int)) raw_u, (select avg(maternal_age) from '{H}' where data_year={y}) harm_u, avg(case when cast(DLIVBORD as int)=1 then cast(DMAGE as int) end) rawf, (select avg(maternal_age) from '{H}' where data_year={y} and live_birth_order_recode=1) harmf from '{raw(y)}'").df())
print("age check, unweighted raw vs harmonized (must match):\n", pd.concat(chk).round(4).to_string())
A = age.pivot(index="y", columns="a", values="n").fillna(0).sort_index()
ages = list(range(12, 51))
A2 = pd.DataFrame({a: (A[a] if a in A.columns else 0) for a in ages}, index=A.index)
A2[12] += A[[c for c in A.columns if c < 12]].sum(1)
A2[50] += A[[c for c in A.columns if c > 50]].sum(1)
P = A2.div(A2.sum(1), axis=0) * 100
cum = P.cumsum(1)
median = [int(next(a for a in ages if cum.loc[y, a] >= 50)) for y in P.index]
sh = lambda lo, hi: [round(float(v), 3) for v in P[[a for a in ages if lo <= a <= hi]].sum(1)]
first = first.set_index("y").sort_index()

# ---------- twins and triplets, 1971+
tw = con.sql(f"""select data_year y, count(*)::double n, sum(case when plurality_recode=2 then 1 else 0 end)::double tw,
   sum(case when plurality_recode>=3 then 1 else 0 end)::double tr from '{H}'
   where data_year>=1971 and data_year not between 1972 and 1984 and plurality_recode is not null group by all""").df()
for y in WY:
    tw = pd.concat([tw, con.sql(f"""select {y} y, sum(cast(SAMPWT as int))::double n, sum(case when cast(DPLURAL as int)=2 then cast(SAMPWT as int) else 0 end)::double tw,
       sum(case when cast(DPLURAL as int)>=3 then cast(SAMPWT as int) else 0 end)::double tr from '{raw(y)}'""").df()])
tw = tw.set_index("y").sort_index()

# ---------- birth weight, mean grams
bw = con.sql(f"""select data_year y, avg(birthweight_grams_clean) all_, avg(case when singleton then birthweight_grams_clean end) single
   from '{H}' where data_year not between 1972 and 1984 group by all""").df()
chk = []
for y in WY:
    bw = pd.concat([bw, con.sql(f"""select {y} y, sum(cast(DBIRWT as int)*cast(SAMPWT as int))/sum(cast(SAMPWT as int)) all_,
       sum(case when cast(DPLURAL as int)=1 then cast(DBIRWT as int)*cast(SAMPWT as int) end)/sum(case when cast(DPLURAL as int)=1 then cast(SAMPWT as int) end) single
       from '{raw(y)}' where cast(DBIRWT as int) between 1 and 9998""").df()])
    chk.append(con.sql(f"select {y} y, (select avg(cast(DBIRWT as int)) from '{raw(y)}' where cast(DBIRWT as int) between 1 and 9998) raw_u, (select avg(birthweight_grams_clean) from '{H}' where data_year={y}) harm_u").df())
print("birth weight check, unweighted raw vs harmonized (must match):\n", pd.concat(chk).round(3).to_string())
bw = bw.set_index("y").sort_index()
# same-week weights, singletons, last-menstrual-period weeks (comparable through 2013)
wk = con.sql(f"""select data_year y, gestational_age_weeks_clean w, avg(birthweight_grams_clean) g from '{H}'
   where singleton and data_year between 1985 and 2013 and gestational_age_weeks_clean in (38,39,40) group by all""").df().pivot(index="y", columns="w", values="g")

# ---------- survival to the first birthday by birth weight (linked file, U.S. residents)
band = """case when birthweight_grams_clean<500 then 'a_u500' when birthweight_grams_clean<750 then 'b_500' when birthweight_grams_clean<1000 then 'c_750'
   when birthweight_grams_clean<1500 then 'd_1000' when birthweight_grams_clean<2500 then 'e_1500' else 'f_2500' end"""
s = con.sql(f"""select data_year y, {band} b,
   sum(case when data_year<=1988 then (case when link_segment='den' then coalesce(record_weight,1) else 0 end) else 1 end)::double births,
   sum(case when data_year<=1988 then (case when link_segment='num' then coalesce(record_weight,1) else 0 end) else (case when infant_death then 1 else 0 end) end)::double deaths
   from '{L}' where not is_foreign_resident and birthweight_grams_clean is not null group by all""").df()
tot = con.sql(f"""select data_year y,
   sum(case when data_year<=1988 then (case when link_segment='den' then coalesce(record_weight,1) else 0 end) else 1 end)::double births,
   sum(case when data_year<=1988 then (case when link_segment='num' then coalesce(record_weight,1) else 0 end) else (case when infant_death then 1 else 0 end) end)::double deaths
   from '{L}' where not is_foreign_resident group by all order by 1""").df()
tot["imr"] = 1000 * tot.deaths / tot.births
print(tot.round(2).to_string())
s["surv"] = 100 * (1 - s.deaths / s.births)
S = s.pivot(index="y", columns="b", values="surv").sort_index()
SB = s.pivot(index="y", columns="b", values="births").sort_index()
pd.set_option("display.width", 250)
print(S.round(1).to_string()); print(SB.loc[[1983, 2023]].round(0).to_string())

# week 39 single babies after 2013: the yearly files keep the last-menstrual-period week (COMBGEST)
wk39 = {int(y): float(wk.loc[y, 39]) for y in (1985, 2013)}
for y in (2014, 2024):
    wk39[y] = float(con.sql(f"""select avg(cast(DBWT as int)) from '{ROOT}/yearly_clean/natality_{y}_core.parquet'
        where cast(DPLURAL as int)=1 and cast(DBWT as int) between 1 and 9998 and cast(COMBGEST as int)=39""").fetchone()[0])
nat_rows = int(con.sql(f"select count(*) from '{H}'").fetchone()[0])
yrs = [int(y) for y in P.index]
out = dict(
    age=dict(years=yrs, ages=ages, pct=[[round(float(v), 4) for v in r] for r in P.values], median=median,
             teen=sh(12, 19), u25=sh(12, 24), a30=sh(30, 50), a35=sh(35, 50), a40=sh(40, 50),
             first=[(None if pd.isna(first.v.get(y, float("nan"))) else round(float(first.v[y]), 3)) for y in yrs], rows=nat_rows),
    twins=dict(years=[int(y) for y in tw.index], twin=[round(float(v), 3) for v in 1000 * tw.tw / tw.n],
               trip=[round(float(v), 2) for v in 100000 * tw.tr / tw.n]),
    bw=dict(years=[int(y) for y in bw.index], all=[round(float(v), 1) for v in bw.all_], single=[(None if pd.isna(v) else round(float(v), 1)) for v in bw.single],
            wk39={str(k): round(v, 1) for k, v in wk39.items()}, wk_years=[int(y) for y in wk.index], wk={str(int(w)): [round(float(v), 1) for v in wk[w]] for w in wk.columns}),
    surv=dict(years=[int(y) for y in S.index], bands={b: [round(float(v), 3) for v in S[b]] for b in S.columns},
              births={b: [round(float(v)) for v in SB[b]] for b in SB.columns}, imr={int(r.y): round(float(r.imr), 3) for r in tot.itertuples()}),
)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "more.json"), "w"), allow_nan=False)
print("median", dict(zip(yrs, median)))
for k in ("teen", "u25", "a30", "a35", "a40", "first"):
    print(k, {y: (None if v is None else round(v, 1)) for y, v in zip(yrs, out["age"][k]) if y in (1968, 1970, 1973, 1975, 1980, 1990, 2000, 2010, 2024)})
print("cross u25 vs a30:", [(y, round(u, 1), round(a, 1)) for y, u, a in zip(yrs, out["age"]["u25"], out["age"]["a30"]) if 1994 <= y <= 2012])
print("twins", {y: (t, r) for y, t, r in zip(out["twins"]["years"], out["twins"]["twin"], out["twins"]["trip"])})
print("bw", {y: (a, s_) for y, a, s_ in zip(out["bw"]["years"], out["bw"]["all"], out["bw"]["single"])})
print("wk", wk.round(0).loc[[1985, 1990, 2000, 2005, 2013]].to_string())
