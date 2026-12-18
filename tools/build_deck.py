"""Build the presentation deck (native, editable PPTX) for Project Semester 3.

Design follows the reference talk: light off-white canvas, dark-green display type,
one message per slide, big visuals, a numbered contents page and the live demo last.
Run with the DSH runtime python (python-pptx installed):

    python tools/build_deck.py
"""

from __future__ import annotations

import pathlib

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT = ROOT / "docs" / "ProjectSemester3_Presentation.pptx"

# ---- design tokens -------------------------------------------------------
BG = RGBColor(0xF7, 0xF5, 0xF0)
INK = RGBColor(0x1F, 0x2A, 0x24)
GREEN = RGBColor(0x1E, 0x3A, 0x2B)
GREEN2 = RGBColor(0x1E, 0x7A, 0x46)
AMBER = RGBColor(0xB4, 0x53, 0x09)
MUTED = RGBColor(0x6A, 0x7A, 0x70)
LINE = RGBColor(0xE3, 0xDE, 0xD4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Segoe UI"
SERIF = "Georgia"

SW, SH = 13.333, 7.5
ML = 0.78                      # left margin
CW = SW - 2 * ML               # content width


def rgb_text(tf, size=16, bold=False, color=INK, font=FONT, align=PP_ALIGN.LEFT,
             space_after=0, italic=False):
    p = tf.paragraphs[0]
    p.alignment = align
    if space_after:
        p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = tf._pending if False else ""
    return p, r


def add_text(slide, x, y, w, h, text, size=16, bold=False, color=INK, font=FONT,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False,
             line_spacing=1.05, space_after=0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if space_after:
            p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
        r.font.name = font
    return tb


def add_rect(slide, x, y, w, h, fill=WHITE, line=LINE, rounded=True, radius=0.06):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    shp.text_frame.text = ""
    return shp


def add_line(slide, x1, y1, x2, y2, color=LINE, width=0.75):
    from pptx.util import Inches as I
    ln = slide.shapes.add_connector(1, I(x1), I(y1), I(x2), I(y2))  # straight
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


def add_image_fit(slide, img, x, y, w, h, align="center"):
    """Place image inside the box, preserving aspect ratio."""
    path = FIG / img
    iw, ih = Image.open(path).size
    ar = iw / ih
    box_ar = w / h
    if ar > box_ar:
        nw, nh = w, w / ar
    else:
        nh, nw = h, h * ar
    nx = x + (w - nw) / 2 if align == "center" else x
    ny = y + (h - nh) / 2
    return slide.shapes.add_picture(str(path), Inches(nx), Inches(ny), Inches(nw), Inches(nh))


def add_image_card(slide, img, x, y, w, h, pad=0.16, fill=WHITE, border=LINE):
    """White card with the figure centred inside (charts have white backgrounds)."""
    add_rect(slide, x, y, w, h, fill=fill, line=border)
    add_image_fit(slide, img, x + pad, y + pad, w - 2 * pad, h - 2 * pad)


def new_slide(prs, bg=BG):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    return slide


PAGE = {"n": 0}


def header(slide, tag, title, lead=None):
    PAGE["n"] += 1
    add_text(slide, ML, 0.52, CW, 0.3, tag, size=10.5, bold=True, color=GREEN2)
    add_text(slide, ML, 0.78, CW, 0.75, title, size=27, bold=True, color=GREEN,
             line_spacing=0.98)
    if lead:
        add_text(slide, ML, 1.52, CW, 0.5, lead, size=12.5, color=MUTED, line_spacing=1.1)
    footer(slide)


def footer(slide):
    add_line(slide, ML, 7.06, SW - ML, 7.06, color=LINE, width=0.75)
    add_text(slide, ML, 7.12, 7.0, 0.25, "Project Semester 3  ·  Soil moisture forecasting  ·  Zihao Tan",
             size=8.5, color=MUTED)
    add_text(slide, SW - ML - 1.0, 7.12, 1.0, 0.25, f"{PAGE['n']:02d}", size=8.5,
             color=MUTED, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------------------
# slides
# ---------------------------------------------------------------------------
def s_cover(prs):
    s = new_slide(prs)
    # right hero photo (portrait, fills right third)
    px, pw = 9.05, 3.62
    pic = s.shapes.add_picture(str(FIG / "fig1c_pi_photo.jpg"), Inches(px), Inches(0.0),
                               height=Inches(7.5))
    if pic.width > Inches(4.28):
        # centre-crop the photo to the right band
        pic.left = Inches(px)
    add_text(s, ML, 1.55, 7.9, 0.35, "P R O J E C T   S E M E S T E R   3", size=12,
             bold=True, color=GREEN2)
    add_text(s, ML, 2.02, 8.0, 1.7, "Predicting soil\nmoisture with a\nRaspberry Pi",
             size=46, bold=True, color=GREEN, line_spacing=0.95)
    add_line(s, ML, 5.05, ML + 1.6, 5.05, color=GREEN2, width=2.0)
    add_text(s, ML, 5.25, 8.0, 0.6,
             "Using Agile with a Raspberry Pi and sensors for humidity trend modelling and prediction",
             size=13.5, color=INK)
    add_text(s, ML, 6.25, 8.0, 0.5,
             "Zihao Tan   ·   NUIST 202583890020   ·   SETU 20119463   ·   December 2026",
             size=11, color=MUTED)
    PAGE["n"] = 1
    notes(s, "Good morning. My name is Zihao Tan, and this is my Project Semester 3 "
             "submission: predicting soil moisture with a Raspberry Pi. I will cover the "
             "project, the Agile process, the sensing path, the data and models, and end "
             "with a live demo of the web console.")


def s_contents(prs):
    s = new_slide(prs)
    PAGE["n"] = 2
    add_text(s, ML, 0.95, 6.0, 0.9, "Contents", size=44, bold=True, color=GREEN)
    items = [("01", "The project"), ("02", "The process"), ("03", "The hardware"),
             ("04", "The data and software"), ("05", "Demo")]
    y = 2.35
    for num, label in items:
        add_text(s, ML + 0.05, y, 0.8, 0.4, num, size=13, bold=True, color=GREEN2)
        add_text(s, ML + 0.75, y - 0.04, 6.5, 0.45, label, size=22, bold=True, color=INK)
        y += 0.78
    # right stat panel
    add_rect(s, 8.55, 1.05, 4.0, 5.5, fill=GREEN, line=None, radius=0.05)
    add_text(s, 8.95, 1.5, 3.3, 0.35, "IN ONE VIEW", size=10, bold=True,
             color=RGBColor(0x9F, 0xD3, 0xB1))
    stats = [("97 days", "of 30-minute soil-moisture data"),
             ("4,656", "resampled observations"),
             ("5 models", "compared on the same splits"),
             ("12 h", "forecast horizon, AR(4) best: RMSE 2.95 %")]
    yy = 2.15
    for big, small in stats:
        add_text(s, 8.95, yy, 3.3, 0.55, big, size=25, bold=True, color=WHITE)
        add_text(s, 8.95, yy + 0.5, 3.3, 0.5, small, size=10.5,
                 color=RGBColor(0xD7, 0xE6, 0xDC))
        yy += 1.15
    footer(s)
    notes(s, "The talk has five parts: the project, the Agile process, the hardware design, "
             "the data and software, and a demo of the web console.")


def s_problem(prs):
    s = new_slide(prs)
    header(s, "01 · THE PROJECT", "Watering by the calendar fails before the plant shows it",
           "Soil moisture is invisible until the leaves respond — so the useful question is not "
           "\u201cis it dry?\u201d but \u201cwhen will it be dry?\u201d")
    cards = [
        ("Measure", "A capacitive/resistive probe plus a single-board computer turns watering "
                    "into a time series instead of an opinion."),
        ("Predict", "A 12-hour forecast lets the owner act *before* the soil crosses the "
                    "threshold, not after the leaves droop."),
        ("Compare", "A simple statistical model is tested against a small recurrent network "
                    "on the same data, so \u201cneural networks are better\u201d is checked, "
                    "not assumed."),
    ]
    x = ML
    w = 3.78
    for title, body in cards:
        add_rect(s, x, 2.45, w, 3.55, fill=WHITE, line=LINE)
        add_text(s, x + 0.32, 2.78, w - 0.6, 0.5, title, size=21, bold=True, color=GREEN)
        add_line(s, x + 0.32, 3.38, x + 1.05, 3.38, color=GREEN2, width=1.5)
        add_text(s, x + 0.32, 3.6, w - 0.64, 2.2, body.replace("*", ""), size=13.5,
                 color=INK, line_spacing=1.2)
        x += w + 0.245
    notes(s, "Why this project: watering by calendar fails in both directions, over- and "
             "underwatering, because soil moisture is invisible. The project turns it into a "
             "forecasting problem: what will the soil moisture be in twelve hours?")


def s_process(prs):
    s = new_slide(prs)
    header(s, "02 · THE PROCESS", "One two-week Scrum Sprint, nine stories, sixty hours",
           "2–16 December 2026 · one developer holding the three accountabilities · Excel "
           "backlog + burndown, Git for version control")
    kpis = [("9", "user stories"), ("40", "story points"), ("60 h", "estimated effort"),
            ("24", "tasks, ≤ 1 day each"), ("14", "days in the Sprint")]
    x = ML
    w = (CW - 4 * 0.22) / 5
    for big, small in kpis:
        add_rect(s, x, 2.25, w, 1.32, fill=WHITE, line=LINE)
        add_text(s, x + 0.22, 2.42, w - 0.3, 0.55, big, size=26, bold=True, color=GREEN)
        add_text(s, x + 0.22, 3.02, w - 0.3, 0.3, small, size=9.5, color=MUTED)
        x += w + 0.22
    add_text(s, ML, 3.95, CW, 0.35, "The plan, in practice", size=12, bold=True, color=GREEN2)
    rows = [
        ("Sprint goal", "An end-to-end demonstrator: data \u2192 cleaning \u2192 linear and LSTM "
                        "forecasts \u2192 report."),
        ("Day 4 deviation", "No probe was available, so two hours went into locating and "
                            "licensing a public dataset; analysis was pulled forward."),
        ("Definition of Done", "Merged with a meaningful commit, script runs from a clean "
                               "checkout, figures and metrics regenerate."),
    ]
    y = 4.35
    for k, v in rows:
        add_text(s, ML, y, 1.85, 0.3, k, size=12, bold=True, color=INK)
        add_text(s, ML + 1.95, y, CW - 1.95, 0.3, v, size=12, color=INK)
        y += 0.62
    notes(s, "The project was one two-week Sprint: nine user stories, forty story points, "
             "sixty hours, twenty-four tasks. The only real deviation was day four, when no "
             "probe was available and we had to switch to a public dataset.")


def s_burndown(prs):
    s = new_slide(prs)
    header(s, "02 · THE PROCESS", "Burned down on time — the only slip was the missing probe",
           "Remaining effort at the end of each day, estimated versus actual (hours)")
    add_image_card(s, "fig5_burndown.png", ML, 2.05, CW, 4.35, pad=0.12)
    add_text(s, ML, 6.5, CW, 0.35,
             "60 h committed \u2192 0 h on day 14 · mean 4.0 h/day · peak deviation \u00b12.5 h",
             size=12, bold=True, color=GREEN2, align=PP_ALIGN.CENTER)
    notes(s, "The dashed line is the ideal, the solid line is the actual. Day four is the only "
             "real deviation. From day nine the work ran ahead of plan and the Sprint closed on "
             "day fourteen.")


def s_hardware(prs):
    s = new_slide(prs)
    header(s, "03 · THE HARDWARE", "The sensing path is specified — the probe was not available",
           "Raspberry Pi 5 (2 GB) on hand; FC-28 probe and MCP3008 ADC not available, so the "
           "rig was designed and coded but not assembled")
    add_rect(s, ML, 2.1, 6.2, 4.6, fill=WHITE, line=LINE)
    add_image_fit(s, "fig1b_wiring.png", ML + 0.15, 2.25, 5.9, 3.15)
    add_text(s, ML + 0.3, 5.55, 5.6, 0.95,
             "FC-28 analogue output \u2192 MCP3008 channel 0 \u2192 Raspberry Pi SPI0, CE0.\n"
             "Calibration: 620 counts air-dry, 310 saturated; constants are code parameters "
             "and must be re-measured on a real pot.",
             size=10.5, color=INK, line_spacing=1.15)
    pic = s.shapes.add_picture(str(FIG / "fig1c_pi_photo.jpg"), Inches(7.45), Inches(2.1),
                               height=Inches(4.6))
    add_text(s, 7.45, 6.78, 5.0, 0.25,
             "Raspberry Pi 5 (2 GB), PSU, cables — supplied hardware", size=8.5, color=MUTED)
    notes(s, "No probe was available. The Raspberry Pi 5 was; the wiring diagram is the design "
             "we coded: FC-28 analogue output into an MCP3008 over SPI. The calibration pair "
             "620/310 is a parameter, to be re-measured on a real pot.")


def s_data(prs):
    s = new_slide(prs)
    header(s, "04 · THE DATA", "97 days of 30-minute readings from a public dataset",
           "IoT-based Smart Irrigation Dataset (Mendeley Data, DOI 10.17632/8h6s8y3gz2.1, "
           "CC BY 4.0) — semi-synthetic: environmental columns real, soil moisture simulated")
    # left column stats
    add_rect(s, ML, 2.05, 3.25, 4.35, fill=WHITE, line=LINE)
    items = [("97", "days, 2026-05-12 \u2192 2026-08-16"),
             ("1 \u2192 30 min", "validated and averaged per bin"),
             ("4,656", "rows, Keladi pot"),
             ("40 %", "pump threshold \u2192 saw-tooth")]
    yy = 2.35
    for big, small in items:
        add_text(s, ML + 0.28, yy, 2.75, 0.5, big, size=23, bold=True, color=GREEN)
        add_text(s, ML + 0.28, yy + 0.5, 2.75, 0.4, small, size=10, color=MUTED)
        yy += 1.02
    add_image_card(s, "fig3_timeseries.png", 4.3, 2.05, 8.25, 4.35, pad=0.1)
    notes(s, "With no probe, the data come from a public dataset. Its own notes call it "
             "semi-synthetic. 97 days at one minute; valid minutes are averaged onto the "
             "30-minute grid, 4,656 rows. The moisture is a saw-tooth: the pump fires at "
             "about 40 percent.")


def s_cleaning(prs):
    s = new_slide(prs)
    header(s, "04 · THE SOFTWARE", "Cleaning cut the estimated noise five-fold",
           "Median filter (k = 5) then moving average (k = 5); no noise-free reference, so the "
           "von Neumann estimate from second differences is used")
    add_image_card(s, "fig2_denoise.png", ML, 2.05, 8.55, 4.45, pad=0.1)
    kx = 9.55
    kpis = [("0.436 \u2192 0.088", "noise \u03c3 estimate (pp)"),
            ("119", "isolated spikes moved > 1 pp"),
            ("min\u2013max", "scaling fitted on train only")]
    yy = 2.15
    for big, small in kpis:
        add_rect(s, kx, yy, 3.0, 1.32, fill=WHITE, line=LINE)
        add_text(s, kx + 0.22, yy + 0.16, 2.6, 0.45, big, size=17.5, bold=True, color=GREEN)
        add_text(s, kx + 0.22, yy + 0.72, 2.6, 0.5, small, size=9.5, color=MUTED)
        yy += 1.5
    notes(s, "The cleaning stage validates each minute, averages into 30-minute bins, fills "
             "short gaps, applies a median filter and a moving average. With no noise-free "
             "reference we used a truth-free statistic: the noise estimate falls from 0.44 to "
             "0.09 percentage points.")


def s_models(prs):
    s = new_slide(prs)
    header(s, "04 · THE SOFTWARE", "Five forecasters, one protocol, one held-out window",
           "Chronological 70 / 30 split (3,259 / 1,397 points) · four forecast origins · "
           "24 steps = 12 h at 30 min · metrics in % VWC")
    rows = [
        ("Persistence", "y(t+k) = y(t)", "the floor to beat"),
        ("Linear trend", "OLS on the last 24 h, extrapolated", "fails across pump resets"),
        ("AR(4)", "four lags, recursive forecast", "best held-out accuracy"),
        ("LSTM (24)", "24 units, BPTT from scratch in numpy, direct 24-step output", "3,096 parameters"),
        ("LSTM ensemble", "three seeds averaged", "tests seed variance"),
    ]
    y = 2.2
    for name, how, note in rows:
        add_rect(s, ML, y, CW, 0.68, fill=WHITE, line=LINE, radius=0.12)
        add_text(s, ML + 0.3, y + 0.16, 1.95, 0.35, name, size=13, bold=True, color=GREEN)
        add_text(s, ML + 2.35, y + 0.17, 6.2, 0.35, how, size=11.5, color=INK)
        add_text(s, ML + 8.75, y + 0.17, 3.1, 0.35, note, size=10.5, color=MUTED)
        y += 0.8
    add_text(s, ML, 6.42, CW, 0.35,
             "All models see the same history at the same origins and are scored on identical points.",
             size=10.5, color=MUTED, align=PP_ALIGN.CENTER)
    notes(s, "Five forecasters. Persistence is the floor. Linear trend refits a line on the "
             "last 24 hours. AR four uses four lags recursively. LSTM has 24 hidden units, "
             "written in numpy, and emits the 24 steps directly; three seeds are averaged. "
             "All are scored on the same four origins.")


def s_results(prs):
    s = new_slide(prs)
    header(s, "04 · THE SOFTWARE", "AR(4) wins: RMSE 2.95 % VWC over a 12-hour horizon",
           "Pooled over 4 origins \u00d7 24 steps = 96 forecast points per model")
    # table
    data = [["Model", "RMSE", "MAE", "MAPE", "R\u00b2"],
            ["Persistence", "4.193", "3.280", "6.87 %", "\u22120.269"],
            ["Linear trend", "10.922", "8.511", "17.78 %", "\u22127.612"],
            ["AR(4)", "2.947", "2.160", "4.56 %", "0.373"],
            ["LSTM (24)", "4.235", "2.867", "6.07 %", "\u22120.295"],
            ["LSTM ensemble", "4.606", "2.879", "6.18 %", "\u22120.532"]]
    cols, rows_n = 5, 6
    tx, ty, tw, th = ML, 2.1, 6.05, 3.1
    tbl = s.shapes.add_table(rows_n, cols, Inches(tx), Inches(ty), Inches(tw), Inches(th)).table
    for j, wdt in enumerate([1.75, 1.05, 1.05, 1.0, 1.2]):
        tbl.columns[j].width = Inches(wdt)
    for i in range(rows_n):
        for j in range(cols):
            cell = tbl.cell(i, j)
            cell.text = data[i][j]
            cell.fill.solid()
            cell.fill.fore_color.rgb = GREEN if i == 0 else (WHITE if i % 2 else BG)
            cell.margin_left = Inches(0.08)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(11.5)
                    r.font.name = FONT
                    r.font.bold = (i == 0) or (data[i][0] == "AR(4)")
                    r.font.color.rgb = WHITE if i == 0 else INK
    add_text(s, tx, 5.4, tw, 0.6,
             "AR(4) coefficients sum to 0.995 — a damped continuation of the recent level "
             "and momentum, not a slope pushed forward.",
             size=10, color=MUTED)
    add_image_card(s, "fig9_model_comparison.png", 6.95, 2.1, 5.6, 3.4, pad=0.08)
    notes(s, "On the 97-day record AR four wins with RMSE 2.95 percent, R-squared 0.37. "
             "Persistence is 4.19, the LSTM 4.24, the ensemble 4.61, and the trend model is "
             "worst at 10.9.")


def s_why(prs):
    s = new_slide(prs)
    header(s, "04 · THE SOFTWARE", "Why the ranking flips: the series is a saw-tooth driven by a pump",
           "The irrigation controller resets the moisture whenever it falls below about 40 %")
    add_image_card(s, "fig6_linear_forecast.png", ML, 2.05, 7.35, 3.9, pad=0.08)
    add_image_card(s, "fig8_lstm_forecast.png", 8.35, 2.05, 4.2, 3.9, pad=0.06)
    bullets = [
        "Trend: a straight line on a drying ramp keeps falling through the reset \u2192 worst error.",
        "AR(4): sum of coefficients \u2248 1, so the forecast is damped continuation; error is bounded by the reset size.",
        "LSTM: does not see the pump rule from 12 h of one channel; even the training fit is poor. "
        "Next step: feed the irrigation flag and temperature channels (they are in the dataset).",
    ]
    y = 6.02
    for b in bullets:
        add_text(s, ML, y, CW, 0.3, "\u2022  " + b, size=10.5, color=INK)
        y += 0.33
    notes(s, "The ranking has a mechanical explanation. Trend extrapolates a slope across a "
             "reset; AR four simply continues the recent level, so its error is bounded by the "
             "size of a reset. The LSTM cannot see the controller rule from one channel.")


def s_demo(prs):
    s = new_slide(prs)
    header(s, "05 · DEMO", "A one-page console: Past, Current state, Next 12 hours",
           "Static page, no command line, no network request — open in any browser")
    add_image_card(s, "site_console.png", ML, 2.02, 4.55, 4.6, pad=0.06)
    add_rect(s, 5.6, 2.02, 6.95, 4.6, fill=WHITE, line=LINE)
    add_text(s, 5.95, 2.25, 6.3, 0.3, "LIVE", size=10, bold=True, color=GREEN2)
    add_text(s, 5.95, 2.55, 6.3, 0.9,
             "https://tanzihao123.github.io/\nProjectSem3_2026/",
             size=17, bold=True, color=GREEN, line_spacing=1.1)
    add_line(s, 5.95, 3.55, 12.2, 3.55, color=LINE, width=1)
    add_text(s, 5.95, 3.75, 6.3, 1.9,
             "Past: 97-day record, range buttons, hover readout.\n"
             "Current: last sample, threshold status.\n"
             "Next 12 h: five models from the last observation, AR(4) highlighted.",
             size=12.5, color=INK, line_spacing=1.25)
    add_text(s, 5.95, 5.95, 6.3, 0.4, "Last sample 50.8 % — above threshold.",
             size=10.5, color=MUTED)
    notes(s, "This is the demo. The page has three sections: the 97-day past, the current "
             "state with the threshold status, and the 12-hour forecast from the last "
             "observation. It is a static page on GitHub Pages.")


def s_repro(prs):
    s = new_slide(prs)
    header(s, "WRAP-UP", "Reproducible from one command, honest about boundaries",
           "github.com/tanzihao123/ProjectSem3_2026")
    left = [
        ("One command", "python src/run_pipeline.py\n\u2192 import, clean, analyse, train, evaluate, figures"),
        ("Version control", "commit history follows the task IDs\nAppendix A exports git log"),
        ("Report", "26 pages, 12 figures, 15 tables\ncover, contents, references, appendices"),
    ]
    y = 2.15
    for k, v in left:
        add_rect(s, ML, y, 6.3, 1.2, fill=WHITE, line=LINE)
        add_text(s, ML + 0.3, y + 0.2, 2.1, 0.35, k, size=13, bold=True, color=GREEN)
        add_text(s, ML + 2.5, y + 0.18, 3.6, 0.85, v, size=10.5, color=INK, line_spacing=1.1)
        y += 1.38
    add_rect(s, 7.45, 2.15, 5.1, 3.85, fill=GREEN, line=None)
    add_text(s, 7.8, 2.45, 4.4, 0.3, "WHAT WE LEARNED", size=9.5, bold=True,
             color=RGBColor(0x9F, 0xD3, 0xB1))
    pts = ["Model class has to match the mechanism: a pump-driven saw-tooth needs the "
           "controller as an input.",
           "The dataset is semi-synthetic, so the conclusions must be re-checked on real "
           "measurements.",
           "The pipeline is the artifact: data \u2192 features \u2192 models \u2192 report \u2192 web console."]
    yy = 2.85
    for p in pts:
        add_text(s, 7.8, yy, 4.45, 0.9, "\u2022  " + p, size=11, color=WHITE, line_spacing=1.15)
        yy += 0.95
    add_text(s, ML, 6.45, CW, 0.4, "Thank you — questions welcome.", size=13, bold=True,
             color=GREEN2, align=PP_ALIGN.CENTER)
    notes(s, "To close: one command reproduces the dataset, the models and every figure; the "
             "report and the web console are in the repository. The main lesson is that the "
             "model class has to match the mechanism, and the data are semi-synthetic, so the "
             "numbers need re-checking on real measurements.")


def main():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    for fn in [s_cover, s_contents, s_problem, s_process, s_burndown, s_hardware,
               s_data, s_cleaning, s_models, s_results, s_why, s_demo, s_repro]:
        fn(prs)
    prs.core_properties.title = "Predicting soil moisture with a Raspberry Pi"
    prs.core_properties.author = "Zihao Tan"
    prs.core_properties.subject = "Project Semester 3"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"[deck] wrote {OUT}  slides={len(prs.slides.__iter__.__self__._sldIdLst)}")


if __name__ == "__main__":
    main()
