# Problem Statement and KPI Definitions
Project 12: Student Performance and Attendance Dashboard (Domain: HR and Education)
> All data is **SYNTHETIC** (computer-generated, no real students).

## Problem statement
A class teacher keeps marks and attendance in separate sheets, so working out grades, finding students with low attendance and seeing the class result is slow and error-prone. This project merges marks and attendance with Python, calculates grades in an Oracle PL/SQL procedure, and shows class results, toppers and low-attendance students in a Power BI dashboard.

## Rules (assumptions, since the college gave none)
| Rule | Value |
|---|---|
| Marks per subject | Assignment 20 + Midterm 30 + End-Sem 50 = 100 |
| Grades | >=90 O(10), >=80 A+(9), >=70 A(8), >=60 B+(7), >=50 B(6), >=40 C(5), <40 F(0) |
| Pass mark | 40 per subject; pass overall only if all 6 subjects pass |
| Absent | End-Sem absent = grade AB, 0 points, FAIL. Absent in assignment/midterm = 0 marks, still graded. Stored as NULL + flag, never as a silent 0 |
| Attendance threshold | 75% (Low <75, Critical <60; exactly 75.00% is OK) |
| Rank | RANK() on overall total among students who pass all subjects; ties share a rank, next rank is skipped |
| Semester / year | Semester 3, 2026-2027 (assumed) |

## KPIs
| KPI | Definition | Value |
|---|---|---|
| Total students | Count of students | 60 |
| Pass rate % | Students passing all subjects / total students | 81.7% (49/60) |
| Class average % | Average of overall percentage | 63.17% |
| Average SGPA | SUM(grade point x credits) / SUM(credits), averaged over students | 6.54 |
| Overall attendance % | Total classes attended / total classes held | 80.78% |
| Low-attendance students | Attendance below 75% | 12 (3 Critical, 9 Low) |
| At-risk students | Low attendance AND at least one subject failed (see vw_at_risk) | 5 |
| Students with absence | At least one absent entry | 6 |
| Subject pass rate % | PASS results / all results for the subject | 91.4% overall (329/360) |
