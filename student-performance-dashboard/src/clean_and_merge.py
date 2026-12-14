"""
clean_and_merge.py - cleans the raw marks and raw attendance, then MERGES them.

*** All data is SYNTHETIC. ***

Steps (the same order the notebook shows):
    1. Load the raw CSV files (everything read as text, so nothing is silently changed)
    2. Clean marks      : fix text formats, remove duplicates, spot blanks / impossible values
    3. Clean attendance : fix month formats, remove duplicates and orphans, spot attended > held
    4. Merge            : join marks + attendance on (student_id, subject_code)
    5. Save clean files + a data-quality log (a list of every problem found and what we did)

GOLDEN RULES
    * A blank mark is NOT zero. We never guess. A blank or impossible value is fixed ONLY from
      data/raw/corrections.csv (teacher-confirmed). If no correction exists, the row is flagged
      needs_review = 'Y' and left empty.
    * "AB" (absent) is not a missing value. It is stored as empty marks + absent flag 'Y'.

Run:  python src/clean_and_merge.py
"""
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (ABSENT_TOKEN, ATTENDANCE_THRESHOLD, CLEAN_DIR, DATA_SOURCE, MARK_COLS,  # noqa: E402
                    MAX_MARKS, RAW_DIR)

ABSENT_ALIASES = {"ab", "a", "abs", "absent"}            # all spellings we accept for "absent"
MONTH_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%b-%Y", "%B-%Y"]
LOG_COLUMNS = ["table", "issue_type", "student_id", "subject_code", "month", "field",
               "raw_value", "detail", "action_taken"]


# ----------------------------------------------------------------------------- the data-quality log
class DQLog:
    """A simple notebook where we write down every problem we find."""

    def __init__(self):
        self.rows = []

    def add(self, table, issue_type, detail, action, student_id="", subject_code="",
            month="", field="", raw_value=""):
        self.rows.append(dict(table=table, issue_type=issue_type, student_id=student_id,
                              subject_code=subject_code, month=month, field=field,
                              raw_value=raw_value, detail=detail, action_taken=action))

    def to_frame(self):
        df = pd.DataFrame(self.rows, columns=LOG_COLUMNS)
        df.insert(0, "issue_id", [f"DQ{i:03d}" for i in range(1, len(df) + 1)])
        df["data_source"] = DATA_SOURCE
        return df


# ----------------------------------------------------------------------------- 1. load
def read_text_csv(path):
    """Read a CSV with every column as text and no automatic NaN conversion."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def load_raw(raw_dir=RAW_DIR):
    return (read_text_csv(raw_dir / "raw_marks.csv"),
            read_text_csv(raw_dir / "raw_attendance.csv"),
            read_text_csv(raw_dir / "subjects.csv"),
            read_text_csv(raw_dir / "corrections.csv"))


# ----------------------------------------------------------------------------- 2. clean marks
def clean_marks(marks_raw, subjects, corrections, log):
    raw = marks_raw.copy()
    norm = pd.DataFrame(index=raw.index)
    norm["student_id"] = raw["student_id"].str.strip().str.upper()
    norm["student_name"] = raw["student_name"].map(lambda s: " ".join(s.split()).title())
    norm["section"] = raw["section"].str.strip().str.upper()
    norm["subject_code"] = raw["subject_code"].str.strip().str.upper()
    for col in MARK_COLS:
        s = raw[col].str.strip()
        norm[col] = s.where(~s.str.lower().isin(ABSENT_ALIASES), ABSENT_TOKEN)
    norm["data_source"] = raw["data_source"].str.strip()

    # --- exact duplicate rows
    dup = norm.duplicated(keep="first")
    for idx in norm.index[dup]:
        log.add("marks", "DUPLICATE_ROW", "Exact duplicate row", "Removed the extra copy",
                norm.at[idx, "student_id"], norm.at[idx, "subject_code"])
    norm = norm[~dup]
    raw = raw.loc[norm.index]

    # --- text-format problems (logged once per kept row)
    for idx in norm.index:
        sid, code = norm.at[idx, "student_id"], norm.at[idx, "subject_code"]
        if raw.at[idx, "student_id"] != sid:
            log.add("marks", "STUDENT_ID_FORMAT", f"'{raw.at[idx, 'student_id']}' -> '{sid}'",
                    "Standardised (trim spaces, UPPER CASE)", sid, code, raw_value=raw.at[idx, "student_id"])
        if raw.at[idx, "subject_code"] != code:
            log.add("marks", "SUBJECT_CODE_FORMAT", f"'{raw.at[idx, 'subject_code']}' -> '{code}'",
                    "Standardised (trim spaces, UPPER CASE)", sid, code, raw_value=raw.at[idx, "subject_code"])
        if raw.at[idx, "student_name"] != norm.at[idx, "student_name"]:
            log.add("marks", "NAME_FORMAT",
                    f"'{raw.at[idx, 'student_name']}' -> '{norm.at[idx, 'student_name']}'",
                    "Standardised (single spaces, Title Case)", sid, code, raw_value=raw.at[idx, "student_name"])
        for col in MARK_COLS:
            if norm.at[idx, col] == ABSENT_TOKEN and raw.at[idx, col].strip() != ABSENT_TOKEN:
                log.add("marks", "ABSENT_FORMAT", f"Absent written as '{raw.at[idx, col]}'",
                        "Standardised to 'AB'", sid, code, field=col, raw_value=raw.at[idx, col])

    # --- same student + subject twice with different values
    conflict = norm.duplicated(["student_id", "subject_code"], keep="first")
    for idx in norm.index[conflict]:
        log.add("marks", "CONFLICTING_DUPLICATE", "Same student and subject with different marks",
                "Kept the first row, dropped this one - NEEDS HUMAN CHECK",
                norm.at[idx, "student_id"], norm.at[idx, "subject_code"])
    norm = norm[~conflict]

    # --- subject must exist in subjects.csv
    unknown = ~norm["subject_code"].isin(subjects["subject_code"])
    for idx in norm.index[unknown]:
        log.add("marks", "UNKNOWN_SUBJECT", "Subject code not in subjects.csv", "Removed the row",
                norm.at[idx, "student_id"], norm.at[idx, "subject_code"])
    norm = norm[~unknown]

    # --- sections must be A or B
    for idx in norm.index[~norm["section"].isin(["A", "B"])]:
        log.add("marks", "INVALID_SECTION", f"Section '{norm.at[idx, 'section']}' is not A or B",
                "Kept; needs human check", norm.at[idx, "student_id"], norm.at[idx, "subject_code"])

    # --- marks: absent / blank / not a number / outside 0..max
    out = norm.copy()
    problems = []                                            # (row, column, issue_type, raw_value)
    for col, mx in MAX_MARKS.items():
        s = norm[col]
        is_abs = s == ABSENT_TOKEN
        blank = s == ""
        num = pd.to_numeric(s.where(~(is_abs | blank)), errors="coerce").astype("float64")
        bad_text = ~(is_abs | blank) & num.isna()
        too_big = num.notna() & ((num < 0) | (num > mx))
        out[col] = num.where(~too_big)
        out[col.replace("_marks", "_absent")] = np.where(is_abs, "Y", "N")
        problems += [(i, col, "MISSING_VALUE", "") for i in out.index[blank]]
        problems += [(i, col, "INVALID_VALUE", s[i]) for i in out.index[bad_text]]
        problems += [(i, col, "OUT_OF_RANGE", s[i]) for i in out.index[too_big]]

    # --- fix problems ONLY from the teacher-confirmed corrections file
    fixes = {(r.student_id, r.subject_code, r.field): r
             for r in corrections[corrections["table"] == "marks"].itertuples()}
    out["needs_review"] = "N"
    for idx, col, issue, raw_value in problems:
        sid, code = out.at[idx, "student_id"], out.at[idx, "subject_code"]
        fix = fixes.get((sid, code, col))
        value = float(fix.corrected_value) if fix is not None else np.nan
        if fix is not None and 0 <= value <= MAX_MARKS[col]:
            out.at[idx, col] = value
            action = f"Corrected to {int(value)} from corrections.csv ({fix.reason})"
        else:
            out.at[idx, "needs_review"] = "Y"
            action = "No valid confirmed correction: left empty, row flagged needs_review"
        detail = {"MISSING_VALUE": "Mark cell is blank and not marked absent",
                  "INVALID_VALUE": "Mark is not a number",
                  "OUT_OF_RANGE": f"Mark {raw_value} is outside 0 to {MAX_MARKS[col]}"}[issue]
        log.add("marks", issue, detail, action, sid, code, field=col, raw_value=raw_value)

    for col in MARK_COLS:                                    # whole numbers -> integer type
        vals = out[col].dropna()
        out[col] = out[col].astype("Int64") if (vals % 1 == 0).all() else out[col]

    cols = (["student_id", "student_name", "section", "subject_code"] + MARK_COLS +
            [c.replace("_marks", "_absent") for c in MARK_COLS] + ["needs_review", "data_source"])
    out = out[cols].sort_values(["student_id", "subject_code"]).reset_index(drop=True)

    # --- one student = one name and one section
    students = out.groupby("student_id").agg(student_name=("student_name", "first"),
                                             section=("section", "first"),
                                             n_names=("student_name", "nunique"),
                                             n_sections=("section", "nunique")).reset_index()
    for r in students[(students["n_names"] > 1) | (students["n_sections"] > 1)].itertuples():
        log.add("marks", "INCONSISTENT_STUDENT", "Student has more than one name or section",
                "Kept the first value - needs human check", r.student_id)
    students = students[["student_id", "student_name", "section"]].assign(data_source=DATA_SOURCE)
    return out, students


# ----------------------------------------------------------------------------- 3. clean attendance
def parse_month(text):
    """Turn '2026-09-01', '01/09/2026' or 'Sep-2026' into ('2026-09-01', format used)."""
    for fmt in MONTH_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).strftime("%Y-%m-01"), fmt
        except ValueError:
            continue
    return None, None


def clean_attendance(att_raw, valid_students, subjects, corrections, log):
    raw = att_raw.copy()
    parsed = raw["month"].map(parse_month)
    norm = pd.DataFrame(index=raw.index)
    norm["student_id"] = raw["student_id"].str.strip().str.upper()
    norm["subject_code"] = raw["subject_code"].str.strip().str.upper()
    norm["month"] = parsed.map(lambda t: t[0])
    norm["classes_held"] = raw["classes_held"].str.strip()
    norm["classes_attended"] = raw["classes_attended"].str.strip()
    norm["data_source"] = raw["data_source"].str.strip()
    month_fmt = parsed.map(lambda t: t[1])

    bad_month = norm["month"].isna()
    for idx in norm.index[bad_month]:
        log.add("attendance", "INVALID_MONTH", f"Cannot read month '{raw.at[idx, 'month']}'",
                "Removed the row", norm.at[idx, "student_id"], norm.at[idx, "subject_code"],
                raw_value=raw.at[idx, "month"])
    norm = norm[~bad_month]

    dup = norm.duplicated(keep="first")
    for idx in norm.index[dup]:
        log.add("attendance", "DUPLICATE_ROW", "Exact duplicate row", "Removed the extra copy",
                norm.at[idx, "student_id"], norm.at[idx, "subject_code"], norm.at[idx, "month"])
    norm = norm[~dup]

    for idx in norm.index:
        sid, code, mon = norm.at[idx, "student_id"], norm.at[idx, "subject_code"], norm.at[idx, "month"]
        if month_fmt[idx] != "%Y-%m-%d":
            log.add("attendance", "MONTH_FORMAT", f"Month '{raw.at[idx, 'month']}' -> '{mon}'",
                    "Converted to YYYY-MM-01", sid, code, mon, raw_value=raw.at[idx, "month"])
        if raw.at[idx, "student_id"] != sid:
            log.add("attendance", "STUDENT_ID_FORMAT", f"'{raw.at[idx, 'student_id']}' -> '{sid}'",
                    "Standardised", sid, code, mon, raw_value=raw.at[idx, "student_id"])
        if raw.at[idx, "subject_code"] != code:
            log.add("attendance", "SUBJECT_CODE_FORMAT", f"'{raw.at[idx, 'subject_code']}' -> '{code}'",
                    "Standardised", sid, code, mon, raw_value=raw.at[idx, "subject_code"])

    conflict = norm.duplicated(["student_id", "subject_code", "month"], keep="first")
    for idx in norm.index[conflict]:
        log.add("attendance", "CONFLICTING_DUPLICATE", "Same student, subject and month with different numbers",
                "Kept the first row - NEEDS HUMAN CHECK", norm.at[idx, "student_id"],
                norm.at[idx, "subject_code"], norm.at[idx, "month"])
    norm = norm[~conflict]

    orphan = ~norm["student_id"].isin(valid_students)
    for idx in norm.index[orphan]:
        log.add("attendance", "ORPHAN_STUDENT", "Student not present in the marks sheet",
                "Removed the row", norm.at[idx, "student_id"], norm.at[idx, "subject_code"], norm.at[idx, "month"])
    norm = norm[~orphan]
    unknown = ~norm["subject_code"].isin(subjects["subject_code"])
    for idx in norm.index[unknown]:
        log.add("attendance", "UNKNOWN_SUBJECT", "Subject code not in subjects.csv", "Removed the row",
                norm.at[idx, "student_id"], norm.at[idx, "subject_code"], norm.at[idx, "month"])
    norm = norm[~unknown]

    out = norm.copy()
    out["classes_held"] = pd.to_numeric(norm["classes_held"], errors="coerce").astype("float64")
    out["classes_attended"] = pd.to_numeric(norm["classes_attended"], errors="coerce").astype("float64")
    fixes = {(r.student_id, r.subject_code, r.month, r.field): r
             for r in corrections[corrections["table"] == "attendance"].itertuples()}
    out["needs_review"] = "N"
    for idx in out.index:
        h, a = out.at[idx, "classes_held"], out.at[idx, "classes_attended"]
        issue = None
        if np.isnan(h) or np.isnan(a):
            issue, detail = "INVALID_VALUE", "Classes held or attended is not a number"
        elif h <= 0 or a < 0:
            issue, detail = "INVALID_VALUE", f"Impossible numbers (held={h:.0f}, attended={a:.0f})"
        elif a > h:
            issue, detail = "ATTENDED_GT_HELD", f"Attended {a:.0f} but only {h:.0f} classes held"
        if issue is None:
            continue
        sid, code, mon = out.at[idx, "student_id"], out.at[idx, "subject_code"], out.at[idx, "month"]
        fix = fixes.get((sid, code, mon, "classes_attended"))
        held_ok = not np.isnan(h) and h > 0
        if fix is not None and held_ok and 0 <= float(fix.corrected_value) <= h:
            out.at[idx, "classes_attended"] = float(fix.corrected_value)
            action = f"Corrected to {int(float(fix.corrected_value))} from corrections.csv ({fix.reason})"
        else:
            out.at[idx, "classes_attended"] = np.nan
            out.at[idx, "needs_review"] = "Y"
            action = "No valid confirmed correction: left empty, row flagged needs_review"
        log.add("attendance", issue, detail, action, sid, code, mon, "classes_attended",
                raw_value=str(norm.at[idx, "classes_attended"]))

    out["classes_held"] = out["classes_held"].astype("Int64")
    out["classes_attended"] = out["classes_attended"].astype("Int64")
    out = out[["student_id", "subject_code", "month", "classes_held", "classes_attended",
               "needs_review", "data_source"]]
    return out.sort_values(["student_id", "subject_code", "month"]).reset_index(drop=True)


# ----------------------------------------------------------------------------- 4. merge
def merge_marks_attendance(marks_clean, subjects, att_clean, log):
    """One row per student per subject: marks + that subject's total attendance."""
    totals = (att_clean.groupby(["student_id", "subject_code"])[["classes_held", "classes_attended"]]
              .sum().reset_index())
    totals["attendance_pct"] = (totals["classes_attended"] / totals["classes_held"] * 100).round(2)
    merged = (marks_clean
              .merge(subjects[["subject_code", "subject_name", "credits"]], on="subject_code",
                     how="left", validate="m:1")
              .merge(totals, on=["student_id", "subject_code"], how="left", validate="1:1"))
    for r in merged[merged["classes_held"].isna()].itertuples():
        log.add("merge", "NO_ATTENDANCE_RECORD", "Marks exist but no attendance rows",
                "Left empty - needs human check", r.student_id, r.subject_code)
    first = ["student_id", "student_name", "section", "subject_code", "subject_name", "credits"]
    rest = [c for c in merged.columns if c not in first + ["data_source"]]
    return merged[first + rest + ["data_source"]]


def low_attendance_students(students, att_clean, threshold=ATTENDANCE_THRESHOLD):
    """Overall attendance per student (total attended / total held) and the low-attendance list."""
    t = att_clean.groupby("student_id")[["classes_held", "classes_attended"]].sum().reset_index()
    t["attendance_pct"] = (t["classes_attended"] / t["classes_held"] * 100).round(2)
    # whole-number comparison: exactly 75.00% counts as OK
    t["below_threshold"] = t["classes_attended"] * 100 < threshold * t["classes_held"]
    t["attendance_status"] = np.select(
        [~t["below_threshold"], t["classes_attended"] * 100 >= 60 * t["classes_held"]],
        ["OK", "Low"], default="Critical")
    t = t.merge(students[["student_id", "student_name", "section"]], on="student_id", how="left")
    low = t[t["below_threshold"]].sort_values("attendance_pct").reset_index(drop=True)
    cols = ["student_id", "student_name", "section", "classes_held", "classes_attended",
            "attendance_pct", "attendance_status"]
    return low[cols].assign(data_source=DATA_SOURCE), t


# ----------------------------------------------------------------------------- 5. run everything
def run_pipeline(write=True, verbose=True, raw_dir=RAW_DIR, clean_dir=CLEAN_DIR):
    log = DQLog()
    marks_raw, att_raw, subjects, corrections = load_raw(raw_dir)
    subjects_clean = subjects.copy()
    for col in ["credits", "max_assignment", "max_midterm", "max_endsem", "max_total"]:
        subjects_clean[col] = pd.to_numeric(subjects_clean[col]).astype(int)   # numbers, not text
    marks_clean, students = clean_marks(marks_raw, subjects_clean, corrections, log)
    att_clean = clean_attendance(att_raw, set(students["student_id"]), subjects_clean, corrections, log)
    merged = merge_marks_attendance(marks_clean, subjects_clean, att_clean, log)
    low, per_student = low_attendance_students(students, att_clean)
    dq_log = log.to_frame()

    result = dict(marks_raw=marks_raw, att_raw=att_raw, subjects=subjects_clean, students=students,
                  marks_clean=marks_clean, attendance_clean=att_clean, merged=merged,
                  low_attendance=low, attendance_per_student=per_student, dq_log=dq_log)
    if write:
        clean_dir.mkdir(parents=True, exist_ok=True)
        merged.to_csv(clean_dir / "marks_attendance_clean.csv", index=False)
        students.to_csv(clean_dir / "students_clean.csv", index=False)
        subjects_clean.to_csv(clean_dir / "subjects_clean.csv", index=False)
        marks_clean.to_csv(clean_dir / "marks_clean.csv", index=False)
        att_clean.to_csv(clean_dir / "attendance_monthly_clean.csv", index=False)
        low.to_csv(clean_dir / "low_attendance_students.csv", index=False)
        dq_log.to_csv(clean_dir / "data_quality_log.csv", index=False)
    if verbose:
        print("Cleaning finished (all data SYNTHETIC)")
        print(f"  marks rows      : {len(marks_raw)} raw -> {len(marks_clean)} clean")
        print(f"  attendance rows : {len(att_raw)} raw -> {len(att_clean)} clean")
        print(f"  students        : {len(students)} | merged rows: {len(merged)}")
        print(f"  issues logged   : {len(dq_log)}")
        print(dq_log.groupby(["table", "issue_type"]).size().to_string())
        print(f"  low-attendance students (< {ATTENDANCE_THRESHOLD:.0f}%): {len(low)}")
        if write:
            print(f"  files written to: {clean_dir}")
    return result


if __name__ == "__main__":
    run_pipeline()
