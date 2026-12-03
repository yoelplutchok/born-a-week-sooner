#!/usr/bin/env python3
"""Rebuild data.json (births by week of pregnancy) from the harmonized natality files.
Weeks are the last-menstrual-period measure in every year: the harmonized column for
1969-2013, and COMBGEST from the yearly files for 2014-2024 (the harmonized column
switches to the obstetric estimate in 2014). 1972-1984: some states filed a 50% sample,
so those years use the yearly files with the NCHS sample weight (SAMPWT). 1969-1971 are
a uniform 50% sample, which leaves the shares unchanged."""
import json, os, duckdb, pandas as pd
ROOT = "/Users/yoelplutchok/Desktop/natality-harmonization/output"
H = f"{ROOT}/harmonized/natality_v2_harmonized_derived.parquet"
con = duckdb.connect()
a = con.sql(f"select data_year y, cast(gestational_age_weeks_clean as int) w, count(*)::double n, count(*)::double rec from '{H}' "
            "where data_year between 1969 and 2013 and data_year not between 1972 and 1984 and gestational_age_weeks_clean is not null group by all").df()
rows, oe = [a], []
for y in range(1972, 1985):
    r = con.sql(f"select {y} y, cast(DGESTAT as int) w, sum(cast(SAMPWT as int))::double n, count(*)::double rec from '{ROOT}/yearly_clean/natality_{y}_raw.parquet' "
                "where cast(DGESTAT as int) between 17 and 47 group by all").df()
    hn = con.sql(f"select count(*) from '{H}' where data_year={y} and gestational_age_weeks_clean is not null").fetchone()[0]
    assert int(r.rec.sum()) == hn, (y, r.rec.sum(), hn)      # same records as the harmonized file
    rows.append(r)
for y in range(2014, 2025):
    f = f"{ROOT}/yearly_clean/natality_{y}_core.parquet"
    rows.append(con.sql(f"select {y} y, cast(COMBGEST as int) w, count(*)::double n, count(*)::double rec from '{f}' where cast(COMBGEST as int) <> 99 group by all").df())
    oe.append(con.sql(f"select {y} y, cast(OEGEST_COMB as int) w, count(*)::double n from '{f}' where cast(OEGEST_COMB as int) <> 99 group by all").df())
d = pd.concat(rows)
t = d.pivot(index="y", columns="w", values="n").fillna(0)
rec = d.groupby("y").rec.sum()
p = t.div(t.sum(1), axis=0) * 100
o = pd.concat(oe).pivot(index="y", columns="w", values="n").fillna(0)
o = o.div(o.sum(1), axis=0) * 100
represented = t.sum(1).copy()
represented.loc[1969:1971] *= 2
mean = (p * p.columns.values).sum(1) / 100
# cesarean: codes 3,4 of 1-4 through 2004, code 2 of 1-2 from 2005; induced: True of True/False
ces = con.sql(f"""select data_year y, 100.0*sum(case when (data_year<2005 and delivery_method_recode in (3,4)) or (data_year>=2005 and delivery_method_recode=2) then 1 else 0 end)
   / sum(case when (data_year<2005 and delivery_method_recode between 1 and 4) or (data_year>=2005 and delivery_method_recode in (1,2)) then 1 else 0 end) v
   from '{H}' where data_year in (1989,1996,2006,2009,2024) group by all""").df()
ind = con.sql(f"select data_year y, 100.0*avg(case when induction_of_labor then 1 else 0 end) v from '{H}' "
              "where data_year in (2014,2024) and induction_of_labor is not null group by all").df()
out = dict(N=int(rec.sum()), N_rep=int(represented.sum()), years=[int(y) for y in p.index], weeks=[int(w) for w in p.columns],
           pct=[[round(float(v), 4) for v in r] for r in p.values], n_year=[int(x) for x in rec],
           mean={str(int(y)): round(float(v), 3) for y, v in mean.items()},
           oe2024_39=round(float(o.loc[2024, 39]), 1), oe2024_late=round(float(o.loc[2024, [c for c in o.columns if c >= 41]].sum()), 1),
           cesarean={str(int(r.y)): float(r.v) for r in ces.itertuples()},
           induced={str(int(r.y)): float(r.v) for r in ind.itertuples()})
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json"), "w"))
print(out["N"], out["N_rep"], out["oe2024_39"], out["oe2024_late"], out["mean"]["1969"], out["mean"]["2024"], out["cesarean"], out["induced"])
