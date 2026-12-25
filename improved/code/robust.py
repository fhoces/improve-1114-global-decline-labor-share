"""Robust regression with the steps of Stata's `rreg`.

Written from the public manual entry ([R] rreg, Methods and formulas) and from the outputs printed in public examples.
Points marked (*) are not in the manual, or are only approximate there; they were settled on the examples of test/known_examples.tsv.

1. Least squares. Cook's distance of each observation; those above 1 leave the sample for good.
2. Huber steps. Weights start at 1. Weighted fit, residuals e, M = median(|e - median(e)|).
   Weight 1 if |e| <= 2M (*, the manual says 1.345/0.6745 M, "about 2M"), else 2M / |e|.
   Repeat until the largest change of a weight is not above 0.05, five times the tolerance (*).
3. Biweight steps, from the last Huber weights. s = M / 0.6745, u = e / s, c = 4.685 * tune / 7,
   weight (1 - (u/c)^2)^2 if |u| <= c, else 0. Repeat until the largest change is not above the tolerance, 0.01.
4. Coefficients: one more weighted fit, with the last weights.
5. Errors: least squares of the pseudovalues of Street, Carroll and Ruppert (1988) on the regressors, n - k degrees of freedom.
   With e the residuals of step 4, w and s the weights and the scale of the last step of 3 (*), u = e / s:
   m = mean of the derivative (1 - (u/c)^2)(1 - 5(u/c)^2), 0 outside c, over all n;
   lambda = 1 + (k / number of weights above 0) (1 - m) / m (*);  pseudovalue = fit + lambda s w u / m.
"""
import numpy as np
from scipy import stats

HUBER, BIWEIGHT, MAD = 2.0, 4.685, 0.6745


def wls(y, X, w=None):
    """Least squares with weights w; returns the coefficients."""
    r = np.ones(len(y)) if w is None else np.sqrt(w)
    b, _, rank, _ = np.linalg.lstsq(X * r[:, None], y * r, rcond=None)
    if rank < X.shape[1]:
        raise ValueError("the regressors are collinear")
    return b


def ols(y, X, level=95):
    n, k = X.shape
    b = wls(y, X)
    e = y - X @ b
    V = np.linalg.inv(X.T @ X) * (e @ e) / (n - k)
    return table(b, np.sqrt(np.diag(V)), n, k, level)


def table(b, se, n, k, level):
    t = stats.t.ppf(0.5 + level / 200, n - k)
    return dict(b=b, se=se, low=b - t * se, high=b + t * se, n=n, df=n - k)


def cooks_distance(y, X):
    n, k = X.shape
    e = y - X @ wls(y, X)
    h = np.einsum("ij,jk,ik->i", X, np.linalg.inv(X.T @ X), X)
    return e**2 * h / (k * (e @ e / (n - k)) * (1 - h) ** 2)


def scale(e):
    return np.median(np.abs(e - np.median(e)))


def rreg(y, X, tune=7, level=95, tolerance=0.01, iterate=1000):
    """X holds the constant as a column. Returns coefficients, errors, interval, weights (nan if dropped) and the log."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    keep = ~(cooks_distance(y, X) > 1)
    yy, XX = y[keep], X[keep]
    n, k = XX.shape
    c = BIWEIGHT * tune / 7
    steps, w = [], np.ones(n)
    for name in ("Huber", "Biweight"):
        for _ in range(iterate):
            b = wls(yy, XX, w)
            e = yy - XX @ b
            s = scale(e)
            if s == 0:
                raise ValueError("the scale of the residuals is 0")
            u = np.abs(e) / (s if name == "Huber" else s / MAD)
            if name == "Huber":
                new = np.where(u <= HUBER, 1.0, HUBER / np.maximum(u, HUBER))
            else:
                new = np.where(u <= c, (1 - (u / c) ** 2) ** 2, 0.0)
            gap = np.max(np.abs(new - w))
            w = new
            steps.append((name, gap))
            if gap <= (5 * tolerance if name == "Huber" else tolerance):
                break
        else:
            raise ValueError("no convergence")
    out = finish(yy, XX, w, s / MAD, c, level)
    weights = np.full(len(y), np.nan)
    weights[keep] = w
    out.update(weights=weights, steps=steps)
    return out


def finish(y, X, w, s, c, level):
    """w and s are the weights and the scale of the last biweight step; the fit is made once more with w."""
    n, k = X.shape
    b = wls(y, X, w)
    e = y - X @ b
    u = e / s
    psi = w * u
    dpsi = np.where(np.abs(u) <= c, (1 - (u / c) ** 2) * (1 - 5 * (u / c) ** 2), 0.0)
    m = dpsi.mean()
    lam = 1 + (k / np.sum(w > 0)) * (1 - m) / m
    fit = ols(X @ b + lam * s * psi / m, X, level)
    return table(b, fit["se"], n, k, level)
