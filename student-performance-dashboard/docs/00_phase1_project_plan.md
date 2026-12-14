# Project 12: Student Performance and Attendance Dashboard
## Phase 1: Project Plan, Design and Setup Guide

Domain: HR and Education | Stack: Python (Pandas, NumPy, Matplotlib), Oracle SQL and PL/SQL, Microsoft Power BI

> All student data in this project is **SYNTHETIC** (computer-generated, not real people). Every data file will say so.

---

## 0. The Big Picture (in simple words)

Think of the project as a factory line:

```
[1] Python makes/cleans data  ->  [2] Oracle stores it and calculates grades  ->  [3] Power BI shows it
    (marks + attendance merged)       (tables, PL/SQL procedure, views)               (dashboard)
```

- **Python** = your kitchen: it cleans and merges raw ingredients.
- **Oracle SQL / PL/SQL** = your storeroom plus a calculator: it keeps data safely and a stored program (a *procedure*) works out grades.
- **Power BI** = the shop window: charts, slicers and tables that a teacher can click.

---

## 1. Professional Project Plan

### 1.1 Phases and timeline

No deadline was given, so the plan uses relative days (about 3 weeks at 1-2 hours per day). Tell me your submission date and I will compress it.

| Phase | What happens | Output | Est. time |
|---|---|---|---|
| 1 | Planning and design (this document) | Plan, KPIs, schema, folder structure | 1-2 days |
| 2 | Synthetic dataset and Python cleaning/merging | Raw CSVs, cleaning notebook, merged clean file | 3-4 days |
| 3 | Oracle: DDL, load, PL/SQL grade procedure, queries, views | `.sql` scripts | 4-5 days |
| 4 | Power BI dashboard | `.pbix` with slicers and drill-down | 4-5 days |
| 5 | Verification (20 students by hand), data-quality report, insights | Verification sheet, DQ report, insights | 2-3 days |
| 6 | README, GitHub, demo video | Final polish | 2 days |

I will not start Phase 2 until you approve.

### 1.2 Mapping to college requirements

| College requirement | Where it is delivered |
|---|---|
| Python merging of marks and attendance | Phase 2, `notebooks/01_cleaning_and_merging.ipynb` + `src/` script |
| PL/SQL grade calculation procedure | Phase 3, `sql/05_plsql_grade_procedure.sql` |
| Power BI class results dashboard | Phase 4, `powerbi/Student_Dashboard.pbix` |
| Manual check of 20 students | Phase 5, `docs/manual_verification_20_students.xlsx` |
| Test cases: absent, low attendance, ties | Deliberately planted in the synthetic data (Section 4.5) |
| Python charts do NOT replace Power BI | Matplotlib is used only for data-quality/exploration charts, never for the dashboard |

### 1.3 Risks and how to handle them

| Risk | Plan |
|---|---|
| Power BI Desktop runs only on Windows | Confirm you have a Windows machine or college lab access |
| Oracle install is heavy | Use free Oracle Database XE; backup plan: college lab Oracle |
| Power BI cannot connect to Oracle | Fallback: export Oracle views to CSV and load those (still Oracle-driven) |
| Grades do not match manual check | Rules are fixed in writing now (Section 4) so there is no confusion later |

---

## 2. Problem Statement

A college department keeps student **marks** and **attendance** in separate places. Because of this:

1. Teachers spend time combining them by hand, which leads to mistakes.
2. Grades and ranks are calculated inconsistently.
3. Students with low attendance are noticed late.
4. There is no single view of class performance (pass rate, toppers, weak subjects).

**Goal:** Build an end-to-end pipeline that merges marks and attendance with Python, stores and grades them in Oracle using PL/SQL, and presents a clickable Power BI dashboard showing class results, pass rate, toppers and low-attendance students.

**Who uses it:** Class teachers, HODs and academic coordinators.

**Questions the dashboard must answer:**
- How many students passed? What is the pass rate?
- Who are the toppers?
- Which students have attendance below the threshold?
- Which subjects are weakest?
- Does low attendance go with low marks?

---

## 3. KPIs and Formulas

*KPI = Key Performance Indicator, a number that tells you how well something is going.*

| # | KPI | Formula | Beginner explanation |
|---|---|---|---|
| K1 | Subject total | Assignment + Midterm + End-Sem (out of 100) | A student's marks in one subject |
| K2 | Overall percentage | (Sum of all subject totals / Sum of all subject maximums) x 100 | Marks scored out of marks possible |
| K3 | Grade and grade point | Looked up from the grade scale (Section 4.2) | Letter plus a number for each subject |
| K4 | SGPA | Sum(grade point x credits) / Sum(credits) | A credit-weighted average (bigger subjects count more) |
| K5 | Pass rate % | Students passing ALL subjects / Total students x 100 | Share of the class that cleared everything |
| K6 | Subject pass rate % | Students passing that subject / Students in that subject x 100 | Which subjects are hard |
| K7 | Class average % | Average of all students' overall percentage | Typical performance |
| K8 | Overall attendance % | Total classes attended / Total classes held x 100 | Uses totals, NOT the average of percentages (that would be wrong) |
| K9 | Low-attendance count | Number of students with K8 < 75% | Students at risk |
| K10 | Absent count | Number of "absent" entries in assessments | Missed exams |
| K11 | Rank | Rank by overall percentage among passing students | Position in class |
| K12 | At-risk students | Students with attendance < 75% AND at least one failed subject | Needs urgent attention |
| K13 | Grade distribution | Count of students per grade | Shape of the results |

---

## 4. Calculation Rules (fixed once, used everywhere)

> These are my **assumptions** based on a typical Indian B.Tech pattern. **Please check them against your college's rules** and tell me what to change. Changing them later is costly, so I want to settle them now.

### 4.1 Marks structure (per subject, out of 100)

| Component | Max marks |
|---|---|
| Assignment / Quiz | 20 |
| Midterm | 30 |
| End-Semester | 50 |
| **Total** | **100** |

### 4.2 Grade scale (applied to subject total)

| Total marks | Grade | Grade point | Result |
|---|---|---|---|
| 90-100 | O | 10 | Pass |
| 80-89 | A+ | 9 | Pass |
| 70-79 | A | 8 | Pass |
| 60-69 | B+ | 7 | Pass |
| 50-59 | B | 6 | Pass |
| 40-49 | C | 5 | Pass |
| Below 40 | F | 0 | Fail |
| Absent in End-Sem | AB | 0 | Fail |

- Pass mark per subject: **40 out of 100**.
- Marks are whole numbers or one decimal place. Boundaries are inclusive (exactly 80 = A+). The grade scale will live in an Oracle table (`GRADE_SCALE`), so the PL/SQL procedure reads it instead of hard-coding it.

### 4.3 Absent marks rule

| Situation | How stored | How treated |
|---|---|---|
| Absent in Assignment or Midterm | Marks = NULL, `is_absent = 'Y'` | Counts as **0 marks**; student is still graded; flagged |
| Absent in End-Sem | Marks = NULL, `is_absent = 'Y'` | Grade = **AB**, subject = **Fail**, grade point 0 |
| Missing/blank in the raw file (not marked absent) | Data-quality issue | Reported in the DQ report; never silently turned into 0 |

> Why NULL and not 0? NULL means "no value". A true zero is a real score. Keeping them apart lets us count absentees correctly.

### 4.4 Attendance rules

- Stored **per student, per subject, per month**: classes held and classes attended.
- Threshold: **75%** (standard in many colleges; confirm with yours).
- Bands:

| Attendance % | Status |
|---|---|
| 75% and above | OK |
| 60% to below 75% | Low |
| Below 60% | Critical |

- Attendance does **not** change marks or grades. It creates a separate **eligibility flag** (shown on the dashboard and in the low-attendance list).
- Attended must never exceed held (invalid rows go to the DQ report).

### 4.5 Ranking rules

- Rank is calculated on **overall percentage (K2)**, highest first.
- Only students who **pass all subjects** are ranked. Others get no rank.
- **Ties:** equal percentages share the same rank, and the next rank is skipped (marks 90, 85, 85, 80 give ranks 1, 2, 2, 4). In Oracle this is the `RANK()` function. `DENSE_RANK()` (1, 2, 2, 3) is shown as a comparison in the queries.
- No arbitrary tie-breaker: a tie is a tie.

### 4.6 Planned test cases (built into the synthetic data)

| Test case | How it is planted |
|---|---|
| Absent marks | ~6 students with absences (some Midterm, 2-3 in End-Sem) |
| Attendance below threshold | ~8 students below 75%, 2-3 below 60%, 1-2 exactly at 75.00% (boundary test) |
| Tied ranks | At least two pairs of students with identical overall percentage |
| Boundary marks | Totals of exactly 40, 50, 80, 90 |
| Messy data for the DQ report | A few duplicates, blank cells, wrong-case names, marks above the maximum (removed/fixed in Python) |

### 4.7 Worked example (so you can see the rules in action)

*Synthetic student: Subject "Data Structures", Assignment 18/20, Midterm 24/30, End-Sem 41/50.*
Total = 18 + 24 + 41 = **83**, which falls in 80-89, so grade **A+**, grade point **9**.

*Absent example: Assignment 15, Midterm AB, End-Sem 38.* Total = 15 + 0 + 38 = 53, so grade **B**, pass, flagged "absent in Midterm".

---

## 5. Dataset Structure

### 5.1 Size (all SYNTHETIC)

- **60 students**, 2 sections (A and B), 1 semester
- **6 subjects**
- Marks rows: 60 x 6 = 360
- Attendance rows: 60 x 6 x 4 months = 1,440

Small enough to check by hand, big enough for good charts.

### 5.2 Raw files (what Python receives)

**`raw_marks.csv`** (one row per student per subject)

| Column | Meaning | Example |
|---|---|---|
| student_id | Unique ID | S001 |
| student_name | Synthetic name | (generated) |
| section | A or B | A |
| subject_code | Subject ID | CS201 |
| assignment_marks | Out of 20, or "AB" | 18 |
| midterm_marks | Out of 30, or "AB" | 24 |
| endsem_marks | Out of 50, or "AB" | 41 |

**`raw_attendance.csv`** (one row per student per subject per month)

| Column | Meaning | Example |
|---|---|---|
| student_id | Unique ID | S001 |
| subject_code | Subject ID | CS201 |
| month | First day of month | 2026-08-01 |
| classes_held | Classes conducted | 20 |
| classes_attended | Classes the student attended | 17 |

**`subjects.csv`**: subject_code, subject_name, credits, max marks.

### 5.3 Python merge output

`marks_attendance_clean.csv`: one row per student per subject, with marks columns plus total attended, total held and attendance %. The merge is done on `student_id` + `subject_code` (this is a *join*, like VLOOKUP in Excel but safer).

---

## 6. Database Design

### 6.1 ER diagram for Oracle (the storage design)

*ER = Entity-Relationship: boxes are "things" (tables), lines show how they connect. PK = primary key (unique ID), FK = foreign key (a link to another table's ID).*

```
 CLASS_SECTION                STUDENT                      SUBJECT
 -------------                -------                      -------
 PK section_id   1 ----- N    PK student_id     N     N    PK subject_code
    section_name              FK section_id          |        subject_name
    semester                     student_name        |        credits
                                                     |        max_marks
                                   | 1               |
                  +----------------+-----------------+
                  | N                                N |
              MARKS                              ATTENDANCE
              -----                              ----------
              PK mark_id                         PK att_id
              FK student_id                      FK student_id
              FK subject_code                    FK subject_code
                 assignment_marks                   att_month
                 midterm_marks                      classes_held
                 endsem_marks                       classes_attended
                 absent flags (Y/N)

 GRADE_SCALE (lookup)                 SUBJECT_RESULT (filled by PL/SQL procedure)
 --------------------                 -------------------------------------------
 min_marks, max_marks,                student_id, subject_code, total_marks,
 grade, grade_point                   grade, grade_point, result (PASS/FAIL)
```

Plus a `DATA_QUALITY_LOG` table (optional) recording rejected rows.

### 6.2 Star schema for Power BI (the reporting design)

*A star schema has one central "fact" table (numbers/events) surrounded by "dimension" tables (descriptions). Power BI works best with this shape.*

```
                 DIM_STUDENT                DIM_SUBJECT
                 (student, section)         (subject, credits)
                        \                      /
                         \                    /
 DIM_MONTH ------------ FACT_ATTENDANCE   FACT_RESULT --------- (grade scale info)
 (month, year)          (held, attended)  (marks, grade, pass)
                              \                |
                               +---- DIM_STUDENT / DIM_SUBJECT (shared)
```

| Table | Type | Grain (one row =) |
|---|---|---|
| FACT_RESULT | Fact | One student in one subject |
| FACT_ATTENDANCE | Fact | One student, one subject, one month |
| DIM_STUDENT | Dimension | One student |
| DIM_SUBJECT | Dimension | One subject |
| DIM_MONTH | Dimension | One month |
| VW_STUDENT_SUMMARY | View | One student: overall %, SGPA, rank, attendance %, flags |

Oracle **views** (saved queries) will feed these tables into Power BI. The ER design is for storing data safely; the star schema is for reporting. Both are delivered for the ER/star-schema deliverable.

### 6.3 Dashboard plan (preview for Phase 4)

| Page | Contents |
|---|---|
| 1. Class Overview | KPI cards (pass rate, class average, low-attendance count, absent count), grade distribution |
| 2. Toppers | Top 10 table with ranks (ties visible), subject-wise toppers |
| 3. Attendance | Low-attendance student list, attendance bands, monthly trend |
| 4. Student Drill-down | Pick a student to see subject marks, grades, attendance |

- **Slicers** (clickable filters): Section, Subject, Grade, Attendance Status, Month.
- **Drill-down:** Class, then Section, then Student, and Subject, then Component marks.

---

## 7. VS Code Folder Structure

```
student-performance-dashboard/
|-- README.md
|-- .gitignore
|-- requirements.txt
|-- LICENSE
|
|-- data/
|   |-- raw/                      # synthetic raw CSVs (marked SYNTHETIC)
|   |   |-- raw_marks.csv
|   |   |-- raw_attendance.csv
|   |   `-- subjects.csv
|   |-- cleaned/                  # Python output
|   |   `-- marks_attendance_clean.csv
|   `-- exports/                  # Oracle view exports (Power BI fallback)
|
|-- notebooks/
|   `-- 01_cleaning_and_merging.ipynb
|
|-- src/                          # Python scripts
|   |-- generate_synthetic_data.py
|   |-- clean_and_merge.py
|   `-- data_quality_checks.py
|
|-- sql/                          # Oracle scripts, run in numbered order
|   |-- 01_ddl_create_tables.sql
|   |-- 02_load_data.sql
|   |-- 03_seed_grade_scale.sql
|   |-- 04_constraints_indexes.sql
|   |-- 05_plsql_grade_procedure.sql
|   |-- 06_queries_analysis.sql
|   |-- 07_views_for_powerbi.sql
|   `-- 99_drop_all.sql
|
|-- powerbi/
|   |-- Student_Dashboard.pbix
|   `-- screenshots/
|
|-- docs/
|   |-- 01_problem_statement_and_kpis.md
|   |-- 02_er_diagram_and_star_schema.md    # (+ .png diagram images)
|   |-- 03_data_quality_report.md
|   |-- 04_insights_summary.md
|   |-- manual_verification_20_students.xlsx
|   `-- images/
|
|-- tests/
|   `-- test_cases.md             # absent, low attendance, ties
|
`-- demo/
    `-- demo_video_link.md        # video itself on YouTube/Drive; link here
```

Why this layout: each deliverable has an obvious home, SQL files are numbered so anyone can run them in order, and raw data is never overwritten (cleaned data goes to a different folder).

---

## 8. Software and Dependencies

### 8.1 Software to install

| Software | Purpose | Notes |
|---|---|---|
| Python 3.11 or newer | Cleaning/merging | python.org |
| VS Code | Editor | Extensions: Python, Jupyter, Oracle SQL Developer Extension (optional) |
| Oracle Database XE (free) | Database | Free edition for learning |
| Oracle SQL Developer | Run SQL/PL/SQL, view tables | Free; easier than the command line |
| Microsoft Power BI Desktop | Dashboard | **Windows only**, free |
| Git + GitHub account | Version control, repository | git-scm.com |
| Screen recorder | Demo video | OBS Studio or the built-in Windows Game Bar |

### 8.2 Python libraries (`requirements.txt`)

| Library | Why |
|---|---|
| pandas | Tables of data, merging, cleaning |
| numpy | Numbers, conditions (e.g. random synthetic marks) |
| matplotlib | Data-quality and exploration charts only (not the dashboard) |
| openpyxl | Read/write Excel (verification sheet) |
| oracledb | Python-to-Oracle connection (optional loading route) |
| jupyter / ipykernel | Run notebooks in VS Code |

I will pin versions in Phase 2. I'll also offer an easy route for loading CSVs into Oracle (SQL Developer's import wizard, or `oracledb`), so you can pick whichever you find simpler.

---

## 9. Acceptance Checklist (how we will know it is done)

- [ ] Grades from the PL/SQL procedure match my hand calculation for 20 students (documented in the verification sheet)
- [ ] Low-attendance student list is produced (Oracle view and Power BI table)
- [ ] Pass rate and topper views appear in the dashboard
- [ ] Absent, low-attendance and tied-rank test cases all pass
- [ ] All 10 mandatory deliverables exist in the repository

---

## 10. Decisions I need from you before Phase 2

1. Do your college's rules differ from my assumptions (attendance threshold, grade scale, pass mark, marks split, ranking rule)?
2. What is your submission date?
3. Do you have a Windows machine with Power BI Desktop available?
4. Is Oracle already installed, or do you want an install walkthrough in Phase 2?
5. Is 60 students and 6 subjects acceptable? Does your college provide a dataset? If so, I will adapt to it.
