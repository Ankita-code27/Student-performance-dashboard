"""
test_sql_logic.py - a LOCAL cross-check of the Oracle SQL scripts (all data SYNTHETIC).

IMPORTANT - what this does and does not prove
---------------------------------------------
Oracle is not installed on every computer, so this test uses DuckDB (a small free database engine)
and `sqlglot` (a SQL translator) to:
  1. read every Oracle script and check its SQL statements parse (syntax check);
  2. translate the tables, INSERT load scripts and the VIEWS from Oracle to DuckDB and run them;
  3. compare the view results with the independent Python reference (tests/expected_results_*.csv).

The PL/SQL PROCEDURE itself (script 05) cannot run in DuckDB. Here its grading rule is re-written
as one plain SQL statement (see GRADE_SQL below) that follows the same steps. So:
   * this test checks the SQL views, the load scripts and the grading RULE;
   * the real PL/SQL procedure must still be run in Oracle (the Phase 3 guide explains how),
     and its output compared with the same expected files.

Run:  pip install duckdb sqlglot   then   python tests/test_sql_logic.py
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd
import sqlglot

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
TESTS = ROOT / "tests"


def statements(path):
    """Split a script into statements (for scripts without PL/SQL blocks).
    Quote-aware: a ';' or '--' inside a 'text value' does not end a statement or start a comment."""
    out, cur, in_quote, i, text = [], [], False, 0, path.read_text(encoding="utf-8")
    while i < len(text):
        ch = text[i]
        if ch == "'":
            in_quote = not in_quote                      # '' (escaped quote) toggles twice: still correct
            cur.append(ch)
        elif not in_quote and text.startswith("--", i):
            i = text.find("\n", i)
            i = len(text) if i == -1 else i
            continue
        elif not in_quote and ch == ";":
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur).strip())
    return [s for s in out if s and not s.upper().startswith(("SET ", "COMMIT"))]


def to_duck(sql):
    return sqlglot.transpile(sql, read="oracle", write="duckdb")[0]


# The grading RULE of calculate_grades, as plain SQL (same steps as the PL/SQL procedure)
GRADE_SQL = """
INSERT INTO subject_result (student_id, subject_code, assignment_marks, midterm_marks, endsem_marks,
                            total_marks, grade, grade_point, result_status, any_absent)
SELECT m.student_id, m.subject_code, m.assignment_marks, m.midterm_marks, m.endsem_marks, t.total,
       CASE WHEN m.endsem_absent = 'Y' THEN 'AB' ELSE g.grade END,
       CASE WHEN m.endsem_absent = 'Y' THEN 0 ELSE g.grade_point END,
       CASE WHEN m.endsem_absent = 'Y' THEN 'FAIL' ELSE g.result_status END,
       CASE WHEN m.assignment_absent = 'Y' OR m.midterm_absent = 'Y' OR m.endsem_absent = 'Y' THEN 'Y' ELSE 'N' END
  FROM marks m
  CROSS JOIN LATERAL (SELECT COALESCE(m.assignment_marks, 0) + COALESCE(m.midterm_marks, 0)
                             + COALESCE(m.endsem_marks, 0) AS total) t
  JOIN grade_scale g ON g.min_marks = (SELECT MAX(min_marks) FROM grade_scale WHERE min_marks <= t.total)
"""

MACROS = """
CREATE MACRO fn_attendance_status(a, h) AS
  CASE WHEN h IS NULL OR h <= 0 OR a IS NULL THEN 'No data'
       WHEN a * 100 >= 75 * h THEN 'OK'
       WHEN a * 100 >= 60 * h THEN 'Low' ELSE 'Critical' END
"""


def build():
    con = duckdb.connect()
    for s in statements(SQL / "01_ddl_create_tables.sql"):
        if s.upper().startswith("CREATE SEQUENCE"):
            continue
        con.execute(to_duck(s).replace("DEFAULT CURRENT_TIMESTAMP", "DEFAULT CURRENT_DATE"))
    for name in ["02a_load_reference_data.sql", "02b_load_marks.sql", "02c_load_attendance.sql",
                 "03_seed_grade_scale.sql"]:
        for s in statements(SQL / name):
            con.execute(to_duck(s))
    con.execute(MACROS)
    con.execute(GRADE_SQL)
    for s in statements(SQL / "07_views_for_powerbi.sql"):
        con.execute(to_duck(s))
    return con


def test_every_script_parses_as_oracle_sql():
    for name in ["01_ddl_create_tables.sql", "02a_load_reference_data.sql", "02b_load_marks.sql",
                 "02c_load_attendance.sql", "02d_load_data_quality_log.sql", "03_seed_grade_scale.sql",
                 "04_constraints_indexes.sql", "06_queries_analysis.sql", "07_views_for_powerbi.sql"]:
        for s in statements(SQL / name):
            sqlglot.parse_one(s, read="oracle")           # raises an error if the syntax is wrong


def test_loaded_row_counts():
    con = build()
    counts = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("student", "subject", "marks", "attendance", "subject_result")]
    assert counts == [60, 6, 360, 1440, 360], counts


def test_subject_grades_match_python_reference():
    con = build()
    got = con.execute("SELECT student_id, subject_code, total_marks, grade, grade_point, result_status "
                      "FROM vw_fact_result ORDER BY 1, 2").df()
    want = pd.read_csv(TESTS / "expected_results_subject.csv")
    want = want.sort_values(["student_id", "subject_code"]).reset_index(drop=True)
    assert (got["total_marks"].astype(float).values == want["total_marks"].astype(float).values).all()
    assert (got["grade_point"].astype(float).values == want["grade_point"].astype(float).values).all()
    assert (got["grade"].astype(str).values == want["grade"].astype(str).values).all()
    assert (got["result_status"].astype(str).values == want["result"].astype(str).values).all()
    assert (got["grade"] == "AB").sum() == 2


def test_student_summary_matches_python_reference():
    con = build()
    got = con.execute("SELECT * FROM vw_student_summary ORDER BY student_id").df().set_index("student_id")
    want = pd.read_csv(TESTS / "expected_results_student.csv").set_index("student_id")
    for sql_col, py_col in [("overall_total", "overall_total"), ("overall_pct", "overall_pct"),
                            ("sgpa", "sgpa"), ("overall_result", "overall_result"),
                            ("attendance_pct", "attendance_pct"), ("attendance_status", "attendance_status"),
                            ("subjects_failed", "subjects_failed"), ("absent_entries", "absent_entries")]:
        g, w = got[sql_col], want[py_col]
        if g.dtype.kind in "fiu" and w.dtype.kind in "fiu":
            assert ((g.astype(float) - w.astype(float)).abs() < 0.006).all(), sql_col
        else:
            assert (g.astype(str) == w.astype(str)).all(), sql_col
    g_rank = got["rank_overall"].astype("float64").fillna(-1)
    w_rank = want["rank"].astype("float64").fillna(-1)
    assert (g_rank == w_rank).all(), "RANK() with ties does not match the reference"


def test_acceptance_views():
    con = build()
    low = con.execute("SELECT * FROM vw_low_attendance").df()
    assert len(low) == 12 and (low["attendance_pct"] < 75).all()
    assert (con.execute("SELECT attendance_status FROM vw_student_summary WHERE classes_attended*100 = 75*classes_held")
            .df()["attendance_status"] == "OK").all()
    kpi = con.execute("SELECT * FROM vw_class_kpi").df().iloc[0]
    assert kpi["total_students"] == 60 and abs(kpi["pass_rate_pct"] - 81.7) < 0.05
    top = con.execute("SELECT * FROM vw_toppers").df()
    assert top["rank_overall"].min() == 1 and (top.groupby("rank_overall").size() > 1).sum() >= 2
    assert len(con.execute("SELECT * FROM vw_subject_pass_rate").df()) == 6


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {t.__name__}: {type(e).__name__}: {str(e)[:400]}")
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    sys.exit(1 if failed else 0)
