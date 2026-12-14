-- =====================================================================================
-- 99_drop_all.sql
-- DELETES everything this project created, so you can start again from step 01.
-- Safe to run more than once: each block ignores "object does not exist" errors.
-- =====================================================================================

BEGIN
    FOR o IN (
        SELECT 'DROP VIEW ' || view_name AS cmd FROM user_views
         WHERE view_name IN ('VW_STUDENT_SUMMARY', 'VW_FACT_RESULT', 'VW_FACT_ATTENDANCE', 'VW_DIM_STUDENT',
                             'VW_DIM_SUBJECT', 'VW_DIM_MONTH', 'VW_TOPPERS', 'VW_LOW_ATTENDANCE',
                             'VW_AT_RISK', 'VW_SUBJECT_PASS_RATE', 'VW_CLASS_KPI', 'VW_DATA_QUALITY')
    ) LOOP
        EXECUTE IMMEDIATE o.cmd;
    END LOOP;
END;
/

BEGIN EXECUTE IMMEDIATE 'DROP PROCEDURE calculate_grades'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP FUNCTION fn_attendance_status'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP SEQUENCE dq_plsql_seq'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- Child tables first, parent tables last
BEGIN EXECUTE IMMEDIATE 'DROP TABLE subject_result PURGE';   EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE attendance PURGE';       EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE marks PURGE';            EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE student PURGE';          EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE subject PURGE';          EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE class_section PURGE';    EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE grade_scale PURGE';      EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE grading_policy PURGE';   EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE data_quality_log PURGE'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
