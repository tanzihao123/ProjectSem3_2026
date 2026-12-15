"""Fill out/toc_pages.json by locating every heading inside the rendered PDF.

Run after the report has been built once and converted to PDF:

    python tools/make_toc_pages.py docs/ProjectSemester3_Report.pdf

Then rebuild the report so the contents page shows the page numbers.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re
import sys

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "toc_pages.json"


def load_sections() -> list[tuple[str, str, int]]:
    """Read SECTIONS out of build_report.py without importing python-docx."""
    src = (ROOT / "tools" / "build_report.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "SECTIONS":
                    return [tuple(item) for item in ast.literal_eval(node.value)]
    raise SystemExit("SECTIONS not found in build_report.py")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def main() -> None:
    pdf = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else \
        ROOT / "docs" / "ProjectSemester3_Report.pdf"
    if not pdf.exists():
        raise SystemExit(f"PDF not found: {pdf}")

    SECTIONS = load_sections()
    doc = pymupdf.open(pdf)
    pages = [doc[i].get_text("text") for i in range(doc.page_count)]

    found: dict[str, int] = {}
    missing: list[str] = []
    for key, title, _level in SECTIONS:
        target = norm(title)
        hit = None
        for pno in range(2, len(pages)):          # skip cover and contents
            for line in pages[pno].splitlines():
                if norm(line) == target:
                    hit = pno + 1
                    break
            if hit:
                break
        if hit:
            found[key] = hit
        else:
            missing.append(title)

    OUT.write_text(json.dumps(found, indent=2), encoding="utf-8")
    print(f"[toc] {len(found)}/{len(SECTIONS)} headings located, "
          f"{doc.page_count} pages -> {OUT}")
    for key, _t, _l in SECTIONS:
        if key in found:
            print(f"[toc]   {key:5s} p{found[key]}")
    if missing:
        print("[toc] NOT FOUND: " + "; ".join(missing))


if __name__ == "__main__":
    main()
