# Data-Quality Report

> **All data in this project is SYNTHETIC** (computer-generated, not real students).
> Generated automatically by `src/data_quality_checks.py` on 12 Dec 2026.

## 1. Summary

| Item | Raw files | After cleaning |
|---|---|---|
| Marks rows | 364 | 360 |
| Attendance rows | 1444 | 1440 |
| Students | - | 60 |
| Problems found and logged | - | 41 |
| Validation checks passed | - | 19 of 19 |

Every problem was either **fixed by a documented rule** (for example trimming spaces) or fixed only from a teacher-confirmed value in `data/raw/corrections.csv`. **No value was guessed, and no blank mark was silently turned into 0.**

## 2. Problems found, by type

![Problems by type](images/dq_issues_by_type.png)

| table | issue_type | count |
|---|---|---|
| attendance | ATTENDED_GT_HELD | 3 |
| attendance | DUPLICATE_ROW | 2 |
| attendance | MONTH_FORMAT | 10 |
| attendance | ORPHAN_STUDENT | 2 |
| marks | ABSENT_FORMAT | 2 |
| marks | DUPLICATE_ROW | 3 |
| marks | MISSING_VALUE | 3 |
| marks | NAME_FORMAT | 6 |
| marks | OUT_OF_RANGE | 2 |
| marks | STUDENT_ID_FORMAT | 3 |
| marks | SUBJECT_CODE_FORMAT | 4 |
| marks | UNKNOWN_SUBJECT | 1 |

## 3. What each problem type means and how it was handled

| Issue type | Plain-language meaning | Handling |
|---|---|---|
| DUPLICATE_ROW | The same row appears twice | Extra copy removed |
| NAME_FORMAT | Name in capitals or with extra spaces | Single spaces, Title Case |
| STUDENT_ID_FORMAT / SUBJECT_CODE_FORMAT | Lower case or stray spaces in an ID or code | Trimmed, UPPER CASE |
| ABSENT_FORMAT | Absent written as `ab` or `Absent` | Standardised to `AB`, stored as empty marks + flag `Y` |
| MISSING_VALUE | A mark cell is blank (and not marked absent) | Filled only from `corrections.csv` |
| OUT_OF_RANGE | A mark above the maximum (typing error) | Filled only from `corrections.csv` |
| UNKNOWN_SUBJECT | Subject code that does not exist | Row removed |
| MONTH_FORMAT | Month written as `01/09/2026` or `Sep-2026` | Converted to `YYYY-MM-01` |
| ATTENDED_GT_HELD | Attended more classes than were held | Fixed only from `corrections.csv` |
| ORPHAN_STUDENT | Attendance for a student not in the marks sheet | Row removed |

## 4. Validation checks on the cleaned data

| Check | Result | Detail |
|---|---|---|
| Student count | PASS | 60 students (expected 60) |
| Marks rows = students x subjects | PASS | 360 rows |
| Attendance rows = students x subjects x 4 months | PASS | 1440 rows |
| No duplicate (student, subject) in marks | PASS | unique keys |
| No duplicate (student, subject, month) in attendance | PASS | unique keys |
| Every student has all subjects | PASS | 6 rows per student |
| Marks students exist in student list | PASS | referential integrity |
| Attendance students exist in student list | PASS | referential integrity |
| Subject codes valid | PASS | all codes in subjects.csv |
| assignment_marks within 0..20 | PASS | min 5, max 20 |
| assignment_marks: empty only when absent | PASS | 1 absent entries |
| midterm_marks within 0..30 | PASS | min 5, max 30 |
| midterm_marks: empty only when absent | PASS | 3 absent entries |
| endsem_marks within 0..50 | PASS | min 9, max 50 |
| endsem_marks: empty only when absent | PASS | 2 absent entries |
| Attended <= held | PASS | no impossible rows |
| Attendance needs no manual review | PASS | 0 rows flagged |
| Merge kept every marks row | PASS | 360 merged rows, none without attendance |
| Student names consistent | PASS | one name per ID |

## 5. Coverage of the required test cases

| Test case | What is in the data | Result |
|---|---|---|
| Absent marks | 6 students with an absence; 2 End-Sem absences | covered |
| Attendance below 75% | 12 students (3 below 60%) | covered |
| Boundary: exactly 75.00% | 2 students (treated as OK) | covered |
| Tied ranks | 6 tied groups - rank 2: S016, S024; rank 4: S022, S059; rank 8: S046, S048; rank 29: S020, S058; rank 32: S017, S050; rank 38: S008, S010, S025 | covered |
| Boundary subject totals | 39: 4, 40: 4, 50: 4, 80: 4, 90: 2 (total: how many subject results) | covered |

Reference pass rate (all subjects passed): **81.7%**. This is only a cross-check; the official grades come from the Oracle PL/SQL procedure (Phase 3).

## 6. Full issue list

The complete list is in `data/cleaned/data_quality_log.csv`.

| issue_id | table | issue_type | student_id | subject_code | month | detail |
|---|---|---|---|---|---|---|
| DQ001 | marks | DUPLICATE_ROW | S033 | CS203 |  | Exact duplicate row |
| DQ002 | marks | DUPLICATE_ROW | S057 | CS204 |  | Exact duplicate row |
| DQ003 | marks | DUPLICATE_ROW | S034 | HS201 |  | Exact duplicate row |
| DQ004 | marks | NAME_FORMAT | S010 | HS201 |  | 'PRIYA PATEL' -> 'Priya Patel' |
| DQ005 | marks | STUDENT_ID_FORMAT | S014 | CS201 |  | 'S014 ' -> 'S014' |
| DQ006 | marks | ABSENT_FORMAT | S014 | CS203 |  | Absent written as 'ab' |
| DQ007 | marks | NAME_FORMAT | S019 | MA201 |  | 'reyansh das' -> 'Reyansh Das' |
| DQ008 | marks | NAME_FORMAT | S021 | CS203 |  | 'reyansh reddy' -> 'Reyansh Reddy' |
| DQ009 | marks | SUBJECT_CODE_FORMAT | S025 | CS202 |  | 'cs202' -> 'CS202' |
| DQ010 | marks | NAME_FORMAT | S026 | CS202 |  | 'MYRA BOSE' -> 'Myra Bose' |
| DQ011 | marks | SUBJECT_CODE_FORMAT | S028 | CS202 |  | ' CS202' -> 'CS202' |
| DQ012 | marks | NAME_FORMAT | S035 | CS202 |  | '  Dhruv Malhotra  ' -> 'Dhruv Malhotra' |
| DQ013 | marks | ABSENT_FORMAT | S040 | CS204 |  | Absent written as 'Absent' |
| DQ014 | marks | SUBJECT_CODE_FORMAT | S042 | HS201 |  | 'hs201' -> 'HS201' |
| DQ015 | marks | NAME_FORMAT | S044 | CS201 |  | 'Aditya   Malhotra' -> 'Aditya Malhotra' |
| DQ016 | marks | SUBJECT_CODE_FORMAT | S045 | CS201 |  | 'CS201 ' -> 'CS201' |
| DQ017 | marks | STUDENT_ID_FORMAT | S050 | CS204 |  | ' s050' -> 'S050' |
| DQ018 | marks | STUDENT_ID_FORMAT | S054 | MA201 |  | 's054' -> 'S054' |
| DQ019 | marks | UNKNOWN_SUBJECT | S040 | XX999 |  | Subject code not in subjects.csv |
| DQ020 | marks | MISSING_VALUE | S032 | CS201 |  | Mark cell is blank and not marked absent |
| DQ021 | marks | OUT_OF_RANGE | S031 | MA201 |  | Mark 30 is outside 0 to 20 |
| DQ022 | marks | MISSING_VALUE | S051 | CS204 |  | Mark cell is blank and not marked absent |
| DQ023 | marks | MISSING_VALUE | S044 | CS204 |  | Mark cell is blank and not marked absent |
| DQ024 | marks | OUT_OF_RANGE | S008 | CS204 |  | Mark 55 is outside 0 to 50 |
| DQ025 | attendance | DUPLICATE_ROW | S006 | MA201 | 2026-08-01 | Exact duplicate row |
| DQ026 | attendance | DUPLICATE_ROW | S040 | CS201 | 2026-09-01 | Exact duplicate row |
| DQ027 | attendance | MONTH_FORMAT | S003 | CS201 | 2026-09-01 | Month '01/09/2026' -> '2026-09-01' |
| DQ028 | attendance | MONTH_FORMAT | S005 | HS201 | 2026-08-01 | Month 'Aug-2026' -> '2026-08-01' |
| DQ029 | attendance | MONTH_FORMAT | S009 | CS203 | 2026-11-01 | Month '01/11/2026' -> '2026-11-01' |
| DQ030 | attendance | MONTH_FORMAT | S015 | HS201 | 2026-08-01 | Month 'Aug-2026' -> '2026-08-01' |
| DQ031 | attendance | MONTH_FORMAT | S017 | MA201 | 2026-10-01 | Month 'Oct-2026' -> '2026-10-01' |
| DQ032 | attendance | MONTH_FORMAT | S021 | CS203 | 2026-11-01 | Month '01/11/2026' -> '2026-11-01' |
| DQ033 | attendance | MONTH_FORMAT | S028 | HS201 | 2026-08-01 | Month '01/08/2026' -> '2026-08-01' |
| DQ034 | attendance | MONTH_FORMAT | S032 | HS201 | 2026-10-01 | Month '01/10/2026' -> '2026-10-01' |
| DQ035 | attendance | MONTH_FORMAT | S036 | CS204 | 2026-09-01 | Month 'Sep-2026' -> '2026-09-01' |
| DQ036 | attendance | MONTH_FORMAT | S051 | CS202 | 2026-08-01 | Month 'Aug-2026' -> '2026-08-01' |
| DQ037 | attendance | ORPHAN_STUDENT | S999 | CS201 | 2026-08-01 | Student not present in the marks sheet |
| DQ038 | attendance | ORPHAN_STUDENT | S998 | CS202 | 2026-09-01 | Student not present in the marks sheet |
| DQ039 | attendance | ATTENDED_GT_HELD | S002 | CS202 | 2026-10-01 | Attended 18 but only 16 classes held |
| DQ040 | attendance | ATTENDED_GT_HELD | S022 | CS204 | 2026-10-01 | Attended 14 but only 12 classes held |
| DQ041 | attendance | ATTENDED_GT_HELD | S055 | MA201 | 2026-10-01 | Attended 14 but only 12 classes held |
