#!/usr/bin/env python3
"""Write ../site/index.html from page_template.html, the data files and charts.py."""
import json, os
import numpy as np
import charts as C

HERE = os.path.dirname(os.path.abspath(__file__))
Wk, Ag, Tw, Wt = C.weeks_spec(), C.age_spec(), C.twins_spec(), C.weight_spec()
Sv, SvM, Br = C.survival_spec(), C.survival_spec(short=True), C.bars_spec()

# the lead chart is drawn in the browser (play button and slider); give it the same numbers
xs, curves = C.curves_of(Wk)
DW, DH, DFS = 940, 800, 15
tmp = []
C.ridge_chart(tmp, (2, 2, DW - 2, DH - 2), Wk, DFS, callouts=True, legend=False)
payload = dict(
    years=Wk["years"], x0=Wk["x0"], x1=Wk["x1"], step=0.2,
    curves=[[round(float(v), 2) for v in c[::2]] for c in curves],
    colors=Wk["colors"], dotx=Wk["dotx"], dotv=[round(v, 3) for v in Wk["_dot"]],
    hi=[[k, v] for k, v in Wk["hi"].items()], ticks=Wk["ticks"], xlabel=Wk["xlabel"], rows=Wk.get("rows", 9.5),
    callouts=[dict(i=i, head=h, col=col, lines=lines, yt=round(yt, 1)) for (i, h, col, lines, yt, by) in Wk["_callout_layout"]],
    col=C.COL, W=DW, H=DH, fs=DFS)

figs = dict(
    FIG_AGE=C.figure(Ag, 940, 800, 15, "fig-d") + C.figure(Ag, 440, 620, 13.5, "fig-m", callouts=False),
    FIG_BARS=C.figure(Br, 940, 380, 15, "fig-d") + C.figure(Br, 440, 330, 13.5, "fig-m"),
    FIG_TWINS=C.figure(Tw, 940, 640, 15, "fig-d") + C.figure(Tw, 440, 600, 13.5, "fig-m"),
    FIG_WEIGHT=C.figure(Wt, 940, 440, 15, "fig-d") + C.figure(Wt, 440, 380, 13.5, "fig-m"),
    FIG_SURV=C.figure(Sv, 940, 520, 15, "fig-d") + C.figure(SvM, 440, 460, 13.5, "fig-m"))

facts = {}
for pre, S in (("w", Wk), ("a", Ag), ("t", Tw), ("b", Wt), ("s", Sv)):
    for k, v in S["facts"].items():
        facts[f"{pre}.{k}"] = v if isinstance(v, str) else (f"{v:.1f}" if isinstance(v, float) else str(v))
facts.update({"w.n": str(round(C.WD["N"] / 1e6)), "w.oe": f"{C.WD['oe2024_39']:.0f}%", "a.cross": str(Ag["cross"]), "a.teen_pky": str(Ag["teen_pk"]),
              "s.y0": str(C.MD["surv"]["years"][0]), "s.y1": str(C.MD["surv"]["years"][-1])})

html = open(os.path.join(HERE, "page_template.html")).read()
for k, v in figs.items():
    assert html.count("<!--" + k + "-->") == 1, k
    html = html.replace("<!--" + k + "-->", v)
import re
missing = [m for m in re.findall(r"\{\{([a-z0-9_.]+)\}\}", html) if m not in facts]
assert not missing, missing
html = re.sub(r"\{\{([a-z0-9_.]+)\}\}", lambda m: facts[m.group(1)], html)
assert html.count("/*DATA*/") == 1
html = html.replace("/*DATA*/", json.dumps(payload, separators=(",", ":")))
os.makedirs(os.path.join(HERE, "..", "site"), exist_ok=True)
open(os.path.join(HERE, "..", "site", "index.html"), "w").write(html)
print("index.html", len(html) // 1024, "KB;", html.count("<a "), "links")
