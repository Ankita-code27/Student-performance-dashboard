"""
test_cleaning.py - automatic checks for the Python cleaning step (all data SYNTHETIC).

How it works: the generator kept an ANSWER KEY (tests/truth_*.csv). We run the cleaner on the
messy raw files and check that it gives back exactly the answer key, and that every deliberately
planted problem was found.

Run:   python tests/test_cleaning.py        (or:  pytest tests)
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from clean_and_merge import read_text_csv, run_pipeline  # noqa: E402
from config import TESTS_DIR  # noqa: E402
from reference_grades import compute_results  # noqa: E402

_cache = {}


def result():
    if "r" not in _cache:
        _cache["r"] = run_pipeline(write=False, verbose=False)
    return _cache["r"]


def as_text(df, cols, keys):
    text = df[cols].astype(str).replace({"<NA>": "", "nan": ""}).fillna("")   # empty cell = ""
    return text.sort_values(keys).reset_index(drop=True)


def test_row_counts():
    r = result()
    assert len(r["marks_clean"]) == 360, "60 students x 6 subjects"
    assert len(r["attendance_clean"]) == 1440, "60 x 6 x 4 months"
    assert len(r["students"]) == 60
    assert len(r["merged"]) == 360


def test_marks_equal_answer_key():
    truth = read_text_csv(TESTS_DIR / "truth_marks.csv")
    cols = ["student_id", "subject_code", "assignment_marks", "midterm_marks", "endsem_marks",
            "assignment_absent", "midterm_absent", "endsem_absent"]
    got = r_text(result()["marks_clean"], cols)
    want = truth[cols].sort_values(["student_id", "subject_code"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(got, want)


def r_text(df, cols):
    return as_text(df, cols, ["student_id", "subject_code"] + (["month"] if "month" in cols else []))


def test_attendance_equal_answer_key():
    truth = read_text_csv(TESTS_DIR / "truth_attendance.csv")
    cols = ["student_id", "subject_code", "month", "classes_held", "classes_attended"]
    got = r_text(result()["attendance_clean"], cols)
    want = truth[cols].sort_values(["student_id", "subject_code", "month"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(got, want)


def test_every_injected_issue_was_found_exactly_once():
    injected = pd.read_csv(TESTS_DIR / "injected_issues.csv").groupby(["table", "issue_type"]).size()
    found = result()["dq_log"].groupby(["table", "issue_type"]).size()
    pd.testing.assert_series_equal(found.sort_index(), injected.sort_index(), check_names=False)


def test_nothing_left_unresolved():
    r = result()
    assert (r["marks_clean"]["needs_review"] == "N").all()
    assert (r["attendance_clean"]["needs_review"] == "N").all()


def test_attended_never_above_held():
    a = result()["attendance_clean"]
    assert (a["classes_attended"] <= a["classes_held"]).all()


def test_absent_is_not_zero():
    m = result()["marks_clean"]
    for col in ["assignment", "midterm", "endsem"]:
        absent = m[f"{col}_absent"] == "Y"
        assert m.loc[absent, f"{col}_marks"].isna().all(), "absent marks must stay empty, not 0"
        assert m.loc[~absent, f"{col}_marks"].notna().all()


def test_planted_test_cases_exist():
    r = result()
    subj, summ = compute_results(r["marks_clean"], r["subjects"], r["attendance_clean"])
    m = r["marks_clean"]
    absent_students = m[(m[["assignment_absent", "midterm_absent", "endsem_absent"]] == "Y").any(axis=1)]
    assert absent_students["student_id"].nunique() >= 6
    assert (m["endsem_absent"] == "Y").sum() >= 2
    assert (summ["attendance_status"] != "OK").sum() >= 8
    assert (summ["attendance_status"] == "Critical").sum() >= 2
    assert (summ["attendance_pct"] == 75.0).sum() >= 1
    assert (summ.loc[summ["attendance_pct"] == 75.0, "attendance_status"] == "OK").all()
    ranked = summ.dropna(subset=["rank"])
    assert (ranked.groupby("rank").size() > 1).sum() >= 2, "need at least two tied rank groups"
    for boundary in (39, 40, 50, 80, 90):
        assert (subj["total_marks"] == boundary).any(), f"no subject total of {boundary}"


def test_cleaner_ranking_matches_generator_reference():
    r = result()
    _, summ = compute_results(r["marks_clean"], r["subjects"], r["attendance_clean"])
    want = pd.read_csv(TESTS_DIR / "expected_results_student.csv")
    got = summ.set_index("student_id")
    want = want.set_index("student_id")
    for col in ["overall_total", "overall_pct", "sgpa", "overall_result", "attendance_pct", "attendance_status"]:
        assert (got[col].astype(str) == want[col].astype(str)).all(), col
    assert (got["rank"].astype("float64").fillna(-1) == want["rank"].astype("float64").fillna(-1)).all()


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {t.__name__}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    sys.exit(1 if failed else 0)
