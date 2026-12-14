# Student Performance and Attendance Dashboard
 
College Data Analyst project #12 (HR and Education).
Stack: **Python (Pandas, NumPy, Matplotlib), Oracle SQL and PL/SQL, Microsoft Power BI.**
 
> **All data is SYNTHETIC** (computer-generated). No real students.
 
**Name:** [your name] | **Roll no.:** [your roll number] | **Demo video:** [paste link]
 
## What it does
1. **Python** cleans and merges marks and attendance (`src/clean_and_merge.py`).
2. **Oracle** stores the data; the PL/SQL procedure `calculate_grades` computes grades and results; views feed Power BI (`sql/`).
3. **Power BI** (`powerbi/Student_Dashboard.pbix`) shows pass rate, toppers, grade distribution and low-attendance students, with slicers and drill-down.
 
## Results (60 students, 6 subjects)
Pass rate 81.7% | class average 63.17% | average SGPA 6.54 | attendance 80.78% | 12 low-attendance students | 5 at risk.
 
## Folders
| Folder | Contents |
|---|---|
| `src/` | Python scripts |
| `notebooks/` | Cleaning notebook |
| `sql/` | Tables, loads, PL/SQL procedure, queries, views |
| `data/` | Raw, cleaned and exported CSV files |
| `docs/` | KPIs, ER and star schema, data-quality report, insights, 20-student manual check |
| `tests/` | Tests and test cases |
| `powerbi/` | Dashboard file and screenshots |
 
## How to run
1. `pip install -r requirements.txt`
2. `python src/generate_synthetic_data.py`, then `python src/clean_and_merge.py`
3. In Oracle, run `sql/01` to `sql/05`, then `CALL calculate_grades;`, then `sql/07`.
4. Load the exported view CSVs in Power BI (see `docs/06_powerbi_build_guide.md`).
 
## Checks
- Grades match an independent Python reference (0 differences).
- 20 students (120 subject rows) checked in `docs/manual_verification_20_students.xlsx`.
- 14 automated tests pass (`python -m pytest tests`). Test cases are in `tests/test_cases.md`.
 
## Assumptions
Grade scale, pass mark 40, 75% attendance threshold and semester 3 (2026-2027) were assumed, because the college did not specify them. Details are in `docs/01_problem_statement_and_kpis.md`.
 
