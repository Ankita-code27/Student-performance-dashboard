-- =====================================================================================
-- 03_seed_grade_scale.sql
-- Fills the grade scale and the policy values. (Same rules as the Phase 1 plan.)
-- ALL DATA IS SYNTHETIC.
--
-- How the grade scale is used: a subject total gets the row with the HIGHEST min_marks that is
-- still <= the total.  Example: total 83 -> rows 0,40,50,60,70,80 qualify -> highest is 80 -> A+.
-- Absent in End-Sem is handled inside the procedure: grade 'AB', 0 points, FAIL.
-- =====================================================================================

INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (90, 'O',  10, 'PASS', 'Outstanding');
INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (80, 'A+',  9, 'PASS', 'Excellent');
INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (70, 'A',   8, 'PASS', 'Very good');
INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (60, 'B+',  7, 'PASS', 'Good');
INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (50, 'B',   6, 'PASS', 'Above average');
INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (40, 'C',   5, 'PASS', 'Average (pass mark is 40)');
INSERT INTO grade_scale (min_marks, grade, grade_point, result_status, remark) VALUES (0,  'F',   0, 'FAIL', 'Below pass mark');

INSERT INTO grading_policy (policy_key, policy_value, description) VALUES ('PASS_MARK', 40, 'Pass mark per subject (out of 100)');
INSERT INTO grading_policy (policy_key, policy_value, description) VALUES ('ATTENDANCE_THRESHOLD', 75, 'Attendance below this percent is Low');
INSERT INTO grading_policy (policy_key, policy_value, description) VALUES ('ATTENDANCE_CRITICAL', 60, 'Attendance below this percent is Critical');

COMMIT;
