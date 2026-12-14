-- =====================================================================================
-- 04_constraints_indexes.sql
-- Adds the safety rules AFTER the data is loaded. ALL DATA IS SYNTHETIC.
--
--   FOREIGN KEY = a link between tables. Example: every marks row must belong to a student
--                 that really exists in the STUDENT table.
--   CHECK       = a rule a value must obey. Example: assignment marks must be 0 to 20.
--   INDEX       = like the index at the back of a book: makes searches faster.
--
-- If one of these statements fails, the loaded data breaks the rule: look at the error, find the
-- bad row and fix the data. That is exactly what these rules are for.
-- =====================================================================================

-- ---------- Foreign keys ----------
ALTER TABLE student        ADD CONSTRAINT fk_student_section  FOREIGN KEY (section_id)   REFERENCES class_section (section_id);
ALTER TABLE marks          ADD CONSTRAINT fk_marks_student    FOREIGN KEY (student_id)   REFERENCES student (student_id);
ALTER TABLE marks          ADD CONSTRAINT fk_marks_subject    FOREIGN KEY (subject_code) REFERENCES subject (subject_code);
ALTER TABLE attendance     ADD CONSTRAINT fk_att_student      FOREIGN KEY (student_id)   REFERENCES student (student_id);
ALTER TABLE attendance     ADD CONSTRAINT fk_att_subject      FOREIGN KEY (subject_code) REFERENCES subject (subject_code);
ALTER TABLE subject_result ADD CONSTRAINT fk_result_student   FOREIGN KEY (student_id)   REFERENCES student (student_id);
ALTER TABLE subject_result ADD CONSTRAINT fk_result_subject   FOREIGN KEY (subject_code) REFERENCES subject (subject_code);

-- ---------- Check rules ----------
ALTER TABLE class_section ADD CONSTRAINT ck_section_id CHECK (section_id IN ('A', 'B'));
ALTER TABLE subject       ADD CONSTRAINT ck_subject_credits CHECK (credits > 0);
ALTER TABLE subject       ADD CONSTRAINT ck_subject_total CHECK (max_total = max_assignment + max_midterm + max_endsem);

-- Marks must be inside the allowed range (NULL is allowed: it means absent)
ALTER TABLE marks ADD CONSTRAINT ck_marks_assignment CHECK (assignment_marks IS NULL OR assignment_marks BETWEEN 0 AND 20);
ALTER TABLE marks ADD CONSTRAINT ck_marks_midterm    CHECK (midterm_marks    IS NULL OR midterm_marks    BETWEEN 0 AND 30);
ALTER TABLE marks ADD CONSTRAINT ck_marks_endsem     CHECK (endsem_marks     IS NULL OR endsem_marks     BETWEEN 0 AND 50);

-- Flags must be Y or N
ALTER TABLE marks ADD CONSTRAINT ck_marks_flags CHECK (
    assignment_absent IN ('Y', 'N') AND midterm_absent IN ('Y', 'N') AND endsem_absent IN ('Y', 'N')
    AND needs_review IN ('Y', 'N'));

-- A mark may be empty ONLY when the student was absent (or the row is flagged for review)
ALTER TABLE marks ADD CONSTRAINT ck_marks_absent_assign CHECK (
    (assignment_absent = 'Y' AND assignment_marks IS NULL) OR
    (assignment_absent = 'N' AND (assignment_marks IS NOT NULL OR needs_review = 'Y')));
ALTER TABLE marks ADD CONSTRAINT ck_marks_absent_mid CHECK (
    (midterm_absent = 'Y' AND midterm_marks IS NULL) OR
    (midterm_absent = 'N' AND (midterm_marks IS NOT NULL OR needs_review = 'Y')));
ALTER TABLE marks ADD CONSTRAINT ck_marks_absent_end CHECK (
    (endsem_absent = 'Y' AND endsem_marks IS NULL) OR
    (endsem_absent = 'N' AND (endsem_marks IS NOT NULL OR needs_review = 'Y')));

-- Attendance: attended can never be more than held; months are the 1st of the month
ALTER TABLE attendance ADD CONSTRAINT ck_att_held     CHECK (classes_held > 0);
ALTER TABLE attendance ADD CONSTRAINT ck_att_attended CHECK (classes_attended >= 0 AND classes_attended <= classes_held);
ALTER TABLE attendance ADD CONSTRAINT ck_att_month    CHECK (att_month = TRUNC(att_month, 'MM'));

ALTER TABLE grade_scale    ADD CONSTRAINT ck_grade_status CHECK (result_status IN ('PASS', 'FAIL'));
ALTER TABLE subject_result ADD CONSTRAINT ck_result_status CHECK (result_status IN ('PASS', 'FAIL'));

-- ---------- Indexes on the columns we search and join on ----------
CREATE INDEX ix_student_section  ON student (section_id);
CREATE INDEX ix_marks_subject    ON marks (subject_code);
CREATE INDEX ix_att_subject      ON attendance (subject_code);
CREATE INDEX ix_att_month        ON attendance (att_month);
CREATE INDEX ix_result_subject   ON subject_result (subject_code);
CREATE INDEX ix_result_grade     ON subject_result (grade);
