"""Part B: the commuting-zone chain of the paper, eq. (12) to (14) and the 2SLS of Table 3 column (8).

Our code, written from the paper; never run on the authors' data. Every open choice is a key of settings.json.
Inputs (folder given by argument), with IPUMS and Autor-Dorn column names:
  persons_<year>.csv   YEAR, STATEFIP, PUMA, PERWT, AGE, SEX, RACE, EDUC, GQ, EMPSTAT, CLASSWKR, WKSWORK1, UHRSWORK, OCCSOC, OCC1990DD, INDNAICS
  cw_puma2000_czone.csv, cw_puma2010_czone.csv   puma (STATEFIP*10000+PUMA), czone, afactor
  cw_cty_czone.csv     cty_fips, czone
  cbp1980.csv          fipstate, fipscty, sic, emp
  industry_key_micro.csv  indnaics, ind_group, manuf, light_manuf
  industry_key_cbp.csv    sic, ind_group
  soc_map.csv          year, occsoc, soc2018, share
  occ1990dd_rti.csv    occ1990dd, rti
  state_division.csv   statefip, division
  cz_shocks.csv        czone, decade, d_china, d_robots   (built from data we cannot get; not rebuilt)
"""
import os
import sys

import numpy as np
import pandas as pd

DECADES = [("2000", "2010"), ("2010", "2020")]


def need(path):
    if not os.path.exists(path):
        sys.exit(f"STOP: input missing: {path}")
    return path


def read(inputs, name, **kw):
    return pd.read_csv(need(os.path.join(inputs, name)), **kw)


# ---------- persons to CZ ----------

def persons_cz(inputs, s, year):
    p = read(inputs, s["years"][year], dtype={"OCCSOC": str, "INDNAICS": str})
    cw = read(inputs, s["puma_crosswalk"][year])
    if s["puma_key"] == "state_puma":
        p["puma_key"] = p["STATEFIP"] * 10000 + p["PUMA"]
        cw["puma_key"] = cw["puma"]
    else:  # planted error only: PUMA alone
        p["puma_key"] = p["PUMA"]
        cw["puma_key"] = cw["puma"] % 10000
    n0 = len(p)
    p = p.merge(cw[["puma_key", "czone", "afactor"]], on="puma_key", how="left")
    if p["czone"].isna().any():
        sys.exit(f"STOP: {int(p['czone'].isna().sum())} person rows of {year} without a CZ")
    p["w"] = (p["PERWT"] if s["use_person_weights"] else 1.0) * (p["afactor"] if s.get("use_afactor", True) else 1.0)
    p.attrs["rows_in"] = n0
    return p


def employed(p, s):
    base = (p["AGE"] >= s["min_age"]) & ~p["CLASSWKR"].isin(s["unpaid_family_classwkr"]) & ~p["GQ"].isin(s["institutional_gq"])
    if s["employed_def"] == "empstat":
        return base & (p["EMPSTAT"] == 1)
    return base & (p["WKSWORK1"] > 0)


def ai_weight(p, inputs, s, year, ai_codes):
    m = read(inputs, "soc_map.csv", dtype={"occsoc": str, "soc2018": str})
    m = m[m["year"].astype(str) == year]
    m = m[m["soc2018"].isin(ai_codes)]
    if s["soc_split"] == "full":
        m = m.assign(share=1.0)
    share = m.groupby("occsoc")["share"].sum().clip(upper=1.0) if s["soc_split"] == "full" else m.groupby("occsoc")["share"].sum()
    return p["OCCSOC"].map(share).fillna(0.0)


def year_tables(inputs, s, year, ai_codes, rti):
    p = persons_cz(inputs, s, year)
    n_in = p.attrs["rows_in"]
    p["emp"] = employed(p, s)
    p["ai"] = ai_weight(p, inputs, s, year, ai_codes) * p["emp"]
    keym = read(inputs, "industry_key_micro.csv", dtype={"indnaics": str})
    p = p.merge(keym, left_on="INDNAICS", right_on="indnaics", how="left")
    pop = p if not s["pop_excl_inst"] else p[~p["GQ"].isin(s["institutional_gq"])]
    cz = pd.DataFrame({
        "P": pop.groupby("czone")["w"].sum(),
        "L": (p["w"] * p["emp"]).groupby(p["czone"]).sum(),
        "L_AI": (p["w"] * p["ai"]).groupby(p["czone"]).sum(),
    })
    # national industry totals (all CZs), for eq. (14)
    e = p[p["emp"]]
    nat = pd.DataFrame({
        "L_i": e.groupby("ind_group")["w"].sum(),
        "L_AI_i": (e["w"] * e["ai"]).groupby(e["ind_group"]).sum(),
    })
    # initial characteristics (p.14)
    w = pop["w"]
    g = pop["czone"]
    ctl = pd.DataFrame({
        "log_pop": np.log(w.groupby(g).sum()),
        "sh_female": (w * (pop["SEX"] == 2)).groupby(g).sum() / w.groupby(g).sum(),
        "sh_college": (w * (pop["EDUC"] >= s["college_educ_min"])).groupby(g).sum() / w.groupby(g).sum(),
        "sh_white": (w * pop["RACE"].isin(s["white_race"])).groupby(g).sum() / w.groupby(g).sum(),
        "sh_old": (w * (pop["AGE"] >= s["old_age"])).groupby(g).sum() / w.groupby(g).sum(),
    })
    ew, eg = e["w"], e["czone"]
    mf = e["manuf"] == 1
    ctl["sh_manuf"] = (ew * mf).groupby(eg).sum() / ew.groupby(eg).sum()
    ctl["sh_female_manuf"] = (ew * mf * (e["SEX"] == 2)).groupby(eg).sum() / (ew * mf).groupby(eg).sum()
    ctl["sh_light_manuf"] = (ew * mf * (e["light_manuf"] == 1)).groupby(eg).sum() / (ew * mf).groupby(eg).sum()
    if year == s["routine_from_year"]:
        hours = ew * (e["UHRSWORK"] * e["WKSWORK1"] if s["routine_tercile_weight"] == "hours" else 1.0)
        r = e["OCC1990DD"].map(rti.set_index("occ1990dd")["rti"])
        if r.isna().any():
            sys.exit("STOP: occupations without an RTI value")
        order = np.argsort(r.values)
        cum = np.cumsum(hours.values[order]) / hours.sum()
        cut = r.values[order][np.searchsorted(cum, 2 / 3)]
        top = r > cut
        ctl["sh_routine"] = (hours * top).groupby(eg).sum() / hours.groupby(eg).sum()
    ctl = ctl.fillna(0.0)
    return cz, nat, ctl, n_in


# ---------- 1980 shares (CBP) ----------

def shares_1980(inputs, s):
    cbp = read(inputs, "cbp1980.csv", dtype={"sic": str})
    cty = read(inputs, "cw_cty_czone.csv")
    key = read(inputs, "industry_key_cbp.csv", dtype={"sic": str})
    cbp["cty_fips"] = cbp["fipstate"] * 1000 + cbp["fipscty"]
    cbp = cbp.merge(cty, on="cty_fips", how="left").merge(key, on="sic", how="left")
    if cbp["czone"].isna().any():
        sys.exit("STOP: CBP counties without a CZ")
    dropped = int(cbp["ind_group"].isna().sum())
    if s["cbp_unmapped"] == "drop":
        cbp = cbp[cbp["ind_group"].notna()]
    else:  # second check: "keep" was a no-op (groupby drops missing keys); cells without a group now stay in the CZ total
        cbp = cbp.assign(ind_group=cbp["ind_group"].fillna(-1))
    ci = cbp.groupby(["czone", "ind_group"])["emp"].sum().rename("emp").reset_index()
    if s["share_normalise"] == "cz_total":
        ci["lam"] = ci["emp"] / ci.groupby("czone")["emp"].transform("sum")
    else:  # planted error only: national total
        ci["lam"] = ci["emp"] / ci["emp"].sum()
    # state of a CZ: state of its county with most 1980 CBP employment
    big = cbp.groupby(["czone", "cty_fips"])["emp"].sum().reset_index().sort_values("emp").groupby("czone")
    big = big.tail(1) if s.get("cz_state_rule", "largest") == "largest" else big.head(1)  # head: planted error only
    cz_state = big.set_index("czone")["cty_fips"] // 1000
    return ci, cz_state, dropped


# ---------- the panel ----------

def build_panel(inputs, s, ai_codes):
    rti = read(inputs, "occ1990dd_rti.csv")
    yrs = {}
    rows_in = {}
    for y in ["2000", "2010", "2020"]:
        cz, nat, ctl, n = year_tables(inputs, s, y, ai_codes, rti)
        yrs[y] = (cz, nat, ctl)
        rows_in[y] = n
    lam, cz_state, cbp_dropped = shares_1980(inputs, s)
    if s.get("share_source", "cbp1980") == "persons2000":  # planted error only: shares from the 2000 persons, not CBP 1980
        p = persons_cz(inputs, s, "2000"); p = p[employed(p, s)]
        keym = read(inputs, "industry_key_micro.csv", dtype={"indnaics": str})
        p = p.merge(keym, left_on="INDNAICS", right_on="indnaics", how="left")
        ci = p.groupby(["czone", "ind_group"])["w"].sum().rename("emp").reset_index()
        ci["lam"] = ci["emp"] / ci.groupby("czone")["emp"].transform("sum")
        lam = ci
    div = read(inputs, "state_division.csv").set_index("statefip")["division"]
    shocks = read(inputs, "cz_shocks.csv")
    routine = yrs[s["routine_from_year"]][2]["sh_routine"]
    out = []
    for t, (y0, y1) in enumerate(DECADES, start=1):
        cz0, nat0, ctl0 = yrs[y0]
        cz1, nat1, _ = yrs[y1]
        dy = s["ado_denominator_year"] if s["ado_denominator_year"] != "start" else y0
        L_den = yrs[dy][0]["L"]
        d = pd.DataFrame(index=cz0.index)
        d["AIado"] = (cz1["L_AI"] - cz0["L_AI"]) / L_den
        sy = s["shift_denominator_year"] if s["shift_denominator_year"] != "start" else y0
        shift = (nat1["L_AI_i"].reindex(nat0.index.union(nat1.index), fill_value=0)
                 - nat0["L_AI_i"].reindex(nat0.index.union(nat1.index), fill_value=0)) / yrs[sy][1]["L_i"]
        lt = lam.assign(shift=lam["ind_group"].map(shift).fillna(0.0))
        d["AIexp"] = (lt["lam"] * lt["shift"]).groupby(lt["czone"]).sum().reindex(d.index).fillna(0.0)
        d["dLP"] = cz1["L"] / cz1["P"] - cz0["L"] / cz0["P"]
        cbase = ctl0 if s["controls_timing"] == "start" else yrs["2000"][2]
        for c in ["log_pop", "sh_female", "sh_college", "sh_white", "sh_old", "sh_manuf", "sh_female_manuf", "sh_light_manuf"]:
            d[c] = cbase[c]
        d["sh_routine"] = routine
        wb = cz0["P"] if s["weight_base"] == "start" else yrs["2000"][0]["P"]
        d["weight"] = wb / wb.sum()
        d["decade"] = t
        d["state"] = cz_state.reindex(d.index)
        d["division"] = d["state"].map(div)
        out.append(d.reset_index().rename(columns={"index": "czone"}))
    panel = pd.concat(out, ignore_index=True)
    panel = panel.merge(shocks, on=["czone", "decade"], how="left")
    if panel[["d_china", "d_robots", "division", "state"]].isna().any().any():
        sys.exit("STOP: CZ shocks, state or division missing for some CZ")
    info = {"rows_in": rows_in, "cbp_rows_dropped": cbp_dropped, "n": len(panel)}
    return panel, info


CONTROLS = ["log_pop", "sh_female", "sh_college", "sh_white", "sh_old", "sh_manuf", "sh_female_manuf",
            "sh_light_manuf", "sh_routine", "d_china", "d_robots"]


def design(panel, controls):
    divs = sorted(panel["division"].unique())
    W = [np.ones(len(panel))]
    W += [(panel["division"] == d).astype(float).values for d in divs[1:]]
    W += [(panel["decade"] == 2).astype(float).values]
    W += [panel[c].values for c in controls]
    return np.column_stack(W)


def tsls(panel, s, controls=CONTROLS):
    """2SLS in matrix form, weighted, clustered (eq. 13 with eq. 14 as instrument)."""
    y = panel["dLP"].values
    W = design(panel, controls)
    X = np.column_stack([panel["AIado"].values, W])
    Z = np.column_stack([panel["AIexp"].values, W])
    w = panel["weight"].values if s["use_regression_weights"] else np.ones(len(panel))
    sw = np.sqrt(w)
    Xw, Zw, yw = X * sw[:, None], Z * sw[:, None], y * sw
    PzX = Zw @ np.linalg.solve(Zw.T @ Zw, Zw.T @ Xw)
    A = np.linalg.inv(PzX.T @ Xw)
    b = A @ (PzX.T @ yw)
    e = yw - Xw @ b
    g = panel["state"].values if s["cluster"] == "state" else panel["czone"].values
    meat = np.zeros((X.shape[1], X.shape[1]))
    for gv in np.unique(g):
        k = g == gv
        sc = PzX[k].T @ e[k]
        meat += np.outer(sc, sc)
    N, K, G = len(y), X.shape[1], len(np.unique(g))
    c = G / (G - 1) * (N - 1) / (N - K) if s["small_sample"] == "stata" else 1.0
    V = c * A @ meat @ A
    # first stage and its clustered F (one instrument): squared clustered t
    fb = np.linalg.lstsq(Zw, Xw[:, 0], rcond=None)[0]
    r = Xw[:, 0] - Zw @ fb
    Af = np.linalg.inv(Zw.T @ Zw)
    mf = np.zeros((Z.shape[1], Z.shape[1]))
    for gv in np.unique(g):
        k = g == gv
        sc = Zw[k].T @ r[k]
        mf += np.outer(sc, sc)
    Vf = c * Af @ mf @ Af
    return {"beta": b[0], "se": float(np.sqrt(V[0, 0])), "first_stage": fb[0],
            "first_se": float(np.sqrt(Vf[0, 0])), "F": float(fb[0] ** 2 / Vf[0, 0]), "N": N, "clusters": G}
