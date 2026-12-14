-- =====================================================================================
-- 06_queries_analysis.sql
-- Analysis queries. ALL DATA IS SYNTHETIC.
--
-- Run AFTER script 05 (grades calculated) and script 07 (views). Run ONE query at a time
-- (select it and press Run Statement / Ctrl+Enter).
--
-- Reading tips:
--   SELECT  = which columns to show        FROM  = which table
--   WHERE   = filter rows                  GROUP BY = make one row per group (like a pivot table)
--   JOIN    = combine two tables using a common column
--   ORDER BY = sort
-- =====================================================================================

-- Q1. Row counts: do the tables hold what we loaded? (expect 60, 6, 360, 1440, 360)
SELECT (SELECT COUNT(*) FROM student)        AS students,
       (SELECT COUNT(*) FROM subject)        AS subjects,
       (SELECT COUNT(*) FROM marks)          AS marks_rows,
       (SELECT COUNT(*) FROM attendance)     AS attendance_rows,
       (SELECT COUNT(*) FROM subject_result) AS graded_rows
  FROM dual;

-- Q2. Grades for one student with every component (use this for the manual 20-student check)
SELECT r.student_id, r.subject_code, r.assignment_marks, r.midterm_marks, r.endsem_marks,
       r.total_marks, r.grade, r.grade_point, r.result_status, r.any_absent
  FROM subject_result r
 WHERE r.student_id = 'S001'
 ORDER BY r.subject_code;

-- Q3. Grade distribution (how many results of each grade)
SELECT grade, COUNT(*) AS results
  FROM subject_result
 GROUP BY grade
 ORDER BY MIN(CASE grade WHEN 'O' THEN 1 WHEN 'A+' THEN 2 WHEN 'A' THEN 3 WHEN 'B+' THEN 4
                         WHEN 'B' THEN 5 WHEN 'C' THEN 6 WHEN 'F' THEN 7 ELSE 8 END);

-- Q4. Class pass rate (a student passes only if ALL subjects are passed)
SELECT * FROM vw_class_kpi;

-- Q5. Subject-wise pass rate and average (which subject is hardest?)
SELECT * FROM vw_subject_pass_rate ORDER BY pass_rate_pct;

-- Q6. Top 10 toppers. RANK() leaves a gap after a tie; DENSE_RANK() does not. Both are shown.
SELECT rank_overall, dense_rank_overall, student_id, student_name, section, overall_total, overall_pct, sgpa
  FROM vw_toppers
 WHERE rank_overall <= 10
 ORDER BY rank_overall, student_id;

-- Q7. TIED ranks: groups of students who share the same rank (test case)
SELECT rank_overall, overall_total, COUNT(*) AS students_tied,
       LISTAGG(student_id, ', ') WITHIN GROUP (ORDER BY student_id) AS tied_students
  FROM vw_toppers
 GROUP BY rank_overall, overall_total
HAVING COUNT(*) > 1
 ORDER BY rank_overall;

-- Q8. LOW-ATTENDANCE student list (acceptance criterion): attendance below 75%
SELECT student_id, student_name, section, classes_attended, classes_held, attendance_pct, attendance_status
  FROM vw_low_attendance
 ORDER BY attendance_pct;

-- Q9. Boundary test: students at exactly 75.00% must be OK, not Low
SELECT student_id, classes_attended, classes_held, attendance_pct, attendance_status
  FROM vw_student_summary
 WHERE classes_attended * 100 = 75 * classes_held;

-- Q10. ABSENT marks (test case): every absent component, with the grade it produced
SELECT m.student_id, m.subject_code, m.assignment_absent, m.midterm_absent, m.endsem_absent,
       r.total_marks, r.grade, r.result_status
  FROM marks m
  JOIN subject_result r ON r.student_id = m.student_id AND r.subject_code = m.subject_code
 WHERE 'Y' IN (m.assignment_absent, m.midterm_absent, m.endsem_absent)
 ORDER BY m.student_id, m.subject_code;

-- Q11. At-risk students: low attendance AND at least one failed subject
SELECT * FROM vw_at_risk ORDER BY attendance_pct;

-- Q12. Section comparison (A vs B)
SELECT section,
       COUNT(*)                                                    AS students,
       ROUND(AVG(overall_pct), 2)                                  AS average_pct,
       ROUND(SUM(CASE WHEN overall_result = 'PASS' THEN 1 ELSE 0 END) / COUNT(*) * 100, 1) AS pass_rate_pct,
       ROUND(SUM(classes_attended) / SUM(classes_held) * 100, 2)   AS attendance_pct
  FROM vw_student_summary
 GROUP BY section
 ORDER BY section;

-- Q13. Does attendance go with marks? CORR gives a number from -1 to +1 (near +1 = they rise together)
SELECT ROUND(CORR(attendance_pct, overall_pct), 3) AS correlation_attendance_vs_marks
  FROM vw_student_summary;

-- Q14. Average attendance by attendance band
SELECT attendance_status, COUNT(*) AS students, ROUND(AVG(overall_pct), 1) AS average_marks_pct
  FROM vw_student_summary
 GROUP BY attendance_status
 ORDER BY MIN(attendance_pct) DESC;

-- Q15. Monthly attendance trend
SELECT TO_CHAR(month_start, 'YYYY-MM') AS month,
       SUM(classes_attended) AS attended, SUM(classes_held) AS held,
       ROUND(SUM(classes_attended) / SUM(classes_held) * 100, 1) AS attendance_pct
  FROM vw_fact_attendance
 GROUP BY TO_CHAR(month_start, 'YYYY-MM')
 ORDER BY 1;

-- Q16. Subject totals sitting exactly on a grade boundary (39, 40, 50, 80, 90)
SELECT student_id, subject_code, total_marks, grade, result_status
  FROM subject_result
 WHERE total_marks IN (39, 40, 50, 80, 90)
 ORDER BY total_marks, student_id;

-- Q17. Consistency check: SUBJECT_RESULT must have one row for every MARKS row (expect 0 missing)
SELECT COUNT(*) AS marks_rows_without_result
  FROM marks m
 WHERE NOT EXISTS (SELECT 1 FROM subject_result r
                    WHERE r.student_id = m.student_id AND r.subject_code = m.subject_code);

-- Q18. Data-quality log summary (problems found by Python, and by this procedure)
SELECT source_system, issue_type, COUNT(*) AS problems
  FROM data_quality_log
 GROUP BY source_system, issue_type
 ORDER BY source_system, problems DESC;
