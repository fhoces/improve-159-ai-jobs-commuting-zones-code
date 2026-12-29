# Improvement of "Artificial Intelligence and Jobs: Evidence from US Commuting Zones" (Bonfiglioli, Crinò, Gancia and Papadakis)

Economic Policy panel manuscript of February 2024 (the article appeared in Economic Policy in 2025).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the chain behind Table 3, column 8 (the 2SLS effect of AI adoption on the employment-to-population ratio across
commuting zones). The first step, from the O*NET list of software to the AI-related occupations, runs on public files. The rest was tested on
made-up files only: our code never ran on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://www.economic-policy.org/wp-content/uploads/2024/03/EcPol-2023-213.R1_Proof_hi_Bonfiglioli_et_al.pdf (save it as
  `improved/inputs/paper_feb2024.pdf`). The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **O*NET Technology Skills and Occupation Data**, releases 27.2, 27.3 and 28.0 (public, CC BY 4.0): https://www.onetcenter.org/database.html,
  for example https://www.onetcenter.org/dl_files/database/db_27_3_text/Technology%20Skills.txt. Names, addresses and checksums in
  `improved/inputs/SOURCES.tsv`.
- **CIP 2020 to SOC 2018 crosswalk** (public): https://nces.ed.gov/ipeds/cipcode/Files/CIP2020_SOC2018_Crosswalk.xlsx.
- **Census 2000 (5 percent) and ACS five-year samples 2007-2011 and 2017-2021**: IPUMS USA, https://usa.ipums.org, free after registration.
- **PUMA to commuting zone and county to commuting zone crosswalks**: David Dorn's data page, https://www.ddorn.net/data.htm (public).
- **County Business Patterns 1980** by county and industry: US Census Bureau (public).
- **Robot installations by industry**: International Federation of Robotics (sold).
- **China import shock** for 2000-2010 and 2010-2020: to be built from UN Comtrade as in Autor, Dorn and Hanson (2013); not built here.

## Running

Python 3 with numpy, pandas, PyMuPDF and openpyxl. From `improved/`, with the public files in `inputs/`:

    python3 code/run_all.py inputs                 # the occupation step on the public files
    python3 test/make_fake.py /tmp/madeup          # made-up files
    python3 code/run_all.py inputs /tmp/madeup     # the whole chain on the made-up files
    python3 test/run_tests.py /tmp/madeup          # checks and planted errors

The layout of the real input files is at the top of `improved/code/chain.py`; every open choice is a setting in `improved/code/settings.json`.
