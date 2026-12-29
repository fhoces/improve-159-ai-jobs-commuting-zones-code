# Improvement report: AI and jobs across US commuting zones

| | |
|---|---|
| Study | Artificial Intelligence and Jobs: Evidence from US Commuting Zones |
| Authors | Alessandra Bonfiglioli, Rosario Crinò, Gino Gancia and Ioannis Papadakis, 2024 |
| Version used | The manuscript of February 2024 for the 79th Economic Policy Panel (https://www.economic-policy.org/wp-content/uploads/2024/03/EcPol-2023-213.R1_Proof_hi_Bonfiglioli_et_al.pdf). The article appeared in Economic Policy 40(121), 2025. |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code from the paper, one step run on public files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5 (build and a second check by a separate agent), under the census project's improvement protocol |
| Cost | 7.41 dollars at API list prices: 3.53 for the searches, the code and its checks and 3.88 for the second check and this repository |

## 1. Summary
The authors published no code and no data. This repository adds code, written from the paper, for the whole chain from the source files to the main result (Table 3, column 8: a 2SLS coefficient of -1.594, standard error 0.377). The first step, which turns the O*NET list of software into the 19 occupations used to measure AI adoption, runs on public files. The rest needs files that could not be obtained here. It was tested only on made-up files, so the main number was not computed.

## 2. What the authors published
The paper and its appendices. They print the 54 software titles used (Table C3) and the 19 occupations that result (Table 1), but no code, no data and no list of the data files used. Searched on 28 December 2026: the DataCite index (no package), GitHub (two searches, nothing), Zenodo (a package of another paper by three of the authors, "Robot Imports and Firm-level Outcomes", not this one), openICPSR (the search returned a server error), Harvard Dataverse (the search service was down), a web search (copies of the paper, the CEPR and CESifo working papers, a VoxEU column) and the home page of one author (a link to the VoxEU column). The page of the 2025 article on Oxford Academic refused automated access when the study was scored, so any supplement there was not seen.

## 3. What was improved
The occupation step (folder `code/`, files `paper_lists.py` and `onet_step.py`). The authors start from the 157 software titles that O*NET marks as Hot Technologies. They keep 54 of them with the help of computer scientists, without a stated rule, and print the result. The code reads the 54 titles, the 19 occupations and the 7 education codes of footnote 8 from the paper's PDF. It then applies the two stated filters to the public O*NET and Department of Education files: at least two of the 54 titles in demand, and a link to one of the 7 education programs. It reports which occupations pass and how many.

The commuting-zone chain (folder `code/`, file `chain.py`). It goes from census person records to employment in the 19 occupations by commuting zone, the AI adoption measure of equation 12, the shift-share instrument of equation 14 with 1980 industry shares, the change in the employment-to-population ratio, the controls of the Table 3 note, and the weighted 2SLS with Census division and decade effects and errors clustered by state. Every open choice is a named setting in `code/settings.json`.

## 4. How it was checked
The occupation step was run on O*NET releases 27.2, 27.3 and 28.0 (the paper does not name its release). Each gives 157 Hot Technology titles, as the paper says. 53 of the 54 titles of Table C3 are found. The one not found is printed as "Amazon Simple Storage Service S4"; no title of that name appears in the three releases. Counting occupations as 6-digit SOC codes, as frozen before the run, gives 59 occupations with at least one title in demand and 45 with at least two, against 82 and 61 in the paper. Those are misses. A diagnostic written after the miss counts O*NET's finer 8-digit occupation codes instead: it gives 82, 61 and 21 dropped, the paper's three numbers. Both readings end in the same place. All 19 occupations of Table 1 pass both stated filters. Four more pass them and are not in Table 1: Computer and Information Systems Managers, Information Security Analysts, Actuaries, and Computer Science Teachers, Postsecondary. The paper applies a further screen, to "non administrative, supportive or educational roles", and states no rule for it. It is not coded: the four occupations are listed.

The commuting-zone chain was checked on made-up files built for the purpose (`test/make_fake.py`). They have the column names and layout of the real files and the paper's sizes (722 zones, 49 states with DC, 9 divisions, 188 industries, two decades, 1,444 rows), with a slope set in advance at -1.6. Some pairs of small zones share one census area, split by its allocation factor; some zones cross a state line; some persons at work live in institutional group quarters. The AI adoption measure, the instrument, the outcome, the weights and the state of each zone equal the design in every zone and decade. Two controls were recomputed by separate code and agree. The 2SLS slope, its clustered standard error and the first-stage F equal a separate closed-form computation that clusters by the design's state. The estimate is -1.691 (s.e. 0.082) against the set -1.6, while plain least squares is biased by the made-up confounder (-1.148). Twelve planted errors are each caught: no person weights, the wrong denominator in equation 12, a merge of areas without their state, industry shares divided by the national total, unpaid family workers counted as employed, no regression weights, clusters by zone instead of state, the state of a zone taken from its smallest county, instrument shares from 2000 instead of 1980, industry cells without a group kept in the 1980 totals, the allocation factor ignored, and persons in institutional group quarters counted as employed. Weights from 2000 population in both decades are a possible reading of the paper's "initial-period share", not an error: they are reported apart. A run from a clean copy gave identical files.

A second check by another agent wrote its own code for the occupation counts and the commuting-zone chain from the frozen note and the paper, before reading this code. It found the same counts (59 and 45 at 6 digits, 82, 61 and 21 at 8 digits) and the same slope on the made-up files to the third decimal (-1.6912, s.e. 0.0819). The only difference was the routine share, where the two codes treat the occupation on the tercile boundary differently. The first made-up files had regularities that hid three kinds of error: every area lay in one zone with a factor of 1, no zone crossed a state line, and no one in institutional group quarters was at work. The check added these cases, its own planted errors, and a test of the state of each zone. It also made the setting that keeps industry cells without a group work, which had no effect before. On the first made-up files the slope was -1.565 (s.e. 0.076). The main number was not computed before or after.

## 5. What it does not do
It does not compute the main number or any number of Table 3. The code never ran on the authors' data or on the real census files. It does not rebuild the robot exposure or the China import shock: they enter as inputs. It does not reproduce the step from 157 to 54 software titles or the role screen, which have no stated rule; it reads their printed results.

## 6. Choices the paper does not state
Each is a setting in `code/settings.json`, listed with its place in the paper in `out/choices.tsv`. The ones that may matter most: the O*NET release; whether occupations are counted at 6 or 8 digits; how census occupation codes of 2000 and 2010 are mapped to the 2018 codes (the paper cites the Bureau of Labor Statistics tables, but not the mapping); how the 1980 County Business Patterns industries are grouped into the 188 industries; whether "employed over the previous year" means employed at the survey (the default) or worked last year (closer to the words, and to Autor and Dorn (2013), which the paper cites there); the year of the initial characteristics; the state of a zone that spans states, used for clustering (the state of its county with the most 1980 employment); the occupation on the boundary of the routine tercile; zones with no manufacturing, whose manufacturing shares are set to 0.

## 7. How to get the data
- O*NET Technology Skills and Occupation Data, releases 27.2, 27.3 and 28.0: free from the O*NET Resource Center. Used here.
- CIP 2020 to SOC 2018 crosswalk: free from the National Center for Education Statistics. Used here.
- Census 2000 (5 percent) and ACS five-year samples 2007-2011 and 2017-2021: IPUMS USA, free with registration. Not obtained here.
- PUMA to commuting zone and county to commuting zone crosswalks: David Dorn's data page, free. Not obtained here.
- County Business Patterns 1980 by county and industry: public. Not obtained here.
- Robot installations by industry: International Federation of Robotics, sold. Not obtained here.
- China import shock for 2000-2010 and 2010-2020: built from UN Comtrade as in Autor, Dorn and Hanson (2013). Not built here.
The repository holds no data. The code reads the paper's PDF (from its public address above, saved as `inputs/paper_feb2024.pdf`) to take the printed lists of Table 1, Table C3 and footnote 8; they are not typed in the code.

## 8. How to run it
Python 3.11 with numpy 1.26, pandas 2.2, PyMuPDF 1.27 and openpyxl 3.1. From the folder `improved/`, with the public files in `inputs/` under the names of `inputs/SOURCES.tsv` (the O*NET files in `inputs/onet/`):
- `python3 code/run_all.py inputs` runs the occupation step on the public files and writes `out/run_all.txt` and `out/onet_<release>.tsv`.
- `python3 test/make_fake.py <folder>` writes the made-up files, then `python3 code/run_all.py inputs <folder>` runs the whole chain on them.
- `python3 test/run_tests.py <folder>` runs the checks and the planted errors; it needs only the made-up files.
- With the real files laid out as described at the top of `code/chain.py`, `python3 code/run_all.py inputs <folder>` runs the chain to the 2SLS of Table 3, column 8.

## 9. Files
`code/` holds the occupation step, the commuting-zone chain and `settings.json`, with every open choice. `test/` holds the generator of made-up files and the tests. `out/` holds the occupation lists by O*NET release, `run_all.txt`, `checks.txt`, `tests.txt`, `choices.tsv` (every choice with its place in the paper) and `diagnostics_a.txt` (the count at 8 digits, found after the miss). `inputs/SOURCES.tsv` lists each public input with its address, date and checksum.
