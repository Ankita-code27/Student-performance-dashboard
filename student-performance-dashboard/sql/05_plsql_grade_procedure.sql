-- =====================================================================================
-- 05_plsql_grade_procedure.sql
-- THE OFFICIAL GRADE CALCULATION (college requirement: "PL/SQL grade calculation procedure")
-- ALL DATA IS SYNTHETIC.
--
-- PL/SQL = Oracle's programming language that lives INSIDE the database.
--   FUNCTION  = a mini-program that takes inputs and gives back ONE answer.
--   PROCEDURE = a mini-program that does a job (here: calculate and save grades).
--   CURSOR    = a pointer that walks through query results one row at a time (like a finger on a list).
--   EXCEPTION = a safety net: what to do if something goes wrong.
--
-- Rules (same as the Phase 1 plan):
--   total = assignment + midterm + end-sem          (an ABSENT component counts as 0 marks)
--   grade = row of GRADE_SCALE with the highest min_marks that is <= total
--   absent in END-SEM  -> grade 'AB', grade point 0, FAIL
--   a mark that is blank but NOT absent -> never treated as 0: the row is skipped and logged.
--
-- HOW TO RUN (after scripts 01 to 04):
--      EXEC calculate_grades;          -- in SQL Developer / SQLcl
--   or run this small block instead (works everywhere, including FreeSQL):
--      BEGIN calculate_grades; END;
--      /
--   Safe to run again: it clears the old results first.
-- =====================================================================================

-- ---------- Function 1: attendance status (OK / Low / Critical) ----------
-- Uses whole-number maths (attended x 100 >= 75 x held) so exactly 75.00% is never misjudged.
CREATE OR REPLACE FUNCTION fn_attendance_status (
    p_attended IN NUMBER,
    p_held     IN NUMBER
) RETURN VARCHAR2
IS
    v_threshold NUMBER;
    v_critical  NUMBER;
BEGIN
    IF p_held IS NULL OR p_held <= 0 OR p_attended IS NULL THEN
        RETURN 'No data';
    END IF;

    SELECT policy_value INTO v_threshold FROM grading_policy WHERE policy_key = 'ATTENDANCE_THRESHOLD';
    SELECT policy_value INTO v_critical  FROM grading_policy WHERE policy_key = 'ATTENDANCE_CRITICAL';

    IF p_attended * 100 >= v_threshold * p_held THEN
        RETURN 'OK';
    ELSIF p_attended * 100 >= v_critical * p_held THEN
        RETURN 'Low';
    ELSE
        RETURN 'Critical';
    END IF;
END fn_attendance_status;
/

-- ---------- Procedure: calculate grades for every student and subject ----------
CREATE OR REPLACE PROCEDURE calculate_grades
IS
    -- Walk through every marks row together with its subject
    CURSOR c_marks IS
        SELECT m.student_id, m.subject_code,
               m.assignment_marks, m.midterm_marks, m.endsem_marks,
               m.assignment_absent, m.midterm_absent, m.endsem_absent,
               m.needs_review
          FROM marks m
         ORDER BY m.student_id, m.subject_code;

    v_total        NUMBER(5,1);
    v_grade        grade_scale.grade%TYPE;
    v_point        grade_scale.grade_point%TYPE;
    v_status       grade_scale.result_status%TYPE;
    v_any_absent   CHAR(1);
    v_blank        BOOLEAN;

    v_count_ok     PLS_INTEGER := 0;
    v_count_skip   PLS_INTEGER := 0;
    v_count_ab     PLS_INTEGER := 0;

    -- Small helper: write a line in the data-quality log
    PROCEDURE log_issue (p_type IN VARCHAR2, p_student IN VARCHAR2, p_subject IN VARCHAR2,
                         p_detail IN VARCHAR2, p_action IN VARCHAR2) IS
    BEGIN
        INSERT INTO data_quality_log (issue_id, source_system, table_name, issue_type, student_id,
                                      subject_code, detail, action_taken)
        VALUES ('PL' || LPAD(dq_plsql_seq.NEXTVAL, 4, '0'), 'PLSQL', 'marks', p_type, p_student,
                p_subject, p_detail, p_action);
    END log_issue;
BEGIN
    -- Start clean so the procedure can be run many times
    DELETE FROM subject_result;
    DELETE FROM data_quality_log WHERE source_system = 'PLSQL';

    FOR r IN c_marks LOOP

        -- A blank mark that is NOT marked absent is a data problem: never guess, never use 0.
        v_blank := (r.assignment_marks IS NULL AND r.assignment_absent = 'N')
                OR (r.midterm_marks    IS NULL AND r.midterm_absent    = 'N')
                OR (r.endsem_marks     IS NULL AND r.endsem_absent     = 'N');

        IF v_blank OR r.needs_review = 'Y' THEN
            log_issue('BLANK_MARK_SKIPPED', r.student_id, r.subject_code,
                      'Mark is blank but not marked absent (or row flagged for review)',
                      'Row skipped: no grade calculated');
            v_count_skip := v_count_skip + 1;
        ELSE
            -- 1) Total marks: NVL(x, 0) turns an ABSENT (NULL) component into 0 marks
            v_total := NVL(r.assignment_marks, 0) + NVL(r.midterm_marks, 0) + NVL(r.endsem_marks, 0);

            v_any_absent := CASE WHEN 'Y' IN (r.assignment_absent, r.midterm_absent, r.endsem_absent)
                                 THEN 'Y' ELSE 'N' END;

            -- 2) Grade
            IF r.endsem_absent = 'Y' THEN
                v_grade  := 'AB';          -- absent in the End-Sem exam
                v_point  := 0;
                v_status := 'FAIL';
                v_count_ab := v_count_ab + 1;
            ELSE
                -- highest min_marks that is <= total
                SELECT grade, grade_point, result_status
                  INTO v_grade, v_point, v_status
                  FROM (SELECT grade, grade_point, result_status
                          FROM grade_scale
                         WHERE min_marks <= v_total
                         ORDER BY min_marks DESC)
                 WHERE ROWNUM = 1;
            END IF;

            -- 3) Save the result
            INSERT INTO subject_result (student_id, subject_code, assignment_marks, midterm_marks,
                                        endsem_marks, total_marks, grade, grade_point, result_status,
                                        any_absent)
            VALUES (r.student_id, r.subject_code, r.assignment_marks, r.midterm_marks,
                    r.endsem_marks, v_total, v_grade, v_point, v_status, v_any_absent);

            v_count_ok := v_count_ok + 1;
        END IF;
    END LOOP;

    COMMIT;

    DBMS_OUTPUT.PUT_LINE('calculate_grades finished (SYNTHETIC data)');
    DBMS_OUTPUT.PUT_LINE('  results saved           : ' || v_count_ok);
    DBMS_OUTPUT.PUT_LINE('  of which End-Sem absent : ' || v_count_ab);
    DBMS_OUTPUT.PUT_LINE('  rows skipped (blank)    : ' || v_count_skip);

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;                           -- undo everything: no half-finished results
        DBMS_OUTPUT.PUT_LINE('calculate_grades FAILED: ' || SQLERRM);
        RAISE;                              -- show the real error to the person running it
END calculate_grades;
/

-- ---------- Run it and check ----------
SET SERVEROUTPUT ON
BEGIN
    calculate_grades;
END;
/

-- Expected: 360 rows in SUBJECT_RESULT, 2 of them grade AB.
SELECT COUNT(*) AS result_rows, SUM(CASE WHEN grade = 'AB' THEN 1 ELSE 0 END) AS ab_rows FROM subject_result;
