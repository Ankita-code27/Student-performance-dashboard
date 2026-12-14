"""
generate_synthetic_data.py - creates the SYNTHETIC raw dataset for the project.

*** EVERYTHING THIS SCRIPT PRODUCES IS SYNTHETIC. No real student is represented. ***
Names are random first-name + last-name combinations.

What it writes
--------------
data/raw/raw_marks.csv        messy marks sheet (what a teacher might hand over)
data/raw/raw_attendance.csv   messy attendance register
data/raw/subjects.csv         the 6 subjects
data/raw/corrections.csv      teacher-confirmed fixes for blank / impossible values
tests/truth_marks.csv         the CORRECT marks (answer key for testing the cleaner)
tests/truth_attendance.csv    the CORRECT attendance (answer key)
tests/injected_issues.csv     list of every deliberate mess added to the raw files
tests/expected_results_*.csv  reference grades / ranks (cross-check for Oracle in Phase 3/5)

Run:  python src/generate_synthetic_data.py
The seed is fixed, so every run produces exactly the same files.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (ABSENT_TOKEN, DATA_SOURCE, MARK_COLS, MAX_MARKS, MONTHS, N_STUDENTS,  # noqa: E402
                    RAW_DIR, SEED, SUBJECTS, TESTS_DIR)
from reference_grades import compute_results  # noqa: E402

FIRST = ["Aarav", "Vivaan", "Aditya", "Arjun", "Reyansh", "Krishna", "Ishaan", "Rohan", "Kabir", "Dhruv",
         "Ananya", "Diya", "Saanvi", "Aadhya", "Myra", "Kiara", "Meera", "Riya", "Isha", "Navya",
         "Pooja", "Neha", "Tanvi", "Sneha", "Varun", "Karan", "Nikhil", "Siddharth", "Harsh", "Priya"]
LAST = ["Sharma", "Verma", "Gupta", "Singh", "Kumar", "Patel", "Mehta", "Joshi", "Nair", "Iyer",
        "Reddy", "Rao", "Das", "Bose", "Khanna", "Malhotra", "Chopra", "Saxena", "Mishra", "Tiwari"]

rng = np.random.default_rng(SEED)
N = N_STUDENTS
N_SUBJ = len(SUBJECTS)
N_MONTH = len(MONTHS)
COMP_MAX = np.array([MAX_MARKS[c] for c in MARK_COLS])           # [20, 30, 50]
subject_codes = [s["subject_code"] for s in SUBJECTS]
credits = np.array([s["credits"] for s in SUBJECTS])

# ------------------------------------------------------------------ 1. students
student_ids = [f"S{i:03d}" for i in range(1, N + 1)]
sections = ["A"] * (N // 2) + ["B"] * (N - N // 2)
combo = rng.choice(len(FIRST) * len(LAST), N, replace=False)
names = [f"{FIRST[c // len(LAST)]} {LAST[c % len(LAST)]}" for c in combo]
ability = np.clip(rng.normal(0.66, 0.15, N), 0.28, 0.97)         # how strong each student is

# ------------------------------------------------------------------ 2. marks
marks = np.zeros((N, N_SUBJ, 3), dtype=int)                      # [student, subject, component]
absent = np.zeros((N, N_SUBJ, 3), dtype=bool)
for i in range(N):
    for j in range(N_SUBJ):
        frac = np.clip(ability[i] + rng.normal(0, 0.07), 0.2, 1.0)
        vals = frac * COMP_MAX + rng.normal(0, 0.04, 3) * COMP_MAX
        marks[i, j] = np.clip(np.rint(vals), 0, COMP_MAX)


def student_totals():
    return marks.sum(axis=(1, 2))


def passes_all():
    return (marks.sum(axis=2) >= 40).all(axis=1) & (~absent[:, :, 2].any(axis=1))


def add_points(i, k):
    """Add k marks to student i, one at a time, wherever there is room."""
    while k > 0:
        j, c = rng.integers(N_SUBJ), rng.integers(3)
        if marks[i, j, c] < COMP_MAX[c]:
            marks[i, j, c] += 1
            k -= 1


# --- 2a. TEST CASE: tied ranks (two pairs of passing students with the SAME overall total)
tot = student_totals()
order = [i for i in np.argsort(-tot, kind="stable") if passes_all()[i]]
tie_pairs = [(order[1], order[2]), (order[8], order[9])]
for hi, lo in tie_pairs:
    add_points(lo, int(tot[hi] - tot[lo]))
assert all(student_totals()[a] == student_totals()[b] for a, b in tie_pairs)
protected = {i for pair in tie_pairs for i in pair}

pool = [int(i) for i in rng.permutation([i for i in range(N) if i not in protected])]

# --- 2b. TEST CASE: absent marks (3 x Midterm, 2 x End-Sem, 1 x Assignment)
absent_roles = [("midterm", 1), ("midterm", 1), ("midterm", 1), ("endsem", 2), ("endsem", 2), ("assignment", 0)]
absent_cells = []
for (_, comp), i in zip(absent_roles, pool[:6]):
    j = int(rng.integers(N_SUBJ))
    absent[i, j, comp] = True
    marks[i, j, comp] = 0                                         # absent counts as 0 in totals
    absent_cells.append((i, j, comp))

# --- 2c. TEST CASE: boundary subject totals (40 and 39, 50, 80, 90)
for total, i in zip([40, 39, 50, 80, 90], pool[6:11]):
    j = int(rng.integers(N_SUBJ))
    a, m = int(round(0.2 * total)), int(round(0.3 * total))
    marks[i, j] = [a, m, total - a - m]

# ------------------------------------------------------------------ 3. attendance
held = np.array([[int(c) * 4] * N_MONTH for c in credits])       # classes held per subject per month
total_held = int(held.sum())                                     # 304
month_effect = np.array([0.0, -0.01, -0.06, -0.03])              # October is the weakest month
p_student = np.clip(0.62 + 0.35 * ability + rng.normal(0, 0.05, N), 0.5, 0.99)
att = np.zeros((N, N_SUBJ, N_MONTH), dtype=int)
for i in range(N):
    for j in range(N_SUBJ):
        for m in range(N_MONTH):
            att[i, j, m] = rng.binomial(held[j, m], np.clip(p_student[i] + month_effect[m], 0.3, 1.0))


def force_total_attended(i, target):
    """Nudge one student's attended counts up or down (by 1) until the total equals target."""
    delta = target - int(att[i].sum())
    while delta != 0:
        j, m = rng.integers(N_SUBJ), rng.integers(N_MONTH)
        if delta > 0 and att[i, j, m] < held[j, m]:
            att[i, j, m] += 1
            delta -= 1
        elif delta < 0 and att[i, j, m] > 0:
            att[i, j, m] -= 1
            delta += 1


# --- 3a. TEST CASE: attendance below threshold (8 students) + exactly 75.00% (2 students)
weakest = sorted(pool, key=lambda i: ability[i])[:4]              # weak students tend to attend less
others = [int(i) for i in rng.choice([i for i in pool if i not in weakest], 6, replace=False)]
low_targets = [158, 168, 176, 199] + [209, 213, 219, 222, 228, 228]   # out of 304 classes
for i, target in zip(weakest + others, low_targets):
    force_total_attended(i, target)

# ------------------------------------------------------------------ 4. TRUTH tables (the correct answer)
marks_rows = []
for i in range(N):
    for j in range(N_SUBJ):
        row = {"student_id": student_ids[i], "subject_code": subject_codes[j]}
        for c, col in enumerate(MARK_COLS):
            row[col] = pd.NA if absent[i, j, c] else int(marks[i, j, c])
        for c, col in enumerate(MARK_COLS):
            row[col.replace("_marks", "_absent")] = "Y" if absent[i, j, c] else "N"
        marks_rows.append(row)
truth_marks = pd.DataFrame(marks_rows)
for col in MARK_COLS:
    truth_marks[col] = truth_marks[col].astype("Int64")
truth_marks["data_source"] = DATA_SOURCE

att_rows = [{"student_id": student_ids[i], "subject_code": subject_codes[j], "month": MONTHS[m],
             "classes_held": int(held[j, m]), "classes_attended": int(att[i, j, m])}
            for i in range(N) for j in range(N_SUBJ) for m in range(N_MONTH)]
truth_att = pd.DataFrame(att_rows)
truth_att["data_source"] = DATA_SOURCE

subjects_df = pd.DataFrame(SUBJECTS)
subjects_df["max_assignment"], subjects_df["max_midterm"], subjects_df["max_endsem"] = COMP_MAX
subjects_df["max_total"] = int(COMP_MAX.sum())
subjects_df["data_source"] = DATA_SOURCE

# ------------------------------------------------------------------ 5. RAW (messy) files
raw_marks = pd.DataFrame({
    "student_id": [student_ids[i] for i in range(N) for _ in range(N_SUBJ)],
    "student_name": [names[i] for i in range(N) for _ in range(N_SUBJ)],
    "section": [sections[i] for i in range(N) for _ in range(N_SUBJ)],
    "subject_code": [subject_codes[j] for _ in range(N) for j in range(N_SUBJ)],
})
absent_variants = iter(["AB", "ab", "Absent"] + ["AB"] * 50)
for c, col in enumerate(MARK_COLS):
    raw_marks[col] = [str(int(marks[i, j, c])) for i in range(N) for j in range(N_SUBJ)]
# fill 'AB' tokens (the 2nd and 3rd are written differently on purpose: 'ab', 'Absent')
absent_rows_in_order = sorted(absent_cells)
injected = []                                                      # log of deliberate mess
corrections = []
for (i, j, c) in absent_rows_in_order:
    token = next(absent_variants)
    raw_marks.loc[i * N_SUBJ + j, MARK_COLS[c]] = token
    if token != ABSENT_TOKEN:
        injected.append(dict(table="marks", issue_type="ABSENT_FORMAT", student_id=student_ids[i],
                             subject_code=subject_codes[j], month="", field=MARK_COLS[c],
                             detail=f"Absent written as '{token}'"))
raw_marks["data_source"] = DATA_SOURCE
raw_att = truth_att.copy()
raw_att["month"] = raw_att["month"].astype(str)
for col in ["classes_held", "classes_attended"]:
    raw_att[col] = raw_att[col].astype(str)

avail_m = set(range(len(raw_marks)))
avail_a = set(range(len(raw_att)))


def take(avail, n):
    chosen = [int(x) for x in rng.choice(sorted(avail), n, replace=False)]
    avail.difference_update(chosen)
    return chosen


def take_mark_cells(n):
    """Pick n different rows and one non-absent mark cell in each."""
    cells = []
    for r in take(avail_m, n):
        i, j = divmod(r, N_SUBJ)
        comps = [c for c in range(3) if not absent[i, j, c]]
        cells.append((r, int(rng.choice(comps))))
    return cells


def log(table, typ, student, subject, detail, month="", field=""):
    injected.append(dict(table=table, issue_type=typ, student_id=student, subject_code=subject,
                         month=month, field=field, detail=detail))


# --- 5a. marks: duplicates (copied rows appended at the bottom, like a copy-paste slip)
dup_src = take(avail_m, 3)
# --- 5b. marks: name written with wrong case / extra spaces
name_variants = [str.upper, str.lower, lambda s: f"  {s}  ", lambda s: s.replace(" ", "   "), str.upper, str.lower]
for r, fn in zip(take(avail_m, 6), name_variants):
    old = raw_marks.at[r, "student_name"]
    raw_marks.at[r, "student_name"] = fn(old)
    log("marks", "NAME_FORMAT", raw_marks.at[r, "student_id"], raw_marks.at[r, "subject_code"],
        f"'{old}' written as '{raw_marks.at[r, 'student_name']}'")
# --- 5c. marks: subject code with wrong case / spaces
code_variants = [str.lower, lambda s: s + " ", lambda s: " " + s, str.lower]
for r, fn in zip(take(avail_m, 4), code_variants):
    old = raw_marks.at[r, "subject_code"]
    raw_marks.at[r, "subject_code"] = fn(old)
    log("marks", "SUBJECT_CODE_FORMAT", raw_marks.at[r, "student_id"], old,
        f"'{old}' written as '{raw_marks.at[r, 'subject_code']}'")
# --- 5d. marks: student id with wrong case / spaces
id_variants = [str.lower, lambda s: s + " ", lambda s: " " + s.lower()]
for r, fn in zip(take(avail_m, 3), id_variants):
    old = raw_marks.at[r, "student_id"]
    raw_marks.at[r, "student_id"] = fn(old)
    log("marks", "STUDENT_ID_FORMAT", old, raw_marks.at[r, "subject_code"],
        f"'{old}' written as '{raw_marks.at[r, 'student_id']}'")
# --- 5e. marks: blank cells that are NOT absent (cleaner must never turn these into 0)
for r, c in take_mark_cells(3):
    i, j = divmod(r, N_SUBJ)
    col = MARK_COLS[c]
    raw_marks.at[r, col] = ""
    log("marks", "MISSING_VALUE", student_ids[i], subject_codes[j], "Mark cell left blank", field=col)
    corrections.append(dict(table="marks", student_id=student_ids[i], subject_code=subject_codes[j], month="",
                            field=col, corrected_value=int(marks[i, j, c]),
                            reason="Blank in marks sheet; value confirmed from answer script (SYNTHETIC)"))
# --- 5f. marks: impossible values above the maximum
for r, c in take_mark_cells(2):
    i, j = divmod(r, N_SUBJ)
    col = MARK_COLS[c]
    bad = int(COMP_MAX[c] + 5 + rng.integers(0, 6))
    raw_marks.at[r, col] = str(bad)
    log("marks", "OUT_OF_RANGE", student_ids[i], subject_codes[j],
        f"{col} = {bad} but maximum is {COMP_MAX[c]}", field=col)
    corrections.append(dict(table="marks", student_id=student_ids[i], subject_code=subject_codes[j], month="",
                            field=col, corrected_value=int(marks[i, j, c]),
                            reason="Typing error (above maximum); value confirmed from answer script (SYNTHETIC)"))
# --- 5g. marks: a row for a subject that does not exist
src = take(avail_m, 1)[0]
extra_marks = raw_marks.loc[[src]].copy()
extra_marks["subject_code"] = "XX999"
log("marks", "UNKNOWN_SUBJECT", extra_marks.iloc[0]["student_id"], "XX999", "Subject code not in subjects.csv")
# duplicates are copied last so they are exact copies of untouched rows
dups = raw_marks.loc[dup_src].copy()
for r in dup_src:
    log("marks", "DUPLICATE_ROW", raw_marks.at[r, "student_id"], raw_marks.at[r, "subject_code"],
        "Exact duplicate row")
raw_marks = pd.concat([raw_marks, dups, extra_marks], ignore_index=True)

# --- 5h. attendance: duplicates, mixed month formats, attended > held, orphan students
a_dup_src = take(avail_a, 2)
fmt_rows = take(avail_a, 10)
for k, r in enumerate(fmt_rows):
    iso = raw_att.at[r, "month"]
    ts = pd.Timestamp(iso)
    new = ts.strftime("%d/%m/%Y") if k < 5 else ts.strftime("%b-%Y")
    raw_att.at[r, "month"] = new
    log("attendance", "MONTH_FORMAT", raw_att.at[r, "student_id"], raw_att.at[r, "subject_code"],
        f"Month written as '{new}' instead of '{iso}'", month=iso)
for r in take(avail_a, 3):
    h = int(raw_att.at[r, "classes_held"])
    bad = h + int(rng.integers(1, 4))
    truth_val = int(raw_att.at[r, "classes_attended"])
    raw_att.at[r, "classes_attended"] = str(bad)
    sid, sub, mon = raw_att.at[r, "student_id"], raw_att.at[r, "subject_code"], raw_att.at[r, "month"]
    log("attendance", "ATTENDED_GT_HELD", sid, sub, f"Attended {bad} but only {h} classes held",
        month=mon, field="classes_attended")
    corrections.append(dict(table="attendance", student_id=sid, subject_code=sub, month=mon,
                            field="classes_attended", corrected_value=truth_val,
                            reason="Attended > held; value confirmed from attendance register (SYNTHETIC)"))
a_dups = raw_att.loc[a_dup_src].copy()
for r in a_dup_src:
    log("attendance", "DUPLICATE_ROW", raw_att.at[r, "student_id"], raw_att.at[r, "subject_code"],
        "Exact duplicate row", month=raw_att.at[r, "month"])
orphans = pd.DataFrame([
    {"student_id": "S999", "subject_code": "CS201", "month": MONTHS[0], "classes_held": "16",
     "classes_attended": "14", "data_source": DATA_SOURCE},
    {"student_id": "S998", "subject_code": "CS202", "month": MONTHS[1], "classes_held": "16",
     "classes_attended": "12", "data_source": DATA_SOURCE}])
for _, o in orphans.iterrows():
    log("attendance", "ORPHAN_STUDENT", o["student_id"], o["subject_code"],
        "Student not present in marks sheet", month=o["month"])
raw_att = pd.concat([raw_att, a_dups, orphans], ignore_index=True)

# ------------------------------------------------------------------ 6. expected (reference) results
truth_for_calc = truth_marks.copy()
subj_res, stu_sum = compute_results(truth_for_calc, subjects_df, truth_att)
stu_sum.insert(1, "student_name", [names[student_ids.index(s)] for s in stu_sum["student_id"]])
stu_sum.insert(2, "section", [sections[student_ids.index(s)] for s in stu_sum["student_id"]])

# ------------------------------------------------------------------ 7. write files
RAW_DIR.mkdir(parents=True, exist_ok=True)
TESTS_DIR.mkdir(parents=True, exist_ok=True)
raw_marks.to_csv(RAW_DIR / "raw_marks.csv", index=False)
raw_att.to_csv(RAW_DIR / "raw_attendance.csv", index=False)
subjects_df.to_csv(RAW_DIR / "subjects.csv", index=False)
pd.DataFrame(corrections).assign(data_source=DATA_SOURCE).to_csv(RAW_DIR / "corrections.csv", index=False)
truth_marks.to_csv(TESTS_DIR / "truth_marks.csv", index=False)
truth_att.to_csv(TESTS_DIR / "truth_attendance.csv", index=False)
pd.DataFrame(injected).to_csv(TESTS_DIR / "injected_issues.csv", index=False)
subj_res.to_csv(TESTS_DIR / "expected_results_subject.csv", index=False)
stu_sum.to_csv(TESTS_DIR / "expected_results_student.csv", index=False)

# ------------------------------------------------------------------ 8. short summary
ties = stu_sum.dropna(subset=["rank"]).groupby("rank")["student_id"].apply(list)
ties = ties[ties.map(len) > 1]
print("SYNTHETIC dataset written.")
print(f"  raw_marks rows      : {len(raw_marks)}  (clean truth = {N * N_SUBJ})")
print(f"  raw_attendance rows : {len(raw_att)}  (clean truth = {N * N_SUBJ * N_MONTH})")
print(f"  issues injected     : {len(injected)}  | corrections supplied: {len(corrections)}")
print(f"  pass rate (truth)   : {(stu_sum['overall_result'] == 'PASS').mean() * 100:.1f}%")
print(f"  tied rank groups    : {dict(ties)}")
print(f"  attendance < 75%    : {(stu_sum['attendance_status'] != 'OK').sum()} students "
      f"({(stu_sum['attendance_status'] == 'Critical').sum()} critical)")
print(f"  attendance == 75.00%: {(stu_sum['attendance_pct'] == 75.0).sum()} students")
