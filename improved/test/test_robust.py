"""Tests of code/robust.py on cases with a known answer.   python3 test/test_robust.py <folder with the example files>

Published Stata outputs (test/known_examples.tsv). "settled": the example was used to settle a step the manual leaves open.
"held out": opened after the code of the routine was final. A value agrees when it equals the printed one within 1 unit of its last printed
digit.
Then made-up cases.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
from robust import cooks_distance, ols, rreg  # noqa: E402


class OldReader(pd.io.stata.StataReader):
    """airpol.dta has the old format 104, whose header holds no time stamp; pandas stops on it."""

    def _get_time_stamp(self):
        return super()._get_time_stamp() if self._format_version > 104 else ""


def read(path):
    with OldReader(path, convert_categoricals=False) as r:
        return r.read()


def unit(text):
    """One unit of the last printed digit."""
    return 10.0 ** -len(text.split(".")[1]) if "." in text else 1.0


def data(example, file, folder):
    d = read(os.path.join(folder, file))
    if file == "airpol.dta":  # variables made in the page's code; Stata stores them in single precision
        d["lnhc"] = np.log(d.hc.astype(float)).astype("float32")
        d["srnonw"] = np.sqrt(d.nonw.astype(float)).astype("float32")
    if example == "air_hc_cut":  # the page drops the two points with a leverage of .166 or more
        X = np.column_stack([d.hc.astype(float), np.ones(len(d))])
        h = np.einsum("ij,jk,ik->i", X, np.linalg.inv(X.T @ X), X)
        d = d[h < 0.166]
    return d


def known(folder):
    t = pd.read_csv(os.path.join(HERE, "known_examples.tsv"), sep="\t", dtype=str, keep_default_na=False)
    lines, good = [], True
    for (ex, role, file, dep, regs), g in t.groupby(["example", "role", "file", "dep", "regressors"], sort=False):
        d = data(ex, file, folder)
        names = regs.split()
        d = d.dropna(subset=[dep] + names)
        X = np.column_stack([d[v].astype(float) for v in names] + [np.ones(len(d))])
        r = rreg(d[dep].astype(float), X)
        r["n"] = [r["n"]]
        for q, printed in zip(g.quantity, g.printed):
            if q == "steps":
                h, b = [x.split() for x in printed.split("|")]
                ours = r["steps"]
                same = [n for n, _ in ours] == ["Huber"] * len(h) + ["Biweight"] * len(b)
                want, have = h + b, [v for _, v in ours]
            else:
                want = printed.split()
                have = np.sort(r["weights"][~np.isnan(r["weights"])])[: len(want)] if q == "weights" else r[q]
                same = len(have) == len(want)
            ok = same and all(abs(a - float(p)) <= unit(p) for a, p in zip(have, want))
            good &= ok
            lines.append(f"{'PASS' if ok else 'FAIL'}  {ex} ({role}) {q}: ours {' '.join('%.7g' % v for v in have)} | printed {' '.join(want)}")
    return lines, good


def made_up():
    rng = np.random.default_rng(1)
    x = np.arange(40.0)
    X = np.column_stack([x, np.ones(40)])
    y = 2 + 0.5 * x + rng.normal(size=40)
    out = []
    r, o = rreg(y, X, tune=1e7), ols(y, X)
    r0 = rreg(2 + 0.5 * x + np.tile([1.0, -1.0], 20), X, tune=1e7)
    o0 = ols(2 + 0.5 * x + np.tile([1.0, -1.0], 20), X)
    out.append(("no outlier, no biweight down-weighting (huge tune): least squares, coefficients and errors",
                max(np.abs(r0["b"] - o0["b"]).max(), np.abs(r0["se"] - o0["se"]).max()), lambda v: v < 1e-9))
    out.append(("ordinary noise, default tune: distance to least squares, in errors",
                abs(rreg(y, X)["b"][0] - o["b"][0]) / o["se"][0], lambda v: v < 0.5))
    z = y.copy()
    z[20] += 60  # in the middle: large residual, Cook's distance below 1
    r = rreg(z, X)
    out.append(("one wild point in the middle: Cook's distance", cooks_distance(z, X)[20], lambda v: v < 1))
    out.append(("one wild point in the middle: its weight", r["weights"][20], lambda v: v == 0))
    out.append(("one wild point in the middle: slope against the clean slope 0.5", r["b"][0], lambda v: abs(v - 0.5) < 0.05))
    X2 = np.vstack([X, [200.0, 1.0]])
    z2 = np.append(y, 0.0)
    r = rreg(z2, X2)
    out.append(("a far wild point with Cook's distance above 1: observations left of 41", r["n"], lambda v: v == 40))
    out.append(("... and its weight is missing", float(np.isnan(r["weights"][40])), lambda v: v == 1))
    a, b = rreg(z, X), rreg(3 * z + 7, X)
    out.append(("scale and shift of y: largest change of a weight", np.abs(a["weights"] - b["weights"]).max(), lambda v: v < 1e-9))
    return [f"{'PASS' if f(v) else 'FAIL'}  made up: {n}: {v:.6g}" for n, v, f in out], all(f(v) for _, v, f in out)


def run(folder):
    a, ga = known(folder)
    b, gb = made_up()
    return a + b, ga and gb


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 test/test_robust.py <folder with the example files>")
    lines, good = run(sys.argv[1])
    print("\n".join(lines))
    print("ALL PASSED" if good else "SOME FAILED")
    sys.exit(0 if good else 1)
