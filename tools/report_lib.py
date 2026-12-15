"""Build the technical report (DOCX) for Project Semester 3.

All numbers in the report are read from the artefacts produced by the pipeline
(out/*.json), so the document can never disagree with the code.

Optional cover-page metadata:
    out/report_meta.json   {"name": "...", "nuist_id": "...", "setu_id": "...",
                            "email": "...", "github": "...", "video": "..."}

Optional table-of-contents page numbers:
    out/toc_pages.json     {"1.agile": 3, "1.1": 3, ...}

Run with the DSH runtime interpreter (python-docx is installed there):

    python tools/build_report.py
"""

from __future__ import annotations

import json
import pathlib
import sys
from datetime import datetime

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agile"))

from sprint_data import BURNDOWN, PRODUCT_BACKLOG, SPRINT, SPRINT_BACKLOG  # noqa: E402

FIG = ROOT / "figures"
OUT = ROOT / "out"
DOCX_OUT = ROOT / "docs" / "ProjectSemester3_Report.docx"

META_FILE = OUT / "report_meta.json"
TOC_FILE = OUT / "toc_pages.json"

ACCENT = RGBColor(0x0D, 0x47, 0xA1)
GREY = RGBColor(0x55, 0x55, 0x55)

# ---------------------------------------------------------------------------
# design tokens
# ---------------------------------------------------------------------------
FONT_BODY = "Times New Roman"
FONT_HEAD = "Arial"


def J(name: str, default=None):
    p = OUT / name
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return default if default is not None else {}


METRICS = J("model_metrics.json")
NOISE = J("denoise_report.json")
STATS = J("descriptive_stats.json")
META = J("report_meta.json")
TOC_PAGES = J("toc_pages.json")

MODELS = METRICS.get("models", {})
PROTO = METRICS.get("protocol", {})
TRAIN = METRICS.get("training", {})
CAND = NOISE.get("candidates", {})


def m(label: str, key: str) -> float:
    return MODELS.get(label, {}).get(key, float("nan"))


# ---------------------------------------------------------------------------
# low level helpers
# ---------------------------------------------------------------------------
def set_cell_bg(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def add_field(paragraph, instr: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = placeholder
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)


def setup_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_BODY
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT_BODY)

    h1 = doc.styles["Heading 1"]
    h1.font.name = FONT_HEAD
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.font.color.rgb = ACCENT
    h1.paragraph_format.space_before = Pt(16)
    h1.paragraph_format.space_after = Pt(8)
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.name = FONT_HEAD
    h2.font.size = Pt(11.5)
    h2.font.bold = True
    h2.font.color.rgb = ACCENT
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    h3.font.name = FONT_HEAD
    h3.font.size = Pt(10.5)
    h3.font.bold = True
    h3.font.italic = False
    h3.font.color.rgb = RGBColor(0x37, 0x47, 0x4F)
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(3)
    h3.paragraph_format.keep_with_next = True


def page_setup(doc: Document) -> None:
    s = doc.sections[0]
    s.page_height = Cm(29.7)
    s.page_width = Cm(21.0)
    s.top_margin = Cm(2.3)
    s.bottom_margin = Cm(2.2)
    s.left_margin = Cm(2.5)
    s.right_margin = Cm(2.3)


def footer_page_numbers(doc: Document) -> None:
    section = doc.sections[0]
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Page ")
    run.font.size = Pt(8.5)
    run.font.name = FONT_HEAD
    add_field(p, "PAGE", "1")
    run2 = p.add_run(" of ")
    run2.font.size = Pt(8.5)
    run2.font.name = FONT_HEAD
    add_field(p, "NUMPAGES", "1")
    for r in p.runs:
        r.font.size = Pt(8.5)
        r.font.name = FONT_HEAD
        r.font.color.rgb = GREY


def para(doc, text="", size=None, bold=False, italic=False, align=None,
         space_after=None, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    if text:
        run = p.add_run(text)
        run.bold = bold
        run.italic = italic
        if size:
            run.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def rich_para(doc, chunks, align=None, space_after=None):
    """chunks: list of (text, bold, italic)."""
    p = doc.add_paragraph()
    for text, bold, italic in chunks:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(text, style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(8.5)
    r.font.name = FONT_HEAD
    r.italic = True
    r.font.color.rgb = GREY
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    return p


def figure(doc, filename, cap, width_cm=15.4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(FIG / filename), width=Cm(width_cm))
    caption(doc, cap)


def table(doc, header, rows, cap, widths=None, font_size=8.5, align_center=True):
    if cap:
        p = doc.add_paragraph()
        r = p.add_run(cap)
        r.font.size = Pt(8.5)
        r.font.name = FONT_HEAD
        r.italic = True
        r.font.color.rgb = GREY
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True

    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = ""
        p2 = hdr[i].paragraphs[0]
        run = p2.add_run(h)
        run.bold = True
        run.font.size = Pt(font_size)
        run.font.name = FONT_HEAD
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_bg(hdr[i], "DCE9F7")

    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p3 = cells[i].paragraphs[0]
            run = p3.add_run(str(val))
            run.font.size = Pt(font_size)
            run.font.name = FONT_HEAD
            p3.alignment = (WD_ALIGN_PARAGRAPH.CENTER if align_center
                             else WD_ALIGN_PARAGRAPH.LEFT)

    # repeat the header row on page breaks and never split a row in half
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    hdr_el = OxmlElement("w:tblHeader")
    hdr_el.set(qn("w:val"), "true")
    tr_pr.append(hdr_el)
    for cell in t.rows[0].cells:
        for p_ in cell.paragraphs:
            p_.paragraph_format.keep_with_next = True
    for row in t.rows:
        trp = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trp.append(cant)

    if widths:
        t.autofit = False
        tbl_pr = t._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tbl_pr.append(layout)
        tbl_w = OxmlElement("w:tblW")
        tbl_w.set(qn("w:type"), "dxa")
        tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))   # cm -> twips
        tbl_pr.append(tbl_w)
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code_block(doc, text, size=7.5):
    for line in text.splitlines():
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.6)
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(size)
        rpr = r._element.get_or_add_rPr()
        rf = OxmlElement("w:rFonts")
        for attr in ("w:ascii", "w:hAnsi", "w:cs"):
            rf.set(qn(attr), "Consolas")
        rpr.append(rf)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
