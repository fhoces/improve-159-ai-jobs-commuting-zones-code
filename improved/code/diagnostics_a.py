"""Diagnostics of the miss on the 82 and 61 counts (written after the miss; marked as diagnostics)."""
import csv, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_lists import read_lists
from onet_step import norm
inputs, rel = sys.argv[1], sys.argv[2]
t1, c3, cips = read_lists(os.path.join(inputs, "paper_feb2024.pdf"))
c3n = {norm(x) for x in c3}
rows = list(csv.DictReader(open(os.path.join(inputs, "onet", f"tech_skills_{rel}.txt"), encoding="utf-8"), delimiter="\t"))
def count(level, need_demand):
    occ = {}
    for r in rows:
        if norm(r["Example"]) in c3n and (r["In Demand"] == "Y" or not need_demand):
            k = r["O*NET-SOC Code"] if level == 8 else r["O*NET-SOC Code"][:7]
            occ.setdefault(k, set()).add(norm(r["Example"]))
    return len(occ), sum(len(v) >= 2 for v in occ.values())
for level in (6, 8):
    for nd in (True, False):
        a, b = count(level, nd)
        print(f"diagnostic {rel}: level {level}-digit, in-demand required {nd}: at least one {a}, at least two {b}, dropped by filter 1 {a-b} (paper 82, 61, 21)")
# 8-digit path continued: occupations passing filter 1 at 8 digits, then the CIP filter at 6 digits
from onet_step import load_cip_soc
links, titles = load_cip_soc(os.path.join(inputs, "CIP2020_SOC2018_Crosswalk.xlsx"))
occ = {}
for r in rows:
    if norm(r["Example"]) in c3n and r["In Demand"] == "Y":
        occ.setdefault(r["O*NET-SOC Code"], set()).add(norm(r["Example"]))
two8 = {k for k, v in occ.items() if len(v) >= 2}
six = {k[:7] for k in two8}
cipd = {o for o in six if links.get(o, set()) & set(cips)}
od = {r["O*NET-SOC Code"][:7]: r["Title"] for r in csv.DictReader(open(os.path.join(inputs, "onet", f"occupation_data_{rel}.txt"), encoding="utf-8"), delimiter="\t") if r["O*NET-SOC Code"].endswith(".00")}
t1codes = {o for o in set(od) | set(titles) if norm(od.get(o) or titles.get(o, "")) in {norm(t) for t in t1}}
print(f"diagnostic {rel}: 8-digit path: {len(two8)} codes pass filter 1 = {len(six)} SOC 6-digit; CIP-linked {len(cipd)}; Table 1 inside {len(t1codes & cipd)} of {len(t1)}; extra: {sorted(o + ' ' + (od.get(o) or titles.get(o,'')) for o in cipd - t1codes)}")
