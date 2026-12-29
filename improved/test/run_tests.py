"""Tests of part B on made-up files (test/make_fake.py), and planted errors that must fail.

python3 test/run_tests.py <made-up folder>
Checks: (1) AIado, AIexp, dLP and weights equal the generator's design in every CZ and decade;
(2) log population and the share aged 65+ of 2000, recomputed here by separate code;
(3) the 2SLS slope, standard error and F equal an independent closed form (partialling out, loop over states);
(4) the slope is within 3 standard errors of the designed slope; OLS is not (the confounder is real);
(5) the state of each CZ equals the design's (the closed form of (3) clusters by the design's state).
Planted errors marked "second check" were added at the second check (28 December 2026).
"""
import copy
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import chain  # noqa: E402

TOL = 1e-10


def closed_form(panel, y, x, z, w, cluster):
    W = chain.design(panel, chain.CONTROLS)
    sw = np.sqrt(w)
    def resid(v):
        b = np.linalg.lstsq(W * sw[:, None], v * sw, rcond=None)[0]
        return v - W @ b
    yt, xt, zt = resid(y), resid(x), resid(z)
    beta = np.sum(w * zt * yt) / np.sum(w * zt * xt)
    e = yt - beta * xt
    N, K = len(y), W.shape[1] + 1
    groups = {}
    for i, g in enumerate(cluster):
        groups.setdefault(g, 0.0)
        groups[g] += w[i] * zt[i] * e[i]
    G = len(groups)
    c = G / (G - 1) * (N - 1) / (N - K)
    se = np.sqrt(c * sum(v * v for v in groups.values()) / np.sum(w * zt * xt) ** 2)
    pi = np.sum(w * zt * xt) / np.sum(w * zt * zt)
    r = xt - pi * zt
    fg = {}
    for i, g in enumerate(cluster):
        fg[g] = fg.get(g, 0.0) + w[i] * zt[i] * r[i]
    vpi = c * sum(v * v for v in fg.values()) / np.sum(w * zt * zt) ** 2
    ols = np.sum(w * xt * yt) / np.sum(w * xt * xt)
    return beta, se, pi * pi / vpi, ols


def checks(madeup, s, codes):
    out = []
    panel, info = chain.build_panel(madeup, s, codes)
    r = chain.tsls(panel, s)
    t = pd.read_csv(os.path.join(madeup, "truth.csv"))
    m = panel.merge(t, on=["czone", "decade"], suffixes=("", "_t"))
    out.append(("rows of the panel = 1444", len(panel), 1444, len(panel) == 1444 and len(m) == 1444))
    for c in ["AIado", "AIexp", "dLP", "weight"]:
        d = float((m[c] - m[c + "_t"]).abs().max())
        out.append((f"{c} equals the design, largest gap", d, 0.0, d < TOL))
    # separate code: log population and share 65+ in 2000
    p = pd.read_csv(os.path.join(madeup, "persons_2000.csv"))
    cw = pd.read_csv(os.path.join(madeup, "cw_puma2000_czone.csv"))
    p = p.merge(cw, left_on=p["STATEFIP"] * 10000 + p["PUMA"], right_on="puma")
    wt = p["PERWT"] * p["afactor"]
    lp = np.log(wt.groupby(p["czone"]).sum())
    old = (wt * (p["AGE"] >= 65)).groupby(p["czone"]).sum() / wt.groupby(p["czone"]).sum()
    d1 = panel[panel["decade"] == 1].set_index("czone")
    out.append(("log population 2000, separate code, largest gap", float((d1["log_pop"] - lp).abs().max()), 0.0, float((d1["log_pop"] - lp).abs().max()) < TOL))
    out.append(("share 65+ 2000, separate code, largest gap", float((d1["sh_old"] - old).abs().max()), 0.0, float((d1["sh_old"] - old).abs().max()) < TOL))
    # independent 2SLS on the design's variables (weights from the design, clusters by state)
    if "state_t" in m:  # second check: the design's state, not the panel's
        out.append(("state of each CZ equals the design, rows that differ", float((m["state"] != m["state_t"]).sum()), 0.0, bool((m["state"] == m["state_t"]).all())))
        mm = m.copy(); mm["division"] = mm["state_t"].map(pd.read_csv(os.path.join(madeup, "state_division.csv")).set_index("statefip")["division"])
    else:
        mm = m.assign(state_t=m["state"])
    b, se, F, ols = closed_form(mm, m["dLP_t"].values, m["AIado_t"].values, m["AIexp_t"].values, m["weight_t"].values, mm["state_t"].values)
    out.append(("2SLS slope = closed form", r["beta"], b, abs(r["beta"] - b) < 1e-8))
    out.append(("2SLS s.e. = closed form (clusters by state)", r["se"], se, abs(r["se"] - se) < 1e-8))
    out.append(("first-stage F = closed form", r["F"], F, abs(r["F"] - F) < 1e-6 * F))
    beta0 = json.load(open(os.path.join(madeup, "truth.json")))["BETA"]
    out.append(("2SLS slope within 3 s.e. of the designed slope", r["beta"], beta0, abs(r["beta"] - beta0) < 3 * r["se"]))
    out.append(("OLS slope farther than 3 s.e. from the designed slope (confounder present)", ols, beta0, abs(ols - beta0) > 3 * r["se"]))
    return out, r


def main():
    madeup = sys.argv[1]
    s0 = json.load(open(os.path.join(ROOT, "code", "settings.json")))
    codes = [x.strip() for x in open(os.path.join(madeup, "ai_codes.txt")) if x.strip()]
    lines, ok = [], True
    res, r = checks(madeup, s0, codes)
    for name, a, b, passed in res:
        lines.append(f"{'PASS' if passed else 'FAIL'}  {name}: {a:.10g} against {b:.10g}")
        ok &= passed
    lines.append(f"made-up run: slope {r['beta']:.4f} (s.e. {r['se']:.4f}), F {r['F']:.1f}")
    planted = {
        "no person weights": {"use_person_weights": False},
        "denominator of eq. (12) at the start of each decade": {"ado_denominator_year": "start"},
        "PUMA merged without its state": {"puma_key": "puma_only"},
        "1980 shares divided by national employment": {"share_normalise": "national"},
        "unpaid family workers counted as employed": {"unpaid_family_classwkr": []},
        "no regression weights": {"use_regression_weights": False},
        "clusters by CZ instead of state": {"cluster": "czone"},
        "second check: CZ state from its smallest county": {"cz_state_rule": "smallest"},
        "second check: instrument shares from the 2000 persons instead of CBP 1980": {"share_source": "persons2000"},
        "second check: CBP cells without an industry group kept in the share denominator": {"cbp_unmapped": "keep"},
        "second check: PUMA allocation factor ignored": {"use_afactor": False},
        "second check: institutional group quarters counted as employed": {"institutional_gq": []},
    }
    alt = {"no age limit for employment (cannot bind: no person under 16 is at work in the files, as in IPUMS, where employment status is not recorded below 16)": {"min_age": 0},
           "alternative reading, not an error: regression weights from 2000 population in both decades": {"weight_base": "2000"}}
    for name, change in planted.items():
        s = copy.deepcopy(s0)
        s.update(change)
        try:
            res, _ = checks(madeup, s, codes)
            failed = [n for n, a, b, p in res if not p]
            caught = bool(failed)
            why = failed[0] if failed else "no check failed"
        except SystemExit as e:
            caught, why = True, f"stopped: {e}"
        except Exception as e:  # a crash also counts as caught, but is named
            caught, why = True, f"error: {type(e).__name__}"
        lines.append(f"{'PASS' if caught else 'FAIL'}  planted error caught: {name} ({why})")
        ok &= caught
    for name, change in alt.items():
        s = copy.deepcopy(s0); s.update(change)
        res, r2 = checks(madeup, s, codes)
        failed = [n for n, a, b, p in res if not p]
        lines.append(f"INFO  {name}: slope {r2['beta']:.4f} (s.e. {r2['se']:.4f}); checks against the start-of-decade design that differ: {len(failed)}")
    lines.append("ALL PASS" if ok else "SOME FAIL")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
