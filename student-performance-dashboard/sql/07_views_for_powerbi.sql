-- =====================================================================================
-- 07_views_for_powerbi.sql
-- Views that feed Power BI (the star schema from the Phase 1 plan). ALL DATA IS SYNTHETIC.
--
-- A VIEW is a saved query that looks like a table. Power BI reads these views, so all the
-- business rules (grades, ranks, attendance status) stay in Oracle, in ONE place.
--
-- Star schema:
--     FACTS       VW_FACT_RESULT (1 row = student x subject)
--                 VW_FACT_ATTENDANCE (1 row = student x subject x month)
--     DIMENSIONS  VW_DIM_STUDENT, VW_DIM_SUBJECT, VW_DIM_MONTH
--     EXTRA       VW_STUDENT_SUMMARY, VW_TOPPERS, VW_LOW_ATTENDANCE, VW_AT_RISK,
--                 VW_SUBJECT_PASS_RATE, VW_CLASS_KPI, VW_DATA_QUALITY
--
-- Run AFTER script 05 (the procedure must have filled SUBJECT_RESULT).
-- =====================================================================================

-- ---------- One row per student: totals, SGPA, rank, attendance, flags ----------
CREATE OR REPLACE VIEW vw_student_summary AS
WITH res AS (
    SELECT r.student_id,
           SUM(r.total_marks)                                  AS overall_total,
           COUNT(*)                                            AS subjects_count,
           SUM(r.grade_point * s.credits) / SUM(s.credits)     AS sgpa,
           SUM(CASE WHEN r.result_status = 'FAIL' THEN 1 ELSE 0 END) AS subjects_failed,
           SUM(CASE WHEN r.any_absent = 'Y' THEN 1 ELSE 0 END)       AS absent_entries
      FROM subject_result r
      JOIN subject s ON s.subject_code = r.subject_code
     GROUP BY r.student_id
),
att AS (
    SELECT student_id,
           SUM(classes_held)     AS classes_held,
           SUM(classes_attended) AS classes_attended
      FROM attendance
     GROUP BY student_id
),
base AS (
    SELECT st.student_id,
           st.student_name,
           st.section_id                                                AS section,
           res.overall_total,
           res.subjects_count,
           ROUND(res.overall_total / (res.subjects_count * 100) * 100, 2) AS overall_pct,
           ROUND(res.sgpa, 2)                                           AS sgpa,
           res.subjects_failed,
           CASE WHEN res.subjects_failed = 0 THEN 'PASS' ELSE 'FAIL' END AS overall_result,
           res.absent_entries,
           att.classes_held,
           att.classes_attended,
           ROUND(att.classes_attended / att.classes_held * 100, 2)      AS attendance_pct,
           fn_attendance_status(att.classes_attended, att.classes_held) AS attendance_status
      FROM student st
      JOIN res ON res.student_id = st.student_id
      JOIN att ON att.student_id = st.student_id
)
SELECT b.student_id,
       b.student_name,
       b.section,
       b.overall_total,
       b.subjects_count,
       b.overall_pct,
       b.sgpa,
       b.subjects_failed,
       b.overall_result,
       -- RANK(): ties share a rank and the next rank is skipped (90, 85, 85, 80 -> 1, 2, 2, 4).
       -- Only students who PASS everything are ranked (PARTITION BY overall_result, then keep PASS).
       -- Ranking by total is the same as ranking by percentage (every student has the same 6 subjects).
       CASE WHEN b.overall_result = 'PASS'
            THEN RANK() OVER (PARTITION BY b.overall_result ORDER BY b.overall_total DESC) END AS rank_overall,
       CASE WHEN b.overall_result = 'PASS'
            THEN DENSE_RANK() OVER (PARTITION BY b.overall_result ORDER BY b.overall_total DESC) END AS dense_rank_overall,
       CASE WHEN b.overall_result = 'PASS'
            THEN RANK() OVER (PARTITION BY b.overall_result, b.section ORDER BY b.overall_total DESC) END AS rank_in_section,
       b.absent_entries,
       b.classes_held,
       b.classes_attended,
       b.attendance_pct,
       b.attendance_status,
       CASE WHEN b.attendance_status <> 'OK' THEN 'Y' ELSE 'N' END                            AS low_attendance_flag,
       CASE WHEN b.attendance_status <> 'OK' AND b.subjects_failed > 0 THEN 'Y' ELSE 'N' END AS at_risk_flag
  FROM base b;

-- ---------- Dimensions ----------
CREATE OR REPLACE VIEW vw_dim_student AS
SELECT student_id, student_name, section, overall_result, attendance_status, low_attendance_flag, at_risk_flag
  FROM vw_student_summary;

CREATE OR REPLACE VIEW vw_dim_subject AS
SELECT subject_code, subject_name, credits, max_total
  FROM subject;

CREATE OR REPLACE VIEW vw_dim_month AS
SELECT DISTINCT
       att_month                                  AS month_start,
       EXTRACT(YEAR FROM att_month)               AS year_no,
       EXTRACT(MONTH FROM att_month)              AS month_no,
       TO_CHAR(att_month, 'Mon YYYY', 'NLS_DATE_LANGUAGE=ENGLISH') AS month_label
  FROM attendance;

-- ---------- Fact: results (student x subject), with that subject's attendance ----------
CREATE OR REPLACE VIEW vw_fact_result AS
SELECT r.student_id,
       r.subject_code,
       r.assignment_marks,
       r.midterm_marks,
       r.endsem_marks,
       r.total_marks,
       r.grade,
       CASE r.grade WHEN 'O' THEN 1 WHEN 'A+' THEN 2 WHEN 'A' THEN 3 WHEN 'B+' THEN 4
                    WHEN 'B' THEN 5 WHEN 'C' THEN 6 WHEN 'F' THEN 7 ELSE 8 END AS grade_order,  -- for sorting charts
       r.grade_point,
       r.result_status,
       r.any_absent,
       CASE WHEN m.endsem_absent = 'Y' THEN 'Y' ELSE 'N' END AS endsem_absent,
       a.classes_held       AS subject_classes_held,
       a.classes_attended   AS subject_classes_attended,
       ROUND(a.classes_attended / a.classes_held * 100, 2) AS subject_attendance_pct
  FROM subject_result r
  JOIN marks m ON m.student_id = r.student_id AND m.subject_code = r.subject_code
  JOIN (SELECT student_id, subject_code,
               SUM(classes_held) AS classes_held, SUM(classes_attended) AS classes_attended
          FROM attendance
         GROUP BY student_id, subject_code) a
    ON a.student_id = r.student_id AND a.subject_code = r.subject_code;

-- ---------- Fact: attendance (student x subject x month) ----------
CREATE OR REPLACE VIEW vw_fact_attendance AS
SELECT student_id,
       subject_code,
       att_month AS month_start,
       classes_held,
       classes_attended,
       ROUND(classes_attended / classes_held * 100, 2) AS attendance_pct
  FROM attendance;

-- ---------- Topper view (only students who passed everything have a rank) ----------
CREATE OR REPLACE VIEW vw_toppers AS
SELECT rank_overall, dense_rank_overall, student_id, student_name, section,
       overall_total, overall_pct, sgpa, rank_in_section, attendance_pct, attendance_status
  FROM vw_student_summary
 WHERE rank_overall IS NOT NULL;

-- ---------- Low-attendance student list (acceptance criterion) ----------
CREATE OR REPLACE VIEW vw_low_attendance AS
SELECT student_id, student_name, section, classes_held, classes_attended,
       attendance_pct, attendance_status, overall_pct, overall_result, subjects_failed
  FROM vw_student_summary
 WHERE attendance_status <> 'OK';

-- ---------- At-risk: low attendance AND at least one failed subject ----------
CREATE OR REPLACE VIEW vw_at_risk AS
SELECT student_id, student_name, section, attendance_pct, attendance_status,
       subjects_failed, overall_pct, absent_entries
  FROM vw_student_summary
 WHERE at_risk_flag = 'Y';

-- ---------- Subject-wise pass rate ----------
CREATE OR REPLACE VIEW vw_subject_pass_rate AS
SELECT s.subject_code,
       s.subject_name,
       COUNT(*)                                                         AS students_graded,
       SUM(CASE WHEN r.result_status = 'PASS' THEN 1 ELSE 0 END)       AS students_passed,
       ROUND(SUM(CASE WHEN r.result_status = 'PASS' THEN 1 ELSE 0 END) / COUNT(*) * 100, 1) AS pass_rate_pct,
       ROUND(AVG(r.total_marks), 1)                                    AS average_total,
       MAX(r.total_marks)                                              AS highest_total,
       MIN(r.total_marks)                                              AS lowest_total,
       SUM(CASE WHEN r.grade = 'AB' THEN 1 ELSE 0 END)                 AS endsem_absent_count
  FROM subject_result r
  JOIN subject s ON s.subject_code = r.subject_code
 GROUP BY s.subject_code, s.subject_name;

-- ---------- One-row KPI card source ----------
CREATE OR REPLACE VIEW vw_class_kpi AS
SELECT COUNT(*)                                                           AS total_students,
       SUM(CASE WHEN overall_result = 'PASS' THEN 1 ELSE 0 END)           AS students_passed,
       ROUND(SUM(CASE WHEN overall_result = 'PASS' THEN 1 ELSE 0 END) / COUNT(*) * 100, 1) AS pass_rate_pct,
       ROUND(AVG(overall_pct), 2)                                         AS class_average_pct,
       ROUND(AVG(sgpa), 2)                                                AS class_average_sgpa,
       ROUND(SUM(classes_attended) / SUM(classes_held) * 100, 2)          AS overall_attendance_pct,
       SUM(CASE WHEN low_attendance_flag = 'Y' THEN 1 ELSE 0 END)         AS low_attendance_count,
       SUM(CASE WHEN at_risk_flag = 'Y' THEN 1 ELSE 0 END)                AS at_risk_count,
       SUM(CASE WHEN absent_entries > 0 THEN 1 ELSE 0 END)                AS students_with_absence
  FROM vw_student_summary;

-- ---------- Data-quality log for the dashboard ----------
CREATE OR REPLACE VIEW vw_data_quality AS
SELECT issue_id, source_system, table_name, issue_type, student_id, subject_code,
       month_text, field_name, detail, action_taken
  FROM data_quality_log;
