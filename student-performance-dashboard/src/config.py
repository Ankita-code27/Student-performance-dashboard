"""
config.py - one place for all project settings (paths, marks limits, thresholds).

Beginner note:
    If a rule changes (for example the attendance threshold becomes 80%), you change it
    HERE, and every other script picks it up. This avoids "magic numbers" hidden in code.

ALL DATA IN THIS PROJECT IS SYNTHETIC (computer-generated, not real students).
"""
from pathlib import Path

# ---------- Folders (work on Windows, Mac and Linux) ----------
ROOT = Path(__file__).resolve().parents[1]      # the project folder
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "cleaned"
DOCS_DIR = ROOT / "docs"
IMAGES_DIR = DOCS_DIR / "images"
TESTS_DIR = ROOT / "tests"

DATA_SOURCE = "SYNTHETIC"

# ---------- Marks rules (Phase 1, section 4.1) ----------
MAX_MARKS = {"assignment_marks": 20, "midterm_marks": 30, "endsem_marks": 50}
MARK_COLS = list(MAX_MARKS)                      # the three mark columns, in order
SUBJECT_MAX_TOTAL = sum(MAX_MARKS.values())      # 100
ABSENT_TOKEN = "AB"
PASS_MARK = 40                                   # pass = subject total >= 40

# ---------- Grade scale (Phase 1, section 4.2): (minimum total, grade, grade point) ----------
GRADE_SCALE = [
    (90, "O", 10),
    (80, "A+", 9),
    (70, "A", 8),
    (60, "B+", 7),
    (50, "B", 6),
    (40, "C", 5),
    (0, "F", 0),
]

# ---------- Attendance rules (Phase 1, section 4.4) ----------
ATTENDANCE_THRESHOLD = 75.0     # below this = "Low"
CRITICAL_THRESHOLD = 60.0       # below this = "Critical"

# ---------- Dataset shape (Phase 1, section 5.1) ----------
SEED = 2026                      # fixed seed: running the generator twice gives identical data
N_STUDENTS = 60
MONTHS = ["2026-08-01", "2026-09-01", "2026-10-01", "2026-11-01"]

SUBJECTS = [
    {"subject_code": "CS201", "subject_name": "Data Structures", "credits": 4},
    {"subject_code": "CS202", "subject_name": "Database Management Systems", "credits": 4},
    {"subject_code": "CS203", "subject_name": "Operating Systems", "credits": 3},
    {"subject_code": "MA201", "subject_name": "Discrete Mathematics", "credits": 3},
    {"subject_code": "CS204", "subject_name": "Computer Organization", "credits": 3},
    {"subject_code": "HS201", "subject_name": "Technical Communication", "credits": 2},
]
