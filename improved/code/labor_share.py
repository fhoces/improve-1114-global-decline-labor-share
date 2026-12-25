"""The data steps behind rows (i) to (iv) of Table I, translated from the authors' Replication.do.

The numbers in the comments are line numbers of that file, section "TABLE 1 ROW (i)" (595 to 691) unless another is named.
Every new variable of the authors' code is double (their line 3), so nothing is rounded to single precision here.
"""
import numpy as np
import pandas as pd

COLUMNS = ("country year country_label sourceid price_investment71 price_consumption71 price_investment71_us price_consumption71_us "
           "CCOMPP clslsfactor cgvagdpfactor TLS GDP subcls CGVA CLS p_i_bea_us p_c_bea_us p_inv_wdi p_con_wdi").split()

FIRST, LAST = 1975, 2012           # 597, 598
MIN_YEARS = 15                     # 600
DISCOUNT, DEPRECIATION = 0.935, 0.10  # 601, 602; a constant factor of the rental rate, drops out of the trends
DROPPED = ["Algeria", "Iraq", "Mozambique"]  # 636


def load(path):
    d = pd.read_stata(path, columns=COLUMNS, convert_categoricals=False)
    num = [c for c in COLUMNS if c not in ("country", "country_label", "sourceid")]
    d[num] = d[num].astype(float)
    return d


def blank(x):
    """Stata: a division by zero gives a missing value."""
    return x.where(np.isfinite(x))


def slope(year, v):
    """10 times the slope of a least squares line on the year (665 to 671); rows with a missing value are left out."""
    ok = v.notna()
    t, z = year[ok] - year[ok].mean(), v[ok]
    if ok.sum() < 2 or (t**2).sum() == 0:
        return np.nan
    return 10 * (t * (z - z.mean())).sum() / (t**2).sum()


def log(x):
    return np.log(x.where(x > 0))


def countries(d, source="KN_mergedI", price="PWT", share="corporate, scaled"):
    """One row per country: mean labor share, trends, and the two sides of equation (19)."""
    d = d[d.sourceid == source].copy()                                                   # 624
    comp, gva = d.CCOMPP.copy(), d.CGVA.copy()                                           # 625, 627
    sub = d.subcls == 1
    comp[sub] = (d.clslsfactor * d.cgvagdpfactor * d.TLS * d.GDP)[sub]                   # 626
    gva[sub] = (d.cgvagdpfactor * d.GDP)[sub]                                            # 628
    if share == "corporate, scaled":
        d["ls"] = d.CLS.where(d.CLS.notna(), blank(comp / gva))                          # 629, 630
    elif share == "corporate only":
        d["ls"] = d.CLS                                                                  # 764
    elif share == "overall":
        d["ls"] = d.TLS                                                                  # 851
    else:
        raise ValueError(share)
    if price == "PWT":                                                                   # 631
        d["xi"] = blank(blank(d.price_investment71 / d.price_consumption71)
                        / blank(d.price_investment71_us / d.price_consumption71_us) * blank(d.p_i_bea_us / d.p_c_bea_us))
    elif price == "WDI":
        d["xi"] = blank(d.p_inv_wdi / d.p_con_wdi)                                       # 943
    else:
        raise ValueError(price)
    d["R"] = d.xi * (1 / DISCOUNT - 1 + DEPRECIATION)                                    # 632
    d = d[(d.year >= FIRST) & (d.year <= LAST) & ~d.country.isin(DROPPED)]               # 633 to 636
    d = d[d.ls.notna()]                                                                  # 637
    g = d.groupby("country").ls
    d = d[~((g.transform("min") < 0.01) | (g.transform("max") > 0.99))]                  # 638 to 640
    if d.duplicated(["country", "year"]).any():
        raise ValueError("a country has two rows for one year")                          # 649, xtset would stop
    both = (d.ls.notna() & d.R.notna()).groupby(d.country).transform("sum")
    d = d[both >= MIN_YEARS]                                                             # 644 to 646
    d = d[d.R.notna()]                                                                   # 658
    if (d.groupby("country").country_label.nunique() != 1).any():
        raise ValueError("a country has two labels")                                     # 674, duplicates drop would keep both
    rows = []
    for name, c in d.sort_values(["country", "year"]).groupby("country"):
        rows.append(dict(country=name, label=c.country_label.iloc[0], years=len(c), s=c.ls.mean(),
                         ls_hat=slope(c.year, log(c.ls)), xi_hat=slope(c.year, log(c.R)), k_hat=slope(c.year, log(1 - c.ls))))
    t = pd.DataFrame(rows).dropna(subset=["ls_hat", "s", "xi_hat"]).reset_index(drop=True)  # 673
    t["share_side"] = t.ls_hat * t.s / (1 - t.s)                                         # 676
    t["lhs"] = t.share_side + t.xi_hat                                                   # 675
    return t
