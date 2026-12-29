"""Read the printed lists of the paper from its PDF (never typed here).

Table 1 (AI-related occupations), Table C3 (software titles) and the CIP codes of footnote 8.
The PDF is the February 2024 Economic Policy panel manuscript (inputs/SOURCES.tsv).
"""
import re
import sys
import unicodedata

import fitz  # PyMuPDF

NOISE = re.compile(r"^(For Review Only|Page \d+ of \d+|https?://\S+|Manuscripts submitted to Economic Policy|\d{1,2})$")


def _lines(doc, page_index):
    out = []
    for ln in doc[page_index].get_text().splitlines():
        s = " ".join(unicodedata.normalize("NFKC", ln).split())
        if s and not NOISE.match(s):
            out.append(s)
    return out


def _find_page(doc, heading):
    for i in range(len(doc)):
        if heading in doc[i].get_text():
            return i
    sys.exit(f"STOP: heading not found in the PDF: {heading}")


def read_lists(pdf_path):
    doc = fitz.open(pdf_path)
    # Table 1: lines between its heading and the note "Occupations are classified"
    p1 = _find_page(doc, "Table 1: AI-Related Occupations")
    ls = _lines(doc, p1)
    a = ls.index("Table 1: AI-Related Occupations") + 1
    b = next(i for i, s in enumerate(ls) if s.startswith("Occupations are classified"))
    table1 = ls[a:b]
    # Table C3: lines between its heading and "References"
    p3 = _find_page(doc, "Table C3: Software used to Identify")
    ls = _lines(doc, p3)
    a = next(i for i, s in enumerate(ls) if s.startswith("Table C3:")) + 1
    b = ls.index("References") if "References" in ls else len(ls)
    tablec3 = ls[a:b]
    # footnote 8: the CIP codes "among the occupations that pass the first filter"
    full = unicodedata.normalize("NFKC", " ".join(" ".join(doc[i].get_text().split()) for i in range(len(doc))))
    m = re.search(r"corresponding CIP codes among the occupations that pass the first filter are:(.{0,120}?)\.\s", full)
    if not m:
        sys.exit("STOP: footnote 8 not found")
    cips = re.findall(r"\d{6}", m.group(1))
    return table1, tablec3, cips


if __name__ == "__main__":
    t1, c3, cips = read_lists(sys.argv[1])
    print(len(t1), "Table 1 titles;", len(c3), "Table C3 titles;", len(cips), "CIP codes")
    for x in t1:
        print("T1", x)
    for x in c3:
        print("C3", x)
    print("CIP", cips)
