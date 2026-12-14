"""Builds docs/manual_verification_20_students.xlsx (SYNTHETIC data).
Excel formulas recompute total + grade independently of Oracle; a Match column compares them."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import CellIsRule

res = pd.read_csv("data/exports/vw_fact_result.csv")
stu = pd.read_csv("data/exports/vw_student_summary.csv")
sub = pd.read_csv("data/exports/vw_dim_subject.csv")

picked = []
def add(ids):
    for i in ids:
        if i not in picked and len(picked) < 20:
            picked.append(i)
add(sorted(res[res.ANY_ABSENT == "Y"].STUDENT_ID.unique()))                      # absent cases (6)
ties = stu[stu.RANK_OVERALL.duplicated(keep=False) & stu.RANK_OVERALL.notna()]
add(ties.sort_values("RANK_OVERALL").STUDENT_ID.tolist()[:6])                    # tied ranks
add(stu[stu.ATTENDANCE_STATUS == "Critical"].STUDENT_ID.tolist())                # critical attendance
add(stu[stu.ATTENDANCE_PCT == 75].STUDENT_ID.tolist())                           # exactly 75%
add(stu[stu.ATTENDANCE_STATUS == "Low"].STUDENT_ID.tolist())
add(stu[stu.RANK_OVERALL == 1].STUDENT_ID.tolist())
add(stu.STUDENT_ID.tolist())                                                     # fill up
picked = picked[:20]

def why(sid):
    s = stu[stu.STUDENT_ID == sid].iloc[0]; r = res[res.STUDENT_ID == sid]; t = []
    if (r.ANY_ABSENT == "Y").any(): t.append("absent entry")
    if pd.notna(s.RANK_OVERALL) and (stu.RANK_OVERALL == s.RANK_OVERALL).sum() > 1: t.append("tied rank")
    if s.ATTENDANCE_STATUS == "Critical": t.append("critical attendance")
    elif s.ATTENDANCE_PCT == 75: t.append("exactly 75%")
    elif s.ATTENDANCE_STATUS == "Low": t.append("low attendance")
    if s.RANK_OVERALL == 1: t.append("topper")
    if (r.TOTAL_MARKS.isin([39, 40, 50, 80, 90])).any(): t.append("boundary total")
    return ", ".join(t) or "regular student"

wb = Workbook()
hdr = PatternFill("solid", fgColor="1F4E78"); hf = Font(bold=True, color="FFFFFF")
def header(ws, row, cols):
    for c, v in enumerate(cols, 1):
        x = ws.cell(row, c, v); x.fill = hdr; x.font = hf; x.alignment = Alignment(wrap_text=True, horizontal="center")

# --- Sheet 1: README
ws = wb.active; ws.title = "How_to_check"
for i, line in enumerate([
    "Manual verification of grades - 20 students (SYNTHETIC data, not real people)",
    "",
    "Rules used: Total = Assignment(20) + Midterm(30) + End-Sem(50). Absent in Assignment/Midterm = 0 marks (still graded).",
    "Grade scale: >=90 O(10), >=80 A+(9), >=70 A(8), >=60 B+(7), >=50 B(6), >=40 C(5), <40 F(0). End-Sem absent = AB, 0 points, FAIL.",
    "Pass mark per subject = 40. A student passes overall only if ALL 6 subjects pass.",
    "",
    "Sheet 'Subject_Check': marks come from Oracle's vw_fact_result. Columns 'Excel total / grade / points' are recalculated here by Excel formulas.",
    "'Match?' shows OK when Excel's answer equals Oracle's answer. Do a few by hand with a calculator too, and tick the 'Checked by hand' column.",
    "Sheet 'Student_Check': overall total, % and result recomputed from the subject rows with SUMIFS formulas and compared with Oracle.",
    "Why these 20 students: they cover absent marks, low attendance, exactly-75% attendance, tied ranks and boundary totals.",
], 1):
    ws.cell(i, 1, line)
ws["A1"].font = Font(bold=True, size=14); ws.column_dimensions["A"].width = 150

# --- Sheet 2: Subject_Check
ws = wb.create_sheet("Subject_Check")
cols = ["Student ID", "Subject", "Assignment (/20)", "Midterm (/30)", "End-Sem (/50)", "End-Sem absent?",
        "Excel total", "Excel grade", "Excel points", "Excel result",
        "Oracle total", "Oracle grade", "Oracle points", "Oracle result", "Match?", "Checked by hand (tick)"]
header(ws, 1, cols)
r = 2
rows = res[res.STUDENT_ID.isin(picked)].copy()
rows["o"] = rows.STUDENT_ID.map({s: i for i, s in enumerate(picked)})
rows = rows.sort_values(["o", "SUBJECT_CODE"])
for _, x in rows.iterrows():
    def nz(v): return None if pd.isna(v) else int(v)
    ws.cell(r, 1, x.STUDENT_ID); ws.cell(r, 2, x.SUBJECT_CODE)
    ws.cell(r, 3, nz(x.ASSIGNMENT_MARKS)); ws.cell(r, 4, nz(x.MIDTERM_MARKS)); ws.cell(r, 5, nz(x.ENDSEM_MARKS))
    ws.cell(r, 6, x.ENDSEM_ABSENT)
    ws.cell(r, 7, f"=N(C{r})+N(D{r})+N(E{r})")
    ws.cell(r, 8, f'=IF(F{r}="Y","AB",IF(G{r}>=90,"O",IF(G{r}>=80,"A+",IF(G{r}>=70,"A",IF(G{r}>=60,"B+",IF(G{r}>=50,"B",IF(G{r}>=40,"C","F")))))))')
    ws.cell(r, 9, f'=IF(H{r}="O",10,IF(H{r}="A+",9,IF(H{r}="A",8,IF(H{r}="B+",7,IF(H{r}="B",6,IF(H{r}="C",5,0))))))')
    ws.cell(r, 10, f'=IF(OR(H{r}="F",H{r}="AB"),"FAIL","PASS")')
    ws.cell(r, 11, int(x.TOTAL_MARKS)); ws.cell(r, 12, x.GRADE); ws.cell(r, 13, float(x.GRADE_POINT)); ws.cell(r, 14, x.RESULT_STATUS)
    ws.cell(r, 15, f'=IF(AND(G{r}=K{r},H{r}=L{r},I{r}=M{r},J{r}=N{r}),"OK","MISMATCH")')
    r += 1
last = r - 1
for c in "ABCDEFGHIJKLMNOP": ws.column_dimensions[c].width = 14
ws.freeze_panes = "C2"
ws.conditional_formatting.add(f"O2:O{last}", CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", bgColor="C6EFCE")))
ws.conditional_formatting.add(f"O2:O{last}", CellIsRule(operator="equal", formula=['"MISMATCH"'], fill=PatternFill("solid", bgColor="FFC7CE")))
ws.cell(last + 2, 14, "Rows matching:"); ws.cell(last + 2, 15, f'=COUNTIF(O2:O{last},"OK")&" / "&COUNTA(A2:A{last})')

# --- Sheet 3: Student_Check
ws2 = wb.create_sheet("Student_Check")
header(ws2, 1, ["Student ID", "Name", "Section", "Why chosen", "Excel overall total", "Excel subjects failed", "Excel overall result",
                "Oracle total", "Oracle subjects failed", "Oracle result", "Oracle rank", "Attendance %", "Attendance status", "Match?"])
for i, sid in enumerate(picked, 2):
    s = stu[stu.STUDENT_ID == sid].iloc[0]
    ws2.cell(i, 1, sid); ws2.cell(i, 2, s.STUDENT_NAME); ws2.cell(i, 3, s.SECTION); ws2.cell(i, 4, why(sid))
    ws2.cell(i, 5, f"=SUMIFS(Subject_Check!$G$2:$G${last},Subject_Check!$A$2:$A${last},A{i})")
    ws2.cell(i, 6, f'=COUNTIFS(Subject_Check!$A$2:$A${last},A{i},Subject_Check!$J$2:$J${last},"FAIL")')
    ws2.cell(i, 7, f'=IF(F{i}=0,"PASS","FAIL")')
    ws2.cell(i, 8, int(s.OVERALL_TOTAL)); ws2.cell(i, 9, int(s.SUBJECTS_FAILED)); ws2.cell(i, 10, s.OVERALL_RESULT)
    ws2.cell(i, 11, None if pd.isna(s.RANK_OVERALL) else int(s.RANK_OVERALL))
    ws2.cell(i, 12, float(s.ATTENDANCE_PCT)); ws2.cell(i, 13, s.ATTENDANCE_STATUS)
    ws2.cell(i, 14, f'=IF(AND(E{i}=H{i},F{i}=I{i},G{i}=J{i}),"OK","MISMATCH")')
for c, w in zip("ABCDEFGHIJKLMN", [11, 20, 9, 34, 12, 12, 12, 11, 12, 11, 10, 12, 14, 11]): ws2.column_dimensions[c].width = w
ws2.cell(23, 13, "All match:"); ws2.cell(23, 14, '=COUNTIF(N2:N21,"OK")&" / 20"')
wb.save("docs/manual_verification_20_students.xlsx")
print(picked)
