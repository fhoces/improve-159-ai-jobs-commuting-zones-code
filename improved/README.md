# Code written from the paper: AI and jobs across US commuting zones

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md). The commands are in its section 8.

- `code/paper_lists.py`: reads Table 1, Table C3 and the education codes of footnote 8 from the paper's PDF.
- `code/onet_step.py`: from the O*NET Hot Technologies to the occupations that pass the two stated filters, by release.
- `code/diagnostics_a.py`: the counts at O*NET's 8-digit codes, written after the miss at 6 digits.
- `code/chain.py`: person records to commuting zones, equations 12 to 14, the controls and the weighted 2SLS clustered by state.
- `code/run_all.py`: runs both parts. `code/settings.json`: every open choice, with its page.
- `test/make_fake.py`, `test/run_tests.py`: made-up files with a known slope, the checks and the planted errors.
