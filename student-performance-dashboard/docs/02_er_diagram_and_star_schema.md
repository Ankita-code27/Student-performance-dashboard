# ER Diagram and Star Schema

> All data is SYNTHETIC.

**Two designs, two jobs.** The ER diagram is for *storing* data safely in Oracle. The star schema is for *reporting* in Power BI. Oracle views (`sql/07_views_for_powerbi.sql`) turn the first into the second.

## 1. ER diagram (Oracle storage)

*ER = Entity-Relationship. Each box is a table, each line a link. PK = primary key (unique ID), FK = foreign key (a link to another table's ID). The crow's-foot end means "many": one student has many marks rows.*

![ER diagram](images/er_oracle.png)

| Table | One row is... | Filled by |
|---|---|---|
| CLASS_SECTION | A class section (A, B) | `02a` load |
| STUDENT | A student | `02a` load |
| SUBJECT | A subject with its maximum marks | `02a` load |
| MARKS | One student's marks in one subject (absent = empty + flag `Y`) | `02b` load |
| ATTENDANCE | One student, one subject, one month | `02c` load |
| GRADE_SCALE | One grade band (e.g. 80 and above = A+) | `03` seed |
| GRADING_POLICY | One rule value (pass mark 40, attendance 75 and 60) | `03` seed |
| SUBJECT_RESULT | One student's grade in one subject | **PL/SQL procedure** `calculate_grades` |
| DATA_QUALITY_LOG | One problem found while cleaning or grading | `02d` load + procedure |

Safety rules (script `04`): foreign keys, marks inside their allowed range, `attended <= held`, and a mark may be empty only if the student was absent.

## 2. Star schema (Power BI reporting)

*A star schema has "fact" tables in the middle (events and numbers) and "dimension" tables around them (descriptions you filter and group by). Power BI is fastest and simplest with this shape.*

![Star schema](images/star_schema.png)

| Table (Oracle view) | Type | Grain (one row =) |
|---|---|---|
| `VW_FACT_RESULT` | Fact | One student in one subject |
| `VW_FACT_ATTENDANCE` | Fact | One student, one subject, one month |
| `VW_DIM_STUDENT` | Dimension | One student |
| `VW_DIM_SUBJECT` | Dimension | One subject |
| `VW_DIM_MONTH` | Dimension | One month |

Extra views for pages that need ready-made answers: `VW_STUDENT_SUMMARY` (totals, SGPA, rank, attendance per student), `VW_TOPPERS`, `VW_LOW_ATTENDANCE`, `VW_AT_RISK`, `VW_SUBJECT_PASS_RATE`, `VW_CLASS_KPI`, `VW_DATA_QUALITY`.

**Power BI relationships (Phase 4):** `VW_DIM_STUDENT[student_id]` to both fact tables; `VW_DIM_SUBJECT[subject_code]` to both fact tables; `VW_DIM_MONTH[month_start]` to `VW_FACT_ATTENDANCE[month_start]`. All one-to-many, filtering from the dimension to the fact.
