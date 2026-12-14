# Oracle Run Guide (Phase 3)

> All data is SYNTHETIC. Written for a beginner. No local Oracle install needed.

## What you will do
Run the numbered scripts in `sql/` in order. Each one has comments explaining what it does.

| Step | Script | What it does | Check it worked |
|---|---|---|---|
| 1 | `01_ddl_create_tables.sql` | Creates empty tables | no errors |
| 2 | `02a_load_reference_data.sql` | Loads sections, subjects, students | 2 + 6 + 60 rows |
| 3 | `02b_load_marks.sql` | Loads 360 marks rows | 360 rows |
| 4 | `02c_load_attendance.sql` | Loads 1,440 attendance rows | 1,440 rows |
| 5 | `02d_load_data_quality_log.sql` | Loads the 41 issues Python found | 41 rows |
| 6 | `03_seed_grade_scale.sql` | Grade scale and rules | 7 grade rows |
| 7 | `04_constraints_indexes.sql` | Adds safety rules | no errors |
| 8 | `05_plsql_grade_procedure.sql` | Creates the PL/SQL grade procedure and **runs it** | 360 results, 2 with grade `AB` |
| 9 | `07_views_for_powerbi.sql` | Creates the views | no errors |
| 10 | `06_queries_analysis.sql` | Analysis queries (run one at a time) | see below |

(Script 07 comes before 06 because the queries use the views.)

## Where to run them
**Option A: Oracle FreeSQL (free, in the browser).** Create a free account at the Oracle FreeSQL website to get your own saved schema. Open a new script, paste a script, and run it as a script (not "run statement"). Run the scripts in the order above.
**Option B: Oracle APEX SQL Workshop** (free workspace at apex.oracle.com), using *SQL Scripts*.
**Option C: your college lab Oracle** with SQL Developer.

I could not test inside these websites from here, so if a button is named differently, look for "Run Script". If the 1,440-line attendance script is too long to paste, split it into two halves and run each.

## Checks that prove it works
Run these queries from `06_queries_analysis.sql` and compare with the expected answers:

| Query | Expected result |
|---|---|
| Q1 | 60, 6, 360, 1440, 360 |
| Q4 | 60 students, 49 passed, pass rate 81.7% |
| Q7 | tied groups at ranks 2, 4, 8, 29, 32 and 38 |
| Q8 | **12** low-attendance students, lowest first |
| Q9 | 2 students at exactly 75.00%, both `OK` |
| Q10 | 6 students with absent marks; two End-Sem absences are grade `AB` |
| Q17 | 0 |

The same numbers come from the Python reference in `tests/expected_results_*.csv`. If Oracle disagrees with Python, **stop and tell me which student and subject**. That is exactly the kind of difference the manual 20-student check is meant to catch.

## Export for Power BI (needed in Phase 4)
Power BI will read CSV files exported from these Oracle views: `VW_FACT_RESULT`, `VW_FACT_ATTENDANCE`, `VW_DIM_STUDENT`, `VW_DIM_SUBJECT`, `VW_DIM_MONTH`, `VW_STUDENT_SUMMARY`, `VW_TOPPERS`, `VW_LOW_ATTENDANCE`, `VW_AT_RISK`, `VW_SUBJECT_PASS_RATE`, `VW_CLASS_KPI`. Run `SELECT * FROM <view>` and use the results grid's export or download option to save CSV into `data/exports/`, one file per view, named like the view in lower case.

## If something goes wrong
- **"table or view does not exist"**: an earlier script did not run. Run `99_drop_all.sql` and start again from step 1.
- **Script 04 fails on a rule**: the loaded data breaks that rule. Read the error, find the row, and tell me.
- **`SET SERVEROUTPUT ON` not accepted**: delete that line. The procedure still works, you only lose the printed summary.
- **Starting over**: `99_drop_all.sql` removes everything this project created.

## What I tested, and what I could not
- **Tested here (local engine, not Oracle):** all scripts parse as Oracle SQL, the loads and the views run on the cleaned data, and the grades, ranks (including ties), attendance status and low-attendance list match the independent Python reference. See `tests/test_sql_logic.py`.
- **Not tested here:** the PL/SQL procedure itself and the constraints in script 04 have never been run on a real Oracle database. Your run in Oracle is the first real test.
