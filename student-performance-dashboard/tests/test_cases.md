# Test Cases (SYNTHETIC data)
| # | Case | Planted data | Expected | Result |
|---|---|---|---|---|
| 1 | Absent in End-Sem | S003 CS201, S014 CS203 | Grade AB, 0 points, FAIL | Pass (Oracle and Excel check) |
| 2 | Absent in Midterm/Assignment | 4 more students (S040, S042, S051, S053 among the 6 absence cases) | Marks counted as 0, student still graded; stored NULL + flag Y | Pass |
| 3 | Blank mark not marked absent | Injected blanks | Not turned into 0; fixed from corrections.csv or flagged in data_quality_log | Pass |
| 4 | Attendance below 75% | 12 students | Listed in vw_low_attendance (12 rows) | Pass |
| 5 | Exactly 75.00% | S043, S060 | Status OK, not flagged low | Pass |
| 6 | Critical (<60%) | S035, S044, S055 | Status Critical | Pass |
| 7 | Tied ranks | Totals 558, 521, 496, 339 | Shared rank, next rank skipped (1,2,2,4,4,6,7,8,8,10) | Pass |
| 8 | Boundary totals | 39, 40, 50, 80, 90 | F, C, B, A+, O | Pass |
| 9 | Grades vs manual calculation | 20 students, 120 subject rows | All match | 120/120 and 20/20 in docs/manual_verification_20_students.xlsx |
| 10 | Python tests | tests/test_cleaning.py | 9 pass | Pass |
| 11 | SQL logic cross-check | tests/test_sql_logic.py (DuckDB) | 5 pass | Pass |
| 12 | Oracle vs Python reference | 360 subject rows, 60 students | 0 differences | Pass |
