"""
oracle_text_to_csv.py - turns Oracle's plain-text table output into a real CSV file.

*** Data stays exactly as Oracle gave it; only the layout changes. ***

Why: the Oracle web worksheet can show results as a text table (columns lined up with spaces and a
dashed line under the header). Power BI cannot read that as CSV. This script reads the dashed line to
find where each column starts and ends, and writes a proper comma-separated file.
Empty cells (for example an absent mark) stay empty.

Usage:  python src/oracle_text_to_csv.py  input.csv  data/exports/vw_fact_result.csv
"""
import csv
import re
import sys
from pathlib import Path


def convert(src, dst):
    lines = Path(src).read_text(encoding="utf-8-sig").splitlines()
    dash_idx = next((i for i, ln in enumerate(lines) if re.fullmatch(r"[-\s]+", ln) and "-" in ln), None)
    if dash_idx is None or dash_idx == 0:
        raise SystemExit("No header + dashed line found. Is this a text table from Oracle?")
    spans = [m.span() for m in re.finditer(r"-+", lines[dash_idx])]
    header = [lines[dash_idx - 1][a:b].strip() for a, b in spans]
    rows = []
    for ln in lines[dash_idx + 1:]:
        stripped = ln.strip()
        if not stripped or stripped.startswith(("SQL>", "Elapsed", "rows selected")) \
                or re.match(r"^\d+ rows? selected", stripped):
            break
        rows.append([ln[a:b].strip() for a, b in spans])
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(header)
        w.writerows(rows)
    print(f"{len(rows)} data rows, {len(header)} columns -> {dst}")
    return header, rows


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    convert(sys.argv[1], sys.argv[2])
