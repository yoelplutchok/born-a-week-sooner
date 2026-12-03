#!/usr/bin/env python3
"""Rebuild data.json from the harmonized natality files (needs duckdb, pandas).
Weeks are the last-menstrual-period measure in every year: the harmonized column for
1969-2013, and COMBGEST from the yearly files for 2014-2024 (the harmonized column
switches to the obstetric estimate in 2014)."""
import json, duckdb, pandas as pd
ROOT = "/Users/yoelplutchok/Desktop/natality-harmonization/output"
H = f"{ROOT}/harmonized/natality_v2_harmonized_derived.parquet"
con = duckdb.connect()
a = con.sql(f"select data_year y, cast(gestational_age_weeks_clean as int) w, count(*) n from '{H}' "
            "where data_year between 1969 and 2013 and gestational_age_weeks_clean is not null group by all").df()
rows, oe = [a], []
for y in range(2014, 2025):
    f = f"{ROOT}/yearly_clean/natality_{y}_core.parquet"
    rows.append(con.sql(f"select {y} y, cast(COMBGEST as int) w, count(*) n from '{f}' where cast(COMBGEST as int) <> 99 group by all").df())
    oe.append(con.sql(f"select {y} y, cast(OEGEST_COMB as int) w, count(*) n from '{f}' where cast(OEGEST_COMB as int) <> 99 group by all").df())
t = pd.concat(rows).pivot(index="y", columns="w", values="n").fillna(0)
p = t.div(t.sum(1), axis=0) * 100
o = pd.concat(oe).pivot(index="y", columns="w", values="n").fillna(0)
o = o.div(o.sum(1), axis=0) * 100
# cesarean: codes 3,4 of 1-4 through 2004, code 2 of 1-2 from 2005; induced: True of True/False
ces = con.sql(f"""select data_year y, 100.0*sum(case when (data_year<2005 and delivery_method_recode in (3,4)) or (data_year>=2005 and delivery_method_recode=2) then 1 else 0 end)
   / sum(case when (data_year<2005 and delivery_method_recode between 1 and 4) or (data_year>=2005 and delivery_method_recode in (1,2)) then 1 else 0 end) v
   from '{H}' where data_year in (1996,2006,2009,2024) group by all""").df()
ind = con.sql(f"select data_year y, 100.0*avg(case when induction_of_labor then 1 else 0 end) v from '{H}' "
              "where data_year in (2014,2024) and induction_of_labor is not null group by all").df()
out = dict(N=int(t.values.sum()), years=[int(y) for y in p.index], weeks=[int(w) for w in p.columns],
           pct=[[round(float(v), 4) for v in r] for r in p.values], n_year=[int(x) for x in t.sum(1)],
           oe2024_39=round(float(o.loc[2024, 39]), 1),
           cesarean={str(int(r.y)): float(r.v) for r in ces.itertuples()},
           induced={str(int(r.y)): float(r.v) for r in ind.itertuples()})
json.dump(out, open(__file__.rsplit("/", 1)[0] + "/data.json", "w"))
print(out["N"], out["oe2024_39"], out["cesarean"], out["induced"])
