-- =====================================================================================
-- 01_ddl_create_tables.sql
-- Project 12: Student Performance and Attendance Dashboard
-- ALL DATA IS SYNTHETIC (computer-generated, not real students).
--
-- DDL = Data Definition Language: the commands that CREATE the empty tables.
-- Think of a table as an Excel sheet with fixed column types.
--   PRIMARY KEY = a column (or columns) that identifies each row uniquely.
--   NOT NULL    = this column must always have a value.
--   NUMBER(5,1) = a number with up to 5 digits, 1 after the decimal point.
--
-- Run order for the whole project:
--   01 -> 02a -> 02b -> 02c -> 03 -> 04 -> 05 -> (run the procedure) -> 06 -> 07
-- (Foreign keys and CHECK rules are added in step 04, AFTER the data is loaded.)
-- =====================================================================================

-- Sections (class groups)
CREATE TABLE class_section (
    section_id     VARCHAR2(2)   NOT NULL,
    section_name   VARCHAR2(30)  NOT NULL,
    semester       NUMBER(2)     NOT NULL,
    academic_year  VARCHAR2(9)   NOT NULL,
    CONSTRAINT pk_class_section PRIMARY KEY (section_id)
);

-- Students (synthetic)
CREATE TABLE student (
    student_id    VARCHAR2(10)  NOT NULL,
    student_name  VARCHAR2(60)  NOT NULL,
    section_id    VARCHAR2(2)   NOT NULL,
    data_source   VARCHAR2(20)  DEFAULT 'SYNTHETIC' NOT NULL,
    CONSTRAINT pk_student PRIMARY KEY (student_id)
);

-- Subjects and their maximum marks
CREATE TABLE subject (
    subject_code    VARCHAR2(10)  NOT NULL,
    subject_name    VARCHAR2(60)  NOT NULL,
    credits         NUMBER(2)     NOT NULL,
    max_assignment  NUMBER(3)     NOT NULL,
    max_midterm     NUMBER(3)     NOT NULL,
    max_endsem      NUMBER(3)     NOT NULL,
    max_total       NUMBER(3)     NOT NULL,
    data_source     VARCHAR2(20)  DEFAULT 'SYNTHETIC' NOT NULL,
    CONSTRAINT pk_subject PRIMARY KEY (subject_code)
);

-- Marks: one row per student per subject.
-- An ABSENT component has marks = NULL and its absent flag = 'Y'.
-- (NULL means "no value". A real zero is stored as 0. They are NOT the same thing.)
CREATE TABLE marks (
    student_id         VARCHAR2(10)  NOT NULL,
    subject_code       VARCHAR2(10)  NOT NULL,
    assignment_marks   NUMBER(5,1),
    midterm_marks      NUMBER(5,1),
    endsem_marks       NUMBER(5,1),
    assignment_absent  CHAR(1)       DEFAULT 'N' NOT NULL,
    midterm_absent     CHAR(1)       DEFAULT 'N' NOT NULL,
    endsem_absent      CHAR(1)       DEFAULT 'N' NOT NULL,
    needs_review       CHAR(1)       DEFAULT 'N' NOT NULL,
    data_source        VARCHAR2(20)  DEFAULT 'SYNTHETIC' NOT NULL,
    CONSTRAINT pk_marks PRIMARY KEY (student_id, subject_code)
);

-- Attendance: one row per student per subject per month
CREATE TABLE attendance (
    student_id        VARCHAR2(10)  NOT NULL,
    subject_code      VARCHAR2(10)  NOT NULL,
    att_month         DATE          NOT NULL,
    classes_held      NUMBER(3)     NOT NULL,
    classes_attended  NUMBER(3)     NOT NULL,
    data_source       VARCHAR2(20)  DEFAULT 'SYNTHETIC' NOT NULL,
    CONSTRAINT pk_attendance PRIMARY KEY (student_id, subject_code, att_month)
);

-- Grade scale lookup: a total belongs to the row with the highest min_marks that is <= the total
CREATE TABLE grade_scale (
    min_marks      NUMBER(5,1)  NOT NULL,
    grade          VARCHAR2(2)  NOT NULL,
    grade_point    NUMBER(3)    NOT NULL,
    result_status  VARCHAR2(4)  NOT NULL,
    remark         VARCHAR2(40),
    CONSTRAINT pk_grade_scale PRIMARY KEY (min_marks)
);

-- Policy values (so rules live in the database, not hidden inside code)
CREATE TABLE grading_policy (
    policy_key    VARCHAR2(30)   NOT NULL,
    policy_value  NUMBER(6,2)    NOT NULL,
    description   VARCHAR2(200),
    CONSTRAINT pk_grading_policy PRIMARY KEY (policy_key)
);

-- Results written by the PL/SQL procedure (one row per student per subject)
CREATE TABLE subject_result (
    student_id        VARCHAR2(10)  NOT NULL,
    subject_code      VARCHAR2(10)  NOT NULL,
    assignment_marks  NUMBER(5,1),
    midterm_marks     NUMBER(5,1),
    endsem_marks      NUMBER(5,1),
    total_marks       NUMBER(5,1)   NOT NULL,
    grade             VARCHAR2(2)   NOT NULL,
    grade_point       NUMBER(3)     NOT NULL,
    result_status     VARCHAR2(4)   NOT NULL,
    any_absent        CHAR(1)       NOT NULL,
    calculated_on     DATE          DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_subject_result PRIMARY KEY (student_id, subject_code)
);

-- Data-quality log: problems found by Python (loaded) and by the PL/SQL procedure
CREATE TABLE data_quality_log (
    issue_id       VARCHAR2(10)   NOT NULL,
    source_system  VARCHAR2(10)   NOT NULL,
    table_name     VARCHAR2(20),
    issue_type     VARCHAR2(30)   NOT NULL,
    student_id     VARCHAR2(10),
    subject_code   VARCHAR2(10),
    month_text     VARCHAR2(10),
    field_name     VARCHAR2(30),
    detail         VARCHAR2(300),
    action_taken   VARCHAR2(400),
    logged_on      DATE           DEFAULT SYSDATE NOT NULL,
    CONSTRAINT pk_data_quality_log PRIMARY KEY (issue_id)
);

-- A counter used to number the PL/SQL log entries (PL0001, PL0002, ...)
CREATE SEQUENCE dq_plsql_seq START WITH 1 INCREMENT BY 1 NOCACHE;
