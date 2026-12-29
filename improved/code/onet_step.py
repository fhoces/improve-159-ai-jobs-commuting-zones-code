"""Part A: from O*NET Hot Technologies to the AI-related occupations (paper pages 11 and 12).

Runs on real public files. Writes out/onet_<release>.tsv (the occupations at each filter) and
returns the counts that out/checks.txt compares with the paper's printed counts.
"""
import csv
import os
import sys

import openpyxl

from paper_lists import read_lists


def norm(s):
    return " ".join(str(s).lower().split())


def load_cip_soc(xlsx):
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    ws = wb["SOC-CIP"]
    rows = list(ws.iter_rows(values_only=True))
    head = rows[0]
    i_soc, i_title, i_cip = head.index("SOC2018Code"), head.index("SOC2018Title"), head.index("CIP2020Code")
    links, titles = {}, {}
    for r in rows[1:]:
        if r[i_soc] is None:
            continue
        soc = str(r[i_soc]).strip()
        cip = str(r[i_cip]).replace(".", "").strip()
        links.setdefault(soc, set()).add(cip)
        titles[soc] = str(r[i_title]).strip()
    return links, titles


def run(inputs, release, outdir):
    pdf = os.path.join(inputs, "paper_feb2024.pdf")
    ts = os.path.join(inputs, "onet", f"tech_skills_{release}.txt")
    od = os.path.join(inputs, "onet", f"occupation_data_{release}.txt")
    xw = os.path.join(inputs, "CIP2020_SOC2018_Crosswalk.xlsx")
    for f in (pdf, ts, od, xw):
        if not os.path.exists(f):
            sys.exit(f"STOP: input missing: {f}")
    table1, c3, cips = read_lists(pdf)
    with open(ts, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    hot = {r["Example"] for r in rows if r["Hot Technology"] == "Y"}
    hot_norm = {norm(x): x for x in hot}
    c3_found = [x for x in c3 if norm(x) in hot_norm]
    c3_missing = [x for x in c3 if norm(x) not in hot_norm]
    c3n = {norm(x) for x in c3}
    # occupation (6-digit SOC 2018) -> set of Table C3 titles in demand
    occ_sw = {}
    for r in rows:
        if r["In Demand"] == "Y" and norm(r["Example"]) in c3n:
            occ_sw.setdefault(r["O*NET-SOC Code"][:7], set()).add(norm(r["Example"]))
    a3 = set(occ_sw)
    a4 = {o for o, s in occ_sw.items() if len(s) >= 2}
    links, soc_titles = load_cip_soc(xw)
    a5 = {o for o in a4 if links.get(o, set()) & set(cips)}
    # titles of 6-digit codes: O*NET .00 title, else SOC 2018 title from the NCES file
    with open(od, newline="", encoding="utf-8") as fh:
        onet_titles = {r["O*NET-SOC Code"][:7]: r["Title"] for r in csv.DictReader(fh, delimiter="\t")
                       if r["O*NET-SOC Code"].endswith(".00")}
    def title(o):
        return onet_titles.get(o) or soc_titles.get(o) or ""
    by_title = {}
    for o in set(onet_titles) | set(soc_titles):
        by_title.setdefault(norm(title(o)), set()).add(o)
    t1_codes, t1_unmatched = {}, []
    for t in table1:
        codes = by_title.get(norm(t), set())
        if len(codes) == 1:
            t1_codes[t] = next(iter(codes))
        else:
            t1_unmatched.append(t)
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, f"onet_{release}.tsv"), "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["soc2018", "title", "n_c3_in_demand", "pass_two", "pass_cip", "in_table1"])
        t1set = set(t1_codes.values())
        for o in sorted(a3):
            w.writerow([o, title(o), len(occ_sw[o]), int(o in a4), int(o in a5), int(o in t1set)])
    return {
        "release": release,
        "hot_titles": len(hot),
        "c3_titles": len(c3),
        "c3_found": len(c3_found),
        "c3_missing": c3_missing,
        "a3": len(a3),
        "a4": len(a4),
        "a5": len(a5),
        "t1_n": len(table1),
        "t1_matched": len(t1_codes),
        "t1_unmatched": t1_unmatched,
        "t1_in_a4": sum(c in a4 for c in t1_codes.values()),
        "t1_in_a5": sum(c in a5 for c in t1_codes.values()),
        "t1_not_in_a5": [t for t, c in t1_codes.items() if c not in a5],
        "a5_not_t1": sorted(f"{o} {title(o)}" for o in a5 - set(t1_codes.values())),
        "t1_codes": t1_codes,
    }
