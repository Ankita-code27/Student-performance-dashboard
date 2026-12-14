## Name:Ankita Kumari Gupta

## Roll no: 2500320100211

## Class: CSE-12

# Student Performance and Attendance Dashboard

College Data Analyst project #12 (HR and Education). Stack: **Python (Pandas, NumPy, Matplotlib), Oracle SQL and PL/SQL, Microsoft Power BI.**

> **All data is SYNTHETIC** (computer-generated). No real students.

## What it does

1. **Python** cleans and merges raw marks and attendance (`src/clean_and_merge.py`, `notebooks/01_cleaning_and_merging.ipynb`).
2. **Oracle** stores data, the PL/SQL procedure `calculate_grades` computes grades and results, and views feed Power BI (`sql/`).
3. **Power BI** dashboard (`powerbi/Student_Dashboard.pbix`) shows pass rate, toppers, grade distribution, low-attendance students, with slicers.

## Results (60 students, 6 subjects)

Pass rate 81.7% | class average 63.17% | average SGPA 6.54 | attendance 80.78% | 12 low-attendance students | 5 at risk.

## Folder map

| Folder       | Contents                                                                                                                       |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| `src/`       | Python scripts (data generation, cleaning, checks, SQL generator, verification sheet)                                          |
| `notebooks/` | Cleaning notebook                                                                                                              |
| `sql/`       | 01 DDL, 02 loads, 03 grade scale, 04 constraints, 05 PL/SQL, 06 queries, 07 views, 99 drop                                     |
| `data/`      | raw, cleaned, exports (CSV used by Power BI)                                                                                   |
| `docs/`      | Problem statement and KPIs, ER/star schema, data-quality report, insights, Oracle and Power BI guides, 20-student manual check |
| `tests/`     | Python tests, SQL logic test, test cases                                                                                       |
| `powerbi/`   | `.pbix` and screenshots                                                                                                        |
| `demo/`      | Demo video link                                                                                                                |

## How to run

1. `pip install -r requirements.txt`
2. `python src/generate_synthetic_data.py` then `python src/clean_and_merge.py`
3. `python src/data_quality_checks.py` (writes the data-quality report)
4. Oracle (e.g. Oracle FreeSQL): run `sql/01` to `sql/05` and the generated `02a`-`02d` loads, run `CALL calculate_grades;`, then `sql/07`. See `docs/05_oracle_run_guide.md`.
5. Export the views to CSV and load them in Power BI (`docs/06_powerbi_build_guide.md`).
6. Tests: `python -m pytest tests`

## Verification

Oracle results match an independent Python reference (0 differences), and 20 students (120 subject rows) are checked in `docs/manual_verification_20_students.xlsx`. Test cases: `tests/test_cases.md`.

## Assumptions

Grade scale, pass mark 40, 75% attendance threshold and semester 3 (2026-2027) were assumed because the college did not specify them. See `docs/01_problem_statement_and_kpis.md`.
