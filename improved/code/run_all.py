"""One command runs all: python3 code/run_all.py <inputs folder> [<made-up CZ inputs folder>]

Part A runs on the real public files in <inputs folder> (O*NET, NCES crosswalk, the paper's PDF).
Part B (the CZ chain) needs IPUMS, IFR and other files we cannot get. With a second folder it runs on
those files: here only on made-up files (test/make_fake.py). It never ran on the authors' data.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import onet_step  # noqa: E402
import chain  # noqa: E402


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: run_all.py <inputs folder> [<CZ inputs folder>]")
    inputs = sys.argv[1]
    out = os.path.join(os.path.dirname(HERE), "out")
    s = json.load(open(os.path.join(HERE, "settings.json")))
    lines = []
    res = {}
    for rel in [s["onet_primary_release"]] + s["onet_sensitivity_releases"]:
        r = onet_step.run(inputs, rel, out)
        res[rel] = r
        tag = "primary" if rel == s["onet_primary_release"] else "sensitivity"
        lines.append(f"[A {rel} {tag}] Hot Technology titles: {r['hot_titles']} (paper p.11: 157)")
        lines.append(f"[A {rel} {tag}] Table C3 titles found among them: {r['c3_found']} of {r['c3_titles']}; missing: {r['c3_missing']}")
        lines.append(f"[A {rel} {tag}] occupations with at least one C3 title in demand: {r['a3']} (paper p.11: 82)")
        lines.append(f"[A {rel} {tag}] occupations with at least two: {r['a4']} (paper p.11: 82 - 21 = 61)")
        lines.append(f"[A {rel} {tag}] of these, linked to a CIP code of footnote 8: {r['a5']} (not printed)")
        lines.append(f"[A {rel} {tag}] Table 1 titles matched to a SOC 2018 code: {r['t1_matched']} of {r['t1_n']}; unmatched: {r['t1_unmatched']}")
        lines.append(f"[A {rel} {tag}] Table 1 occupations passing filter 1: {r['t1_in_a4']}; passing filters 1 and CIP: {r['t1_in_a5']} of {r['t1_n']}; not passing: {r['t1_not_in_a5']}")
        lines.append(f"[A {rel} {tag}] passing filters 1 and CIP but not in Table 1 (removed by the unstated role screen): {r['a5_not_t1']}")
    prim = res[s["onet_primary_release"]]
    ai_codes = sorted(prim["t1_codes"].values())
    with open(os.path.join(out, "ai_codes.tsv"), "w") as fh:
        fh.write("table1_title\tsoc2018\n")
        for t, c in prim["t1_codes"].items():
            fh.write(f"{t}\t{c}\n")
    if len(sys.argv) > 2:
        czin = sys.argv[2]
        codes_file = os.path.join(czin, "ai_codes.txt")
        if os.path.exists(codes_file):  # made-up files carry made-up codes
            ai_codes = [x.strip() for x in open(codes_file) if x.strip()]
        panel, info = chain.build_panel(czin, s, ai_codes)
        panel.to_csv(os.path.join(out, "panel_madeup.csv"), index=False)
        r = chain.tsls(panel, s)
        lines.append(f"[B made-up] 2SLS beta {r['beta']:.4f} (s.e. {r['se']:.4f}), first stage {r['first_stage']:.3f}, F {r['F']:.1f}, N {r['N']}, clusters {r['clusters']}; rows in {info['rows_in']}; CBP rows without a group dropped {info['cbp_rows_dropped']}")
    open(os.path.join(out, "run_all.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
