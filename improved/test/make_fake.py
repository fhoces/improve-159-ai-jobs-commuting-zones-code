"""Made-up files for part B, shaped like the real ones (IPUMS person extracts, Autor-Dorn crosswalks,
County Business Patterns 1980), with a design known in advance so that the tests can check each CZ.

Sizes as the paper: 722 CZs, 48 states plus DC, 9 divisions, 188 industry groups, 3 samples.
Person rows carry large PERWT so that the files stay small (about 250,000 rows in all).
Design (CZ c, decade t, industry i):
  AI change in CZ c, industry i = L_ci2000 * s_it   (so the national shift of industry i is exactly s_it)
  plus u_ct * L_c2000 in industry 0, with sum over CZs of u_ct * L_c2000 = 0 (the national shift is unchanged)
  => AIado_ct = sum_i omega_ci2000 s_it + u_ct ; AIexp_ct = sum_i lambda_ci1980 s_it (exact)
  dLP_ct = alpha_div + alpha_t + BETA * AIado_ct + GAMMA * log P_c,t0 + RHO * u_ct + eta_ct (u is the confounder)
Writes the files and truth.csv (AIado, AIexp, dLP, weight and state by CZ and decade) and truth.json (BETA).
Added at the second check (28 December 2026), so that merge and weight errors cannot hide: pairs of small CZs that
share one PUMA (allocation factor below 1), CZs whose last PUMA and one small county lie across a state line, and
persons at work in institutional group quarters (in an AI occupation, so that the filter is tested).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

BETA, GAMMA, RHO = -1.6, 0.002, 0.8
NCZ, NIND, NAI = 722, 188, 19


def main(out, seed=159):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    states = [s for s in range(1, 57) if s not in (2, 3, 7, 14, 15, 43, 52)][:49]  # 48 mainland states + DC
    division = {s: (k % 9) + 1 for k, s in enumerate(states)}
    pd.DataFrame({"statefip": states, "division": [division[s] for s in states]}).to_csv(f"{out}/state_division.csv", index=False)
    cz_ids = np.sort(rng.choice(np.arange(100, 40000), NCZ, replace=False))
    cz_state = rng.choice(states, NCZ)
    # second check: every 10th CZ shares its state with the next, so that shared PUMAs (afactor < 1) can occur
    for k in range(0, NCZ - 1, 10):
        cz_state[k + 1] = cz_state[k]
    # counties: 1 to 8 per CZ; FIPS = state*1000 + county
    cty_rows, used = [], set()
    for cz, st in zip(cz_ids, cz_state):
        for _ in range(rng.integers(1, 9)):
            while True:
                f = st * 1000 + int(rng.integers(1, 999))
                if f not in used:
                    used.add(f)
                    break
            cty_rows.append((f, cz))
    cty = pd.DataFrame(cty_rows, columns=["cty_fips", "czone"])
    cty.to_csv(f"{out}/cw_cty_czone.csv", index=False)
    # PUMAs: numbered within state from 100 (so the same PUMA number recurs across states)
    # 2000 PUMAs and 2010 PUMAs differ; big CZs have several PUMAs; every 10th pair of small CZs shares one PUMA
    P2000 = np.exp(rng.normal(11.3, 1.3, NCZ)).clip(1500, 1.5e7)
    # second check: CZs with 3 or more PUMAs put their last PUMA and one small county in the next state (CZs across state lines)
    other_state = {k: states[(states.index(int(cz_state[k])) + 1) % len(states)] for k in range(NCZ) if int(P2000[k] // 150000) >= 3}
    extra = []
    for k, st2 in other_state.items():
        while True:
            f = st2 * 1000 + int(rng.integers(1, 999))
            if f not in used:
                used.add(f)
                break
        extra.append((f, cz_ids[k]))
    cty = pd.concat([cty, pd.DataFrame(extra, columns=["cty_fips", "czone"])], ignore_index=True)
    cty.to_csv(f"{out}/cw_cty_czone.csv", index=False)
    pumas = {}
    for era in ("2000", "2010"):
        nxt = {s: 100 for s in states}
        rows, owner = [], {}
        k = 0
        while k < NCZ:
            st = int(cz_state[k])
            if k + 1 < NCZ and cz_state[k + 1] == st and P2000[k] < 60000 and P2000[k + 1] < 60000 and k % 10 == 0:
                pu = nxt[st]; nxt[st] += 100
                a = P2000[k] / (P2000[k] + P2000[k + 1])
                rows += [(st * 10000 + pu, cz_ids[k], a), (st * 10000 + pu, cz_ids[k + 1], 1 - a)]
                owner[k] = owner[k + 1] = [(st, pu, None)]
                k += 2
                continue
            n = max(1, int(P2000[k] // 150000) + (1 if era == "2010" and P2000[k] > 400000 else 0))
            lst = []
            for j in range(n):
                stj = other_state[k] if (k in other_state and j == n - 1) else st
                pu = nxt[stj]; nxt[stj] += 100
                rows.append((stj * 10000 + pu, cz_ids[k], 1.0)); lst.append((stj, pu, 1.0 / n))
            owner[k] = lst
            k += 1
        pd.DataFrame(rows, columns=["puma", "czone", "afactor"]).to_csv(f"{out}/cw_puma{era}_czone.csv", index=False)
        pumas[era] = owner
    # industries: group 0 = large services group holding the confounder; codes look like INDNAICS and SIC
    groups = np.arange(NIND)
    indnaics = {g: [f"{3000 + 37 * g + j}" for j in range(rng.integers(1, 3))] for g in groups}
    manuf = {g: int(20 <= g < 60) for g in groups}
    light = {g: int(20 <= g < 30) for g in groups}
    pd.DataFrame([(c, g, manuf[g], light[g]) for g in groups for c in indnaics[g]],
                 columns=["indnaics", "ind_group", "manuf", "light_manuf"]).to_csv(f"{out}/industry_key_micro.csv", index=False)
    sic = {g: [f"{100 + 7 * g + j:04d}" for j in range(rng.integers(1, 4))] for g in groups}
    pd.DataFrame([(c, g) for g in groups for c in sic[g]], columns=["sic", "ind_group"]).to_csv(f"{out}/industry_key_cbp.csv", index=False)
    # occupations: 19 AI codes (SOC 2018 style), 60 others; SOC 2000 and 2010 codes map with shares
    ai_codes = [f"15-{1200 + k:04d}" for k in range(NAI)]
    other = [f"{rng.integers(11, 54)}-{rng.integers(1000, 9999):04d}" for _ in range(60)]
    open(f"{out}/ai_codes.txt", "w").write("\n".join(ai_codes) + "\n")
    smap = []
    for yr, pre in (("2000", "A"), ("2010", "B"), ("2020", "")):
        for k, c in enumerate(ai_codes):
            oc = (pre + c) if pre else c
            smap.append((yr, oc, c, 1.0))
        if pre:  # one older code split between an AI code and a non-AI code (share 0.5)
            smap.append((yr, pre + "15-SPLT", ai_codes[0], 0.5)); smap.append((yr, pre + "15-SPLT", other[0], 0.5))
        for c in other:
            smap.append((yr, (pre + c) if pre else c, c, 1.0))
    pd.DataFrame(smap, columns=["year", "occsoc", "soc2018", "share"]).to_csv(f"{out}/soc_map.csv", index=False)
    occ_dd = np.arange(3, 900, 9)
    rti = pd.DataFrame({"occ1990dd": occ_dd, "rti": rng.normal(0, 1, len(occ_dd))})
    rti.to_csv(f"{out}/occ1990dd_rti.csv", index=False)

    # design at CZ level
    active = [np.unique(np.concatenate([[0], rng.choice(np.arange(1, NIND), rng.integers(8, 30), replace=False)])) for _ in range(NCZ)]
    lam1980, om2000 = [], []
    for k in range(NCZ):
        v = rng.gamma(1.0, 1.0, len(active[k])); v[0] = v.sum() * 0.3
        lam = v / v.sum()
        om = lam * np.exp(rng.normal(0, 0.15, len(lam))); om /= om.sum()
        lam1980.append(lam); om2000.append(om)
    s = {1: rng.normal(0.002, 0.008, NIND).clip(-0.012, 0.03), 2: rng.normal(0.004, 0.008, NIND).clip(-0.012, 0.03)}
    growth = {1: np.exp(rng.normal(0.08, 0.12, NCZ)), 2: np.exp(rng.normal(0.06, 0.12, NCZ))}
    P = {"2000": P2000}
    P["2010"] = P2000 * growth[1]
    P["2020"] = P["2010"] * growth[2]
    erate = {"2000": rng.uniform(0.45, 0.65, NCZ)}
    L = {"2000": erate["2000"] * P["2000"]}
    base_ai = 0.05
    Lci = {"2000": [om2000[k] * L["2000"][k] for k in range(NCZ)]}
    AIci = {"2000": [base_ai * x for x in Lci["2000"]]}
    div_eff = {d: rng.normal(0, 0.01) for d in range(1, 10)}
    truth = []
    for t, (y0, y1) in ((1, ("2000", "2010")), (2, ("2010", "2020"))):
        u = rng.normal(0, 0.0025, NCZ).clip(-0.006, 0.006)
        u = u - (u * L["2000"]).sum() / L["2000"].sum()
        ado = np.array([(Lci["2000"][k] * s[t][active[k]]).sum() / L["2000"][k] + u[k] for k in range(NCZ)])
        exp_ = np.array([(lam1980[k] * s[t][active[k]]).sum() for k in range(NCZ)])
        div = np.array([division[int(st)] for st in cz_state])
        dlp = (np.array([div_eff[d] for d in div]) + (0.01 if t == 2 else 0.0) + BETA * ado
               + GAMMA * np.log(P[y0]) + RHO * u + rng.normal(0, 0.002, NCZ))
        erate[y1] = erate[y0] + dlp
        L[y1] = erate[y1] * P[y1]
        AIci[y1] = []
        Lci[y1] = []
        for k in range(NCZ):
            ai = AIci[y0][k] + Lci["2000"][k] * s[t][active[k]]
            ai[0] += u[k] * L["2000"][k]
            if (ai < 0).any():
                sys.exit("generator: negative AI employment; change the seed")
            AIci[y1].append(ai)
            non = L[y1][k] - ai.sum()
            mix = om2000[k] * np.exp(rng.normal(0, 0.05, len(ai))); mix /= mix.sum()
            Lci[y1].append(ai + non * mix)
        w0 = P[y0] / P[y0].sum()
        for k in range(NCZ):
            truth.append((cz_ids[k], t, ado[k], exp_[k], dlp[k], w0[k], int(cz_state[k])))
    truth = pd.DataFrame(truth, columns=["czone", "decade", "AIado", "AIexp", "dLP", "weight", "state"])
    # a PUMA shared by two CZs is split by its factor: both CZs then carry the pooled values of the pair
    for k in range(NCZ):
        if pumas["2000"][k][0][2] is None and k + 1 < NCZ and pumas["2000"][k + 1] == pumas["2000"][k]:
            a = P2000[k] / (P2000[k] + P2000[k + 1])
            for t, (y0, y1) in ((1, ("2000", "2010")), (2, ("2010", "2020"))):
                kk = [k, k + 1]
                d_ai = sum(AIci[y1][j].sum() - AIci[y0][j].sum() for j in kk)
                ado = d_ai / sum(L["2000"][j] for j in kk)
                dlp = sum(L[y1][j] for j in kk) / sum(P[y1][j] for j in kk) - sum(L[y0][j] for j in kk) / sum(P[y0][j] for j in kk)
                tot = P[y0].sum()
                for j, fa in ((k, a), (k + 1, 1 - a)):
                    m = (truth["czone"] == cz_ids[j]) & (truth["decade"] == t)
                    truth.loc[m, ["AIado", "dLP", "weight"]] = [ado, dlp, fa * sum(P[y0][i] for i in kk) / tot]
    truth.to_csv(f"{out}/truth.csv", index=False)
    json.dump({"BETA": BETA}, open(f"{out}/truth.json", "w"))
    pd.DataFrame({"czone": np.repeat(cz_ids, 2), "decade": np.tile([1, 2], NCZ),
                  "d_china": rng.normal(0.5, 0.5, 2 * NCZ), "d_robots": rng.normal(0.3, 0.3, 2 * NCZ)}).to_csv(f"{out}/cz_shocks.csv", index=False)
    # CBP 1980: county x SIC, employment by lam1980 split over counties and SIC codes; plus unmapped SIC rows
    cbp = []
    for k in range(NCZ):
        cts = cty.loc[cty["czone"] == cz_ids[k], "cty_fips"].values
        cw = rng.dirichlet(np.ones(len(cts)))
        if k in other_state:  # the county across the state line is small
            cw = np.where(cts // 1000 == other_state[k], cw * 0.05, cw); cw = cw / cw.sum()
        tot = 0.4 * P2000[k]
        for gi, g in enumerate(active[k]):
            codes = sic[g]
            for ci_, f in enumerate(cts):
                for j, c in enumerate(codes):
                    e = tot * lam1980[k][gi] * cw[ci_] / len(codes)
                    cbp.append((f // 1000, f % 1000, c, e))
        cbp.append((cts[0] // 1000, cts[0] % 1000, "9999", 0.02 * tot))  # an SIC code with no group
    pd.DataFrame(cbp, columns=["fipstate", "fipscty", "sic", "emp"]).to_csv(f"{out}/cbp1980.csv", index=False)

    # persons: for each CZ and year, rows that realise P, L and the AI and non-AI employment by industry
    yearcode = {"2000": (2000, "2000", "2000"), "2010": (2011, "2010", "2000"), "2020": (2021, "2020", "2010")}
    occ_pre = {"2000": "A", "2010": "B", "2020": ""}
    for yr, (YEAR, smp, era) in yearcode.items():
        rows = []
        for k in range(NCZ):
            parts = pumas[era][k]
            for (st, pu, frac) in parts:
                f = 1.0 if frac is None else frac
                if frac is None:  # shared PUMA: realise the pair's totals once (the first CZ of the pair writes)
                    pair = [j for j in (k - 1, k, k + 1) if 0 <= j < NCZ and pumas[era][j] == parts]
                    if k != pair[0]:
                        continue
                    ks = pair
                else:
                    ks = [k]
                def add(wt, emp, occ, ind, **kw):
                    if wt <= 0:
                        return
                    n = int(rng.integers(1, 4))
                    for _ in range(n):
                        rows.append(dict(YEAR=YEAR, STATEFIP=st, PUMA=pu, PERWT=wt / n,
                                         AGE=kw.get("age", int(rng.integers(16, 64)) if emp else int(rng.integers(16, 91))), SEX=int(rng.integers(1, 3)),
                                         RACE=int(rng.choice([1, 1, 1, 2, 4, 8])), EDUC=int(rng.integers(0, 12)),
                                         GQ=kw.get("gq", 1), EMPSTAT=1 if emp else int(rng.choice([2, 3])),
                                         CLASSWKR=kw.get("cls", 22), WKSWORK1=int(rng.integers(1, 53)) if emp else 0,
                                         UHRSWORK=int(rng.integers(10, 60)) if emp else 0, OCCSOC=occ, OCC1990DD=int(rng.choice(occ_dd)),
                                         INDNAICS=ind))
                for kk in ks:
                    aiv, allv = AIci[yr][kk], Lci[yr][kk]
                    for gi, g in enumerate(active[kk]):
                        ind = indnaics[g][int(rng.integers(0, len(indnaics[g])))]
                        a = aiv[gi] * f
                        # part of the AI work goes through the split code (share 0.5), as in the SOC revisions
                        if occ_pre[yr] and gi == 0:
                            add(a * 0.4, True, occ_pre[yr] + ai_codes[int(rng.integers(0, NAI))], ind)
                            add(a * 0.6 / 0.5, True, occ_pre[yr] + "15-SPLT", ind)
                        else:
                            add(a, True, occ_pre[yr] + ai_codes[int(rng.integers(0, NAI))], ind)
                        nonai = (allv[gi] - aiv[gi]) * f
                        if occ_pre[yr] and gi == 0:
                            nonai -= a * 0.6  # the other half of the split code's weight is non-AI employment
                        add(nonai, True, occ_pre[yr] + other[int(rng.integers(1, 60))], ind)
                    unpaid = 0.004 * P[yr][kk] * f
                    inst_emp = 0.002 * P[yr][kk] * f  # second check: at work but in institutional group quarters (excluded by the paper's filter)
                    notemp = (P[yr][kk] - L[yr][kk]) * f - unpaid - inst_emp
                    add(notemp * 0.85, False, "0", "0")
                    add(notemp * 0.05, False, "0", "0", gq=3)  # institutional: not employed, in population
                    add(notemp * 0.10, False, "0", "0", age=int(rng.integers(0, 16)))
                    # at work but not counted as employed by the paper: unpaid family workers (in an AI occupation, to test the filter)
                    add(unpaid, True, occ_pre[yr] + ai_codes[0], indnaics[0][0], cls=29)
                    add(inst_emp, True, occ_pre[yr] + ai_codes[1], indnaics[0][0], gq=3)
        pd.DataFrame(rows).to_csv(f"{out}/persons_{yr}.csv", index=False)
    print(f"made-up files written to {out}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 159)
