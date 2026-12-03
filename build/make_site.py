#!/usr/bin/env python3
"""Write ../site/index.html (the live page) from data.json and page_template.html."""
import json, os
import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json")))
W0, W1, STEP = 29.6, 45.6, 0.2
xs = np.arange(W0, W1 + 1e-9, STEP)
curves = []
for r in D["pct"]:
    f = PchipInterpolator(D["weeks"], r)
    curves.append([round(float(v), 2) for v in np.clip(f(xs), 0, None)])
pct = np.array(D["pct"])
wk = D["weeks"]


def col(lo, hi=99):
    idx = [i for i, w in enumerate(wk) if lo <= w <= hi]
    return [round(float(v), 2) for v in pct[:, idx].sum(1)]


payload = dict(
    years=D["years"], w0=W0, w1=W1, step=STEP, curves=curves,
    bars={str(w): col(w, w) for w in range(34, 45)},
    late=col(41), mode=[wk[int(np.argmax(r))] for r in pct],
    N=D["N"], oe2024_39=D["oe2024_39"],
    cesarean=D["cesarean"], induced=D["induced"],
)
tpl = open(os.path.join(HERE, "page_template.html")).read()
assert tpl.count("/*DATA*/") == 1
out = tpl.replace("/*DATA*/", json.dumps(payload, separators=(",", ":")))
os.makedirs(os.path.join(HERE, "..", "site"), exist_ok=True)
open(os.path.join(HERE, "..", "site", "index.html"), "w").write(out)
print("index.html", len(out) // 1024, "KB")
