"""Rebuild rows (i) to (iv) of Table I of Karabarbounis and Neiman (2014) and the last step to "roughly half".

    python3 code/run_all.py <inputs folder>

The folder holds kn1data_replication.dta from the authors' replication material, and optionally examples/ with the files of the public
examples that test the robust regression. Results go to out/. Exit code 0 only if the checks that decide pass.
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "test"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from labor_share import countries, load  # noqa: E402
from robust import ols, rreg  # noqa: E402
import test_robust  # noqa: E402

OUT = os.path.join(ROOT, "out")
SPECS = [("(i)", "KN_mergedI", "PWT"), ("(ii)", "KN_mergedI", "WDI"), ("(iii)", "KN_oecdunL", "PWT"), ("(iv)", "KN_oecdunL", "WDI")]


def with_constant(x):
    return np.column_stack([x, np.ones(len(x))])


def usual_robust(y, X, kind, c, steps=500):
    """The usual robust regression: start at least squares, scale = median |e| / 0.6745 in each step, no check for far points."""
    b = ols(y, X)["b"]
    for _ in range(steps):
        e = y - X @ b
        u = np.abs(e) / (np.median(np.abs(e)) / 0.6745)
        w = np.minimum(1, c / np.maximum(u, 1e-300)) if kind == "Huber" else np.where(u < c, (1 - (u / c) ** 2) ** 2, 0)
        new = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
        if np.abs(new - b).max() < 1e-10:
            return new
        b = new
    return b


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = os.path.join(sys.argv[1], "kn1data_replication.dta")
    if not os.path.exists(path):
        sys.exit("missing input: kn1data_replication.dta (in the authors' replication material, folder inputs)")
    os.makedirs(OUT, exist_ok=True)
    printed = pd.read_csv(os.path.join(ROOT, "test", "printed_values.tsv"), sep="\t", dtype=str).set_index("row")
    checks, decide = [], []

    def check(name, ours, target, ok, decides=False):
        checks.append((f"{'PASS' if ok else 'FAIL'}{'  [decides]' if decides else ''}  {name}: ours {ours} | authors {target}"))
        if decides:
            decide.append(ok)

    folder = os.path.join(sys.argv[1], "examples")
    if os.path.isdir(folder):
        lines, good = test_robust.run(folder)
        open(os.path.join(OUT, "robust_tests.txt"), "w").write("\n".join(lines) + "\n")
        n = sum(x.startswith("PASS") for x in lines)
        check("tests of the robust regression on public Stata outputs and made-up cases", f"{n} passed", f"{len(lines)} tests", good, True)
    else:
        checks.append("NOT RUN  tests of the robust regression: no folder examples/")

    d = load(path)
    table, exact, first, usual = [], [], None, []
    for row, source, price in SPECS:
        t = countries(d, source, price)
        r = rreg(t.lhs, with_constant(t.xi_hat), tune=7, level=90)
        p = printed.loc[row]
        main_row = row == "(i)"
        check(f"Table I row {row}, countries", len(t), p.n, len(t) == int(p.n), main_row)
        check(f"Table I row {row}, elasticity", f"{r['b'][0]:.7f}", p.sigma, f"{r['b'][0]:.2f}" == p.sigma, main_row)
        check(f"Table I row {row}, standard error", f"{r['se'][0]:.7f}", p.se, f"{r['se'][0]:.2f}" == p.se, main_row)
        check(f"Table I row {row}, 90% interval, low", f"{r['low'][0]:.7f}", p.low, f"{r['low'][0]:.2f}" == p.low, main_row)
        check(f"Table I row {row}, 90% interval, high", f"{r['high'][0]:.7f}", p.high, f"{r['high'][0]:.2f}" == p.high, main_row)
        table.append(dict(row=row, labor_share=source, price=price, sigma=r["b"][0], se=r["se"][0], low=r["low"][0], high=r["high"][0],
                          countries=len(t), dropped_by_cook=int(np.isnan(r["weights"]).sum()), weight_zero=int((r["weights"] == 0).sum())))
        u = usual_robust(t.lhs.to_numpy(), with_constant(t.xi_hat), "biweight", 4.685)[0]
        usual.append(f"row {row} {u:.4f} against {r['b'][0]:.4f}")
        q = rreg(t.k_hat - t.xi_hat, with_constant(-t.xi_hat), tune=7, level=90)          # 1144 to 1501
        exact.append(q["b"][0] - r["b"][0])
        table.append(dict(row=row + " exact form", labor_share=source, price=price, sigma=q["b"][0], se=q["se"][0], low=q["low"][0],
                          high=q["high"][0], countries=len(t), dropped_by_cook=int(np.isnan(q["weights"]).sum()),
                          weight_zero=int((q["weights"] == 0).sum())))
        if main_row:
            first, fit = t, r
    x = printed.loc["text"]
    check("exact form minus rows (i) to (iv), lowest", f"{min(exact):.5f}", x.exact_low, f"{min(exact):.3f}" == x.exact_low)
    check("exact form minus rows (i) to (iv), highest", f"{max(exact):.5f}", x.exact_high, f"{max(exact):.3f}" == x.exact_high)

    for row, share in (("corporate only", "corporate only"), ("overall labor share", "overall")):
        t = countries(d, "KN_mergedI", "PWT", share)
        r = rreg(t.lhs, with_constant(t.xi_hat), tune=7, level=90)
        table.append(dict(row=row, labor_share="KN_mergedI", price="PWT", sigma=r["b"][0], se=r["se"][0], low=r["low"][0], high=r["high"][0],
                          countries=len(t), dropped_by_cook=int(np.isnan(r["weights"]).sum()), weight_zero=int((r["weights"] == 0).sum())))
        if share == "corporate only":
            check("text, corporate labor share only", f"{r['b'][0]:.7f}", x.corporate_only, f"{r['b'][0]:.2f}" == x.corporate_only)
        else:
            check("text, overall labor share: the interval holds 1", f"{r['b'][0]:.4f}, {r['low'][0]:.4f} to {r['high'][0]:.4f}",
                  "not significant", r["low"][0] < 1 < r["high"][0])

    t, w = first, np.nan_to_num(fit["weights"])
    kept = w > 0.25                                                                       # 607, 683 to 686
    b = ols(t.share_side[kept].to_numpy(), with_constant(t.xi_hat[kept]))["b"][0]
    check("text and Figure VIII, least squares without the outliers", f"{b:.7f}", x.figure8, f"{b:.2f}" == x.figure8)
    check("countries with a weight of 0.25 or less", ", ".join(sorted(t.country[~kept])), x.outliers,
          sorted(t.country[~kept]) == sorted(x.outliers.split(", ")))
    med = np.median(t.lhs / t.xi_hat)                                                     # 695
    check("footnote 20, median of the elasticities by country", f"{med:.7f}", x["median"], f"{med:.2f}" == x["median"])

    # Tests that must fail: other regressions on the same 58 countries.
    y, X, others = t.lhs.to_numpy(), with_constant(t.xi_hat), []
    o = ols(y, X, 90)
    others.append(("least squares", o["b"][0], o["se"][0], o["low"][0], o["high"][0]))
    others.append(("usual robust regression, Huber 1.345", usual_robust(y, X, "Huber", 1.345)[0], *[np.nan] * 3))
    others.append(("usual robust regression, biweight 4.685", usual_robust(y, X, "biweight", 4.685)[0], *[np.nan] * 3))
    p = printed.loc["(i)"]
    must = ["", "Tests that must fail (rounds to 1.25?). If one gives 1.25, the error and the interval of row (i) must agree too: they decide above."]
    for name, v, se, lo, hi in others:
        same = f"{v:.2f}" == p.sigma
        extra = "" if np.isnan(se) else f", error {se:.4f}, interval {lo:.4f} to {hi:.4f}"
        must.append(f"{'SAME' if same else 'DIFFERENT, as wanted'}  {name}: {v:.5f}{extra} | robust regression of the authors {p.sigma}")

    must.append("NOTE  usual biweight against the authors' command, elasticity: " + "; ".join(usual))

    # Last step, equation (19) without the constant: change of the labor share = (1 - sL)(sigma - 1) xi. The authors publish no code for it.
    c = printed.loc["last step"]
    fall, price = float(c.points), float(c.price)
    levels = [("0.60, target of the model (footnote 26)", float(c.level)), ("middle of the printed 64% and 59%", float(c.middle)),
              ("mean of the 58 country means (ours)", t.s.mean())]
    steps = []
    for name, s in levels:
        for how, xi in (("-0.25 as printed", price), ("log(1 - 0.25)", np.log(1 + price))):
            for which, sig in (("printed 1.25", float(p.sigma)), ("ours", fit["b"][0]), ("ours, low end", fit["low"][0]), ("ours, high end", fit["high"][0])):
                pts = 100 * (1 - s) * (sig - 1) * xi
                steps.append(dict(labor_share=name, level=s, price_change=how, sigma_from=which, sigma=sig, points=pts, share_of_5_points=-pts / fall))
    steps = pd.DataFrame(steps)

    pd.DataFrame(table).to_csv(os.path.join(OUT, "table1.tsv"), sep="\t", index=False, float_format="%.7f")
    steps.to_csv(os.path.join(OUT, "last_step.tsv"), sep="\t", index=False, float_format="%.5f")
    t.assign(weight=fit["weights"]).to_csv(os.path.join(OUT, "countries_row_i.tsv"), sep="\t", index=False, float_format="%.7f")
    open(os.path.join(OUT, "steps_row_i.txt"), "w").write("".join(f"{n} {g:.8f}\n" for n, g in fit["steps"]))
    s0 = steps[(steps.level == float(c.level)) & (steps.price_change == "-0.25 as printed") & (steps.sigma_from != "printed 1.25")]
    last = ["", "Last step, no match rule (\"roughly half\" is a phrase)"] + [
        f"SHOWN  sigma {r.sigma:.3f} ({r.sigma_from}): {r.points:.2f} points, {r.share_of_5_points:.2f} of 5 points" for r in s0.itertuples()]
    text = "\n".join(checks + must + last) + "\n"
    open(os.path.join(OUT, "checks.txt"), "w").write(text)
    print(text)
    sys.exit(0 if all(decide) else 1)


if __name__ == "__main__":
    main()
