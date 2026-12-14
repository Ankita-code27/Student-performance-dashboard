"""
reference_grades.py - an INDEPENDENT Python copy of the grading rules.

IMPORTANT: The official grade calculation in this project is the Oracle PL/SQL procedure
(Phase 3). This file exists only as a cross-check: later we compare the PL/SQL output with
this reference output, and with the 20 students you verify by hand.

Rules are exactly those in the Phase 1 plan (sections 4.2 to 4.5).
"""
import numpy as np
import pandas as pd

from config import (ABSENT_TOKEN, GRADE_SCALE, MARK_COLS, SUBJECT_MAX_TOTAL)


def grade_subject(total, endsem_absent):
    """Return (grade, grade_point, result) for one subject total."""
    if endsem_absent:
        return "AB", 0, "FAIL"          # absent in End-Sem = grade AB, fail
    for minimum, grade, point in GRADE_SCALE:
        if total >= minimum:
            return grade, point, ("FAIL" if grade == "F" else "PASS")
    return "F", 0, "FAIL"


def attendance_status(attended, held):
    """OK / Low / Critical. Uses whole-number maths, so exactly 75.00% is never misjudged."""
    if attended * 100 >= 75 * held:
        return "OK"
    if attended * 100 >= 60 * held:
        return "Low"
    return "Critical"


def compute_results(marks, subjects, attendance_monthly=None):
    """
    marks: one row per student per subject. Absent marks are empty (NaN) with *_absent = 'Y'.
    Returns (subject_results, student_summary) as DataFrames.
    """
    m = marks.copy()
    for col in MARK_COLS:
        blank_not_absent = m[col].isna() & (m[col.replace("_marks", "_absent")] != "Y")
        if blank_not_absent.any():
            raise ValueError("Blank mark that is not marked absent - never silently treated as 0.")
        m[col] = m[col].astype("float64").fillna(0)      # absent counts as 0 marks

    m["total_marks"] = m[MARK_COLS].sum(axis=1).astype(int)
    out = m.apply(lambda r: grade_subject(r["total_marks"], r["endsem_absent"] == "Y"),
                  axis=1, result_type="expand")
    m[["grade", "grade_point", "result"]] = out
    m = m.merge(subjects[["subject_code", "credits"]], on="subject_code", how="left", validate="m:1")
    m["any_absent"] = (m[[c.replace("_marks", "_absent") for c in MARK_COLS]] == "Y").any(axis=1)

    subj = m[["student_id", "subject_code", "total_marks", "grade", "grade_point", "result"]]
    subj = subj.sort_values(["student_id", "subject_code"]).reset_index(drop=True)

    g = m.groupby("student_id")
    summary = pd.DataFrame({
        "overall_total": g["total_marks"].sum(),
        "subjects": g["subject_code"].count(),
        "weighted_points": g.apply(lambda d: (d["grade_point"] * d["credits"]).sum(), include_groups=False),
        "credits": g["credits"].sum(),
        "subjects_failed": g["result"].apply(lambda s: (s == "FAIL").sum()),
        "absent_entries": g["any_absent"].sum(),
    })
    summary["overall_pct"] = (summary["overall_total"] / (summary["subjects"] * SUBJECT_MAX_TOTAL) * 100).round(2)
    summary["sgpa"] = (summary["weighted_points"] / summary["credits"]).round(2)
    summary["overall_result"] = np.where(summary["subjects_failed"] == 0, "PASS", "FAIL")
    # RANK(): ties share a rank and the next rank is skipped (90, 85, 85, 80 -> 1, 2, 2, 4)
    passed = summary["overall_result"] == "PASS"
    summary["rank"] = pd.NA
    summary.loc[passed, "rank"] = summary.loc[passed, "overall_total"].rank(method="min", ascending=False)
    summary["rank"] = summary["rank"].astype("Int64")

    if attendance_monthly is not None:
        a = attendance_monthly.groupby("student_id")[["classes_held", "classes_attended"]].sum()
        summary["classes_held"] = a["classes_held"]
        summary["classes_attended"] = a["classes_attended"]
        summary["attendance_pct"] = (a["classes_attended"] / a["classes_held"] * 100).round(2)
        summary["attendance_status"] = [attendance_status(x, y) for x, y in
                                        zip(a["classes_attended"], a["classes_held"])]
    summary = summary.drop(columns=["weighted_points", "credits"]).reset_index()
    return subj, summary
