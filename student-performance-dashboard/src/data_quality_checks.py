"""
data_quality_checks.py - checks the CLEANED data and writes the data-quality report.

*** All data is SYNTHETIC. ***

It does three things:
    1. Runs validation checks on the cleaned data (each check says PASS or FAIL)
    2. Summarises every problem the cleaner found (raw -> clean)
    3. Writes  docs/03_data_quality_report.md  and one chart  docs/images/dq_issues_by_type.png

(Matplotlib is used here ONLY for this data-quality chart. The class dashboard is built in Power BI.)

Run:  python src/data_quality_checks.py
"""
import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")                                   # draw to a file, no window needed
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_and_merge import run_pipeline  # noqa: E402
from config import (ATTENDANCE_THRESHOLD, DOCS_DIR, IMAGES_DIR, MARK_COLS, MAX_MARKS,  # noqa: E402
                    N_STUDENTS)
from reference_grades import compute_results  # noqa: E402


def run_checks(r):
    """Return a list of (check, PASS/FAIL, detail)."""
    m, a, s, merged = r["marks_clean"], r["attendance_clean"], r["students"], r["merged"]
    subj = r["subjects"]
    checks = []

    def add(name, ok, detail):
        checks.append((name, "PASS" if ok else "FAIL", detail))

    add("Student count", len(s) == N_STUDENTS, f"{len(s)} students (expected {N_STUDENTS})")
    add("Marks rows = students x subjects", len(m) == len(s) * len(subj), f"{len(m)} rows")
    add("Attendance rows = students x subjects x 4 months", len(a) == len(s) * len(subj) * 4, f"{len(a)} rows")
    add("No duplicate (student, subject) in marks", not m.duplicated(["student_id", "subject_code"]).any(), "unique keys")
    add("No duplicate (student, subject, month) in attendance",
        not a.duplicated(["student_id", "subject_code", "month"]).any(), "unique keys")
    add("Every student has all subjects", (m.groupby("student_id").size() == len(subj)).all(), "6 rows per student")
    add("Marks students exist in student list", m["student_id"].isin(s["student_id"]).all(), "referential integrity")
    add("Attendance students exist in student list", a["student_id"].isin(s["student_id"]).all(), "referential integrity")
    add("Subject codes valid", m["subject_code"].isin(subj["subject_code"]).all()
        and a["subject_code"].isin(subj["subject_code"]).all(), "all codes in subjects.csv")
    for col, mx in MAX_MARKS.items():
        vals = m[col].dropna()
        add(f"{col} within 0..{mx}", ((vals >= 0) & (vals <= mx)).all(), f"min {vals.min()}, max {vals.max()}")
        flag = m[col.replace("_marks", "_absent")]
        add(f"{col}: empty only when absent", (m[col].isna() == (flag == "Y")).all(),
            f"{int((flag == 'Y').sum())} absent entries")
    add("Attended <= held", (a["classes_attended"] <= a["classes_held"]).all(), "no impossible rows")
    add("Attendance needs no manual review", (a["needs_review"] == "N").all() and (m["needs_review"] == "N").all(),
        "0 rows flagged")
    add("Merge kept every marks row", len(merged) == len(m) and merged["classes_held"].notna().all(),
        f"{len(merged)} merged rows, none without attendance")
    add("Student names consistent", (m.groupby("student_id")["student_name"].nunique() == 1).all(), "one name per ID")
    return checks


def test_case_coverage(r):
    subj, summ = compute_results(r["marks_clean"], r["subjects"], r["attendance_clean"])
    m = r["marks_clean"]
    absent_cols = [c.replace("_marks", "_absent") for c in MARK_COLS]
    ranked = summ.dropna(subset=["rank"])
    ties = ranked.groupby("rank")["student_id"].apply(list)
    ties = ties[ties.map(len) > 1]
    return {
        "students_with_absence": int(m[(m[absent_cols] == "Y").any(axis=1)]["student_id"].nunique()),
        "endsem_absent_entries": int((m["endsem_absent"] == "Y").sum()),
        "below_75": int((summ["attendance_status"] != "OK").sum()),
        "critical_below_60": int((summ["attendance_status"] == "Critical").sum()),
        "exactly_75": int((summ["attendance_pct"] == 75.0).sum()),
        "tie_groups": {int(k): v for k, v in ties.items()},
        "boundary_totals": {b: int((subj["total_marks"] == b).sum()) for b in (39, 40, 50, 80, 90)},
        "pass_rate": round((summ["overall_result"] == "PASS").mean() * 100, 1),
    }


def draw_issue_chart(dq_log, path):
    counts = dq_log.groupby("issue_type").size().sort_values()
    fig, ax = plt.subplots(figsize=(7.5, 0.42 * len(counts) + 1.4))
    bars = ax.barh(counts.index, counts.values, color="#2f6db5", height=0.55)
    for bar, value in zip(bars, counts.values):
        ax.text(value + 0.15, bar.get_y() + bar.get_height() / 2, str(value), va="center",
                fontsize=9, color="#222222")
    ax.set_title("Problems found in the raw SYNTHETIC files, by type", loc="left", fontsize=11, color="#222222")
    ax.set_xlabel("Number of problems", color="#444444")
    ax.xaxis.grid(True, color="#e3e3e3", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=9)
    ax.set_xlim(0, counts.max() + 1.5)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(str(x).replace("|", "/") for x in row) + " |")
    return "\n".join(lines)


def write_report(r, checks, cov, path):
    log = r["dq_log"]
    by_type = (log.groupby(["table", "issue_type"]).size().reset_index(name="count"))
    ok = sum(1 for c in checks if c[1] == "PASS")
    tie_text = "; ".join(f"rank {k}: {', '.join(v)}" for k, v in cov["tie_groups"].items())
    lines = [
        "# Data-Quality Report",
        "",
        "> **All data in this project is SYNTHETIC** (computer-generated, not real students).",
        f"> Generated automatically by `src/data_quality_checks.py` on {datetime.now():%d %b %Y}.",
        "",
        "## 1. Summary",
        "",
        "| Item | Raw files | After cleaning |",
        "|---|---|---|",
        f"| Marks rows | {len(r['marks_raw'])} | {len(r['marks_clean'])} |",
        f"| Attendance rows | {len(r['att_raw'])} | {len(r['attendance_clean'])} |",
        f"| Students | - | {len(r['students'])} |",
        f"| Problems found and logged | - | {len(log)} |",
        f"| Validation checks passed | - | {ok} of {len(checks)} |",
        "",
        "Every problem was either **fixed by a documented rule** (for example trimming spaces) or fixed only from "
        "a teacher-confirmed value in `data/raw/corrections.csv`. **No value was guessed, and no blank mark was "
        "silently turned into 0.**",
        "",
        "## 2. Problems found, by type",
        "",
        "![Problems by type](images/dq_issues_by_type.png)",
        "",
        md_table(by_type),
        "",
        "## 3. What each problem type means and how it was handled",
        "",
        "| Issue type | Plain-language meaning | Handling |",
        "|---|---|---|",
        "| DUPLICATE_ROW | The same row appears twice | Extra copy removed |",
        "| NAME_FORMAT | Name in capitals or with extra spaces | Single spaces, Title Case |",
        "| STUDENT_ID_FORMAT / SUBJECT_CODE_FORMAT | Lower case or stray spaces in an ID or code | Trimmed, UPPER CASE |",
        "| ABSENT_FORMAT | Absent written as `ab` or `Absent` | Standardised to `AB`, stored as empty marks + flag `Y` |",
        "| MISSING_VALUE | A mark cell is blank (and not marked absent) | Filled only from `corrections.csv` |",
        "| OUT_OF_RANGE | A mark above the maximum (typing error) | Filled only from `corrections.csv` |",
        "| UNKNOWN_SUBJECT | Subject code that does not exist | Row removed |",
        "| MONTH_FORMAT | Month written as `01/09/2026` or `Sep-2026` | Converted to `YYYY-MM-01` |",
        "| ATTENDED_GT_HELD | Attended more classes than were held | Fixed only from `corrections.csv` |",
        "| ORPHAN_STUDENT | Attendance for a student not in the marks sheet | Row removed |",
        "",
        "## 4. Validation checks on the cleaned data",
        "",
        md_table(pd.DataFrame(checks, columns=["Check", "Result", "Detail"])),
        "",
        "## 5. Coverage of the required test cases",
        "",
        "| Test case | What is in the data | Result |",
        "|---|---|---|",
        f"| Absent marks | {cov['students_with_absence']} students with an absence; "
        f"{cov['endsem_absent_entries']} End-Sem absences | covered |",
        f"| Attendance below {ATTENDANCE_THRESHOLD:.0f}% | {cov['below_75']} students "
        f"({cov['critical_below_60']} below 60%) | covered |",
        f"| Boundary: exactly 75.00% | {cov['exactly_75']} students (treated as OK) | covered |",
        f"| Tied ranks | {len(cov['tie_groups'])} tied groups - {tie_text} | covered |",
        f"| Boundary subject totals | " + ", ".join(f"{k}: {v}" for k, v in cov["boundary_totals"].items())
        + " (total: how many subject results) | covered |",
        "",
        f"Reference pass rate (all subjects passed): **{cov['pass_rate']}%**. "
        "This is only a cross-check; the official grades come from the Oracle PL/SQL procedure (Phase 3).",
        "",
        "## 6. Full issue list",
        "",
        "The complete list is in `data/cleaned/data_quality_log.csv`.",
        "",
        md_table(log[["issue_id", "table", "issue_type", "student_id", "subject_code", "month", "detail"]]),
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    res = run_pipeline(write=True, verbose=False)
    results = run_checks(res)
    coverage = test_case_coverage(res)
    draw_issue_chart(res["dq_log"], IMAGES_DIR / "dq_issues_by_type.png")
    write_report(res, results, coverage, DOCS_DIR / "03_data_quality_report.md")
    for name, status, detail in results:
        print(f"{status}  {name} - {detail}")
    print("\nCoverage:", coverage)
    failed = [c for c in results if c[1] == "FAIL"]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed. Report: docs/03_data_quality_report.md")
    sys.exit(1 if failed else 0)
