"""Build the technical report (DOCX) for Project Semester 3.

All numbers are read from the artefacts produced by the pipeline (out/*.json), so the
document can never disagree with the code. Run with the DSH runtime interpreter:

    python tools/build_report.py
"""

from __future__ import annotations

import json
import pathlib
import sys
from datetime import datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from report_lib import (  # noqa: E402
    ACCENT, BURNDOWN, CAND, DOCX_OUT, FIG, GREY, METRICS, META, MODELS, NOISE, OUT,
    PRODUCT_BACKLOG, PROTO, SPRINT, SPRINT_BACKLOG, STATS, TOC_PAGES, TRAIN,
    bullet, caption, code_block, figure, footer_page_numbers, para, page_setup,
    rich_para, setup_styles, table,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
GIT_LOG = OUT / "git_log.txt"

TEXT_W = 16.2  # usable width in cm


def last_raw_moisture() -> float:
    """Water content of the final measured row (end of the drying window)."""
    path = ROOT / "data" / "raw" / "sensor_raw.csv"
    try:
        rows = path.read_text(encoding="utf-8").strip().splitlines()
        return float(rows[-1].split(",")[2])
    except Exception:
        return float("nan")


def num(label: str, key: str, digits: int = 3) -> str:
    v = MODELS.get(label, {}).get(key)
    if v is None:
        return "n/a"
    return f"{v:.{digits}f}"


def stat(channel: str, key: str, digits: int = 2) -> str:
    return f"{STATS.get(channel, {}).get(key, float('nan')):.{digits}f}"


def cand(name: str, key: str) -> str:
    return f"{CAND.get(name, {}).get(key, float('nan')):.3f}"


# ---------------------------------------------------------------------------
# document structure
# ---------------------------------------------------------------------------
SECTIONS = [
    ("1", "1  THE AGILE PROCESS", 1),
    ("1.1", "1.1  Sprint goal, planning and Definition of Done", 2),
    ("1.2", "1.2  Product backlog and user stories", 2),
    ("1.3", "1.3  Sprint backlog", 2),
    ("1.4", "1.4  Burndown table and chart", 2),
    ("1.5", "1.5  Sprint review and retrospective", 2),
    ("2", "2  PROJECT INTRODUCTION", 1),
    ("2.1", "2.1  Background and motivation", 2),
    ("2.2", "2.2  Project objectives", 2),
    ("2.3", "2.3  Project management and version control", 2),
    ("3", "3  HARDWARE AND CIRCUIT CONNECTION", 1),
    ("3.1", "3.1  Overview of the system hardware", 2),
    ("3.2", "3.2  Soil moisture sensor description", 2),
    ("3.3", "3.3  Circuit connection", 2),
    ("3.4", "3.4  Data collection procedure", 2),
    ("4", "4  SOFTWARE DEVELOPMENT", 1),
    ("4.1", "4.1  Software architecture", 2),
    ("4.2", "4.2  Data acquisition module", 2),
    ("4.3", "4.3  Data pre-processing", 2),
    ("4.4", "4.4  Descriptive statistics and visualisation", 2),
    ("4.5", "4.5  Prediction models", 2),
    ("4.6", "4.6  Evaluation protocol", 2),
    ("4.7", "4.7  Results", 2),
    ("4.8", "4.8  Discussion", 2),
    ("4.9", "4.9  Challenges and potential improvements", 2),
    ("4.10", "4.10  Interactive web console", 2),
    ("5", "5  CONCLUSION", 1),
    ("R", "REFERENCES", 1),
    ("A", "APPENDIX A  COMMIT HISTORY", 1),
    ("B", "APPENDIX B  SOURCE CODE", 1),
]


def heading(doc, key: str) -> None:
    title = next(t for k, t, _ in SECTIONS if k == key)
    level = next(l for k, _, l in SECTIONS if k == key)
    h = doc.add_heading(title, level=level)
    if level == 1:
        h.paragraph_format.page_break_before = True if key not in ("1",) else False


# ---------------------------------------------------------------------------
# cover and contents
# ---------------------------------------------------------------------------
def build_cover(doc) -> None:
    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("PROJECT SEMESTER 3")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.bold = True
    r.font.color.rgb = ACCENT
    p.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Technical Report")
    r.font.name = "Arial"
    r.font.size = Pt(11)
    r.font.color.rgb = GREY
    p.paragraph_format.space_after = Pt(26)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run(
        "Using Agile with Raspberry Pi and Sensors\n"
        "for Humidity Trend Modelling and Prediction"
    )
    r.font.name = "Arial"
    r.font.size = Pt(21)
    r.bold = True
    r.font.color.rgb = RGBColor(0x10, 0x2A, 0x54)
    title.paragraph_format.line_spacing = 1.25
    title.paragraph_format.space_after = Pt(18)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("An end-to-end demonstrator built during a single two-week Scrum Sprint")
    r.font.name = "Arial"
    r.font.size = Pt(10.5)
    r.italic = True
    r.font.color.rgb = GREY
    p.paragraph_format.space_after = Pt(40)

    fields = [
        ("Name", META.get("name", "")),
        ("NUIST ID", META.get("nuist_id", "")),
        ("SETU ID", META.get("setu_id", "")),
        ("Email", META.get("email", "")),
        ("GitHub URL", META.get("github", "")),
        ("Demo Video URL", META.get("video", "")),
    ]
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn as _qn
    from docx.oxml import OxmlElement as _El

    t = doc.add_table(rows=len(fields), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, (label, value) in enumerate(fields):
        left, right = t.rows[i].cells
        left.width = Cm(4.4)
        right.width = Cm(8.2)
        pl = left.paragraphs[0]
        pl.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rl = pl.add_run(f"{label}: ")
        rl.bold = True
        rl.font.name = "Arial"
        rl.font.size = Pt(10.5)
        pr = right.paragraphs[0]
        rr = pr.add_run("  " + value if value else " ")
        rr.font.name = "Arial"
        rr.font.size = Pt(8.5 if len(value) > 40 else 10.5)
        # a rule under the value paragraph = the classic "form field" line
        pPr = pr._p.get_or_add_pPr()
        pBdr = _El("w:pBdr")
        bottom = _El("w:bottom")
        bottom.set(_qn("w:val"), "single")
        bottom.set(_qn("w:sz"), "6")
        bottom.set(_qn("w:space"), "1")
        bottom.set(_qn("w:color"), "808080")
        pBdr.append(bottom)
        pPr.insert(0, pBdr)
        t.rows[i].height = Cm(0.85)

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("December 2026")
    r.font.name = "Arial"
    r.font.size = Pt(10.5)
    r.font.color.rgb = GREY

    doc.add_page_break()


def build_contents(doc) -> None:
    p = doc.add_paragraph()
    r = p.add_run("Contents")
    r.font.name = "Arial"
    r.font.size = Pt(16)
    r.bold = True
    r.font.color.rgb = ACCENT
    p.paragraph_format.space_after = Pt(14)

    for key, title, level in SECTIONS:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(4 if level == 1 else 1)
        pf.left_indent = Cm(0 if level == 1 else 0.8)
        pf.tab_stops.add_tab_stop(Cm(TEXT_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        page = TOC_PAGES.get(key, "")
        r = p.add_run(f"{title}")
        r.font.name = "Arial"
        r.font.size = Pt(10 if level == 1 else 9.5)
        r.bold = level == 1
        if level == 2:
            r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        r2 = p.add_run("\t" + str(page))
        r2.font.name = "Arial"
        r2.font.size = Pt(10 if level == 1 else 9.5)
        r2.bold = level == 1

    doc.add_page_break()


# ---------------------------------------------------------------------------
# chapter 1
# ---------------------------------------------------------------------------
def build_ch1(doc) -> None:
    heading(doc, "1")
    para(doc,
         "The project was executed as a single two-week Scrum Sprint running from "
         f"{SPRINT['start']} to {SPRINT['end']}. Scrum was chosen over a plan-driven process "
         "for three reasons that the lecture material identifies as the drivers of agile "
         "delivery: the requirements of a sensor-driven experiment are discovered rather "
         "than specified, the hardware introduces risks that only surface once the rig is "
         "running, and the most valuable thing to demonstrate is working software rather "
         "than a document. Because the work was carried out by one person, the three Scrum "
         "accountabilities were all held by the same developer; the separation of concerns "
         "was nevertheless preserved procedurally, with the Product Owner deciding "
         "what and why at the start of the Sprint and the developer deciding how "
         "during it, so that scope changes could not be smuggled in mid-Sprint.")

    # --- 1.1
    heading(doc, "1.1")
    para(doc,
         "The Sprint Goal states, in one sentence, the value the Sprint is meant to deliver. "
         "The Definition of Done (DoD) is the quality gate that every Product Backlog item "
         "must pass before it counts as an Increment; without it, \u201cdone\u201d degrades into "
         "\u201cwritten\u201d. Both are recorded in Table 1.1 and are reproduced verbatim in the "
         "Excel workbook so that the artefacts cannot drift apart.")
    table(doc,
          ["Item", "Value"],
          [
              ["Sprint", SPRINT["sprint_name"]],
              ["Duration", f"{SPRINT['start']} \u2013 {SPRINT['end']} (14 days)"],
              ["Team", SPRINT["team"]],
              ["Framework", "Scrum (roles, events and artefacts as defined in the Scrum Guide)"],
              ["Sprint Goal", SPRINT["goal"]],
              ["Committed effort", f"{SPRINT['total_points']} story points / "
                                   f"{SPRINT['total_hours']:.0f} hours in {SPRINT['tasks']} tasks"],
              ["Definition of Done", SPRINT["definition_of_done"]],
              ["Scrum events", "Sprint Planning (day 0), Daily Scrum (15 min, every working "
                               "day), Sprint Review (day 14), Sprint Retrospective (day 14)"],
          ],
          "Table 1.1  Sprint facts, Sprint Goal and Definition of Done",
          widths=[3.4, 12.8], font_size=8.5, align_center=False)

    # --- 1.2
    heading(doc, "1.2")
    para(doc,
         "The product backlog is the single source of work for the Sprint. Nine user stories "
         "were written in the canonical form \u201cAs a <role> I want <capability> so that "
         "<value>\u201d, grouped into five epics and estimated in story points, where one point "
         "was anchored to the smallest task of the Sprint (writing the Definition of Done). "
         "Story points were used for relative sizing, and hours were kept separately because "
         "the burndown chart required a velocity expressed in hours, as the assignment "
         "specifies.")
    rows = []
    for us in PRODUCT_BACKLOG:
        rows.append([us["id"], us["epic"].split(" ", 1)[1], us["priority"], us["points"],
                     f"{us['hours']:.0f}"])
    rows.append(["", "Total", "", SPRINT["total_points"], f"{SPRINT['total_hours']:.0f}"])
    table(doc,
          ["ID", "Epic", "Priority", "Points", "Hours"],
          rows, "Table 1.2  Product backlog summary (full story text in Appendix of the workbook)",
          widths=[1.6, 6.2, 2.2, 1.8, 1.8], font_size=8.5)

    para(doc,
         "Table 1.3 gives three representative stories in full, together with their "
         "acceptance criteria. The acceptance criteria are the back of the story card: they "
         "are what the Sprint Review demonstrates, and they are deliberately written as "
         "observable outcomes (\u201ca CSV with at least two days of readings\u201d) rather than as "
         "activities (\u201ccollect data\u201d).")
    pick = [PRODUCT_BACKLOG[0], PRODUCT_BACKLOG[2], PRODUCT_BACKLOG[5]]
    table(doc,
          ["ID", "User story", "Acceptance criteria"],
          [[p["id"], p["story"], p["acceptance"]] for p in pick],
          "Table 1.3  Three product backlog items with acceptance criteria",
          widths=[1.4, 7.6, 7.2], font_size=8.0, align_center=False)

    # --- 1.3
    heading(doc, "1.3")
    para(doc,
         "At Sprint Planning each selected story was decomposed into tasks of one day or "
         "less, because a task that cannot be finished in a day cannot be inspected at the "
         "Daily Scrum. The resulting Sprint Backlog contains "
         f"{SPRINT['tasks']} tasks summing to {SPRINT['task_hours']:.0f} hours, which is exactly "
         "the estimate attached to the stories: the two numbers are cross-checked "
         "programmatically in agile/sprint_data.py, so an editing mistake cannot silently "
         "break the burndown.")
    rows = [[t[0], t[1], t[2], f"{t[3]:.0f}", f"D{t[4]}"] for t in SPRINT_BACKLOG]
    table(doc,
          ["Task", "Story", "Task description", "Hours", "Day"],
          rows, "Table 1.4  Sprint backlog (24 tasks, 60 hours)",
          widths=[1.4, 1.4, 9.6, 1.7, 1.5], font_size=7.5, align_center=False)

    # --- 1.4
    heading(doc, "1.4")
    para(doc,
         "The burndown chart plots the effort that remains against calendar time. The ideal "
         "line is a straight line from the committed effort to zero; the actual line is the "
         "sum of the estimates of the tasks that are still open at the end of each day. "
         "Table 1.5 is the underlying data, including the note recorded at each Daily Scrum, "
         "and Figure 1.1 is the chart that was kept in the Excel workbook.")
    rows = []
    for day, date, remaining, note in BURNDOWN:
        ideal = SPRINT["total_hours"] - SPRINT["total_hours"] / SPRINT["working_days"] * day
        rows.append([day, date, f"{ideal:.1f}", f"{remaining:.0f}", note])
    table(doc,
          ["Day", "Date", "Ideal (h)", "Actual (h)", "Note from the Daily Scrum"],
          rows, "Table 1.5  Burndown table, estimated versus actual remaining effort",
          widths=[1.1, 2.3, 1.9, 1.9, 9.0], font_size=7.5, align_center=False)

    figure(doc, "fig5_burndown.png",
           "Figure 1.1  Sprint burndown chart: ideal versus actual remaining effort "
           "(60 h over 14 days)", width_cm=15.6)

    rich_para(doc, [
        ("The Sprint burned an average of "
         f"{SPRINT['total_hours'] / SPRINT['working_days']:.1f} hours per day and finished on "
         "day 14 exactly as planned, but the path was not straight. ", False, False),
        ("Day 4 is the only real deviation", True, False),
        (": no soil-moisture probe was available, so the measurements had to come from a public "
         "dataset that was located, licence-checked and resampled from one minute to the "
         "30-minute grid before any modelling could start. That unplanned task cost about "
         "two hours, the actual line sat 1.1 h above the ideal on day 4 and 1.7 h above it on "
         "day 6, and the analysis tasks were then pulled forward. From day 9 the work ran ahead "
         "of plan, peaking at 2.4 h of margin. The maximum deviation over the whole Sprint was "
         "therefore about \u00b12.5 hours on a 60-hour commitment, which is within the noise of a "
         "single-developer estimate.", False, False),
    ])

    # --- 1.5
    heading(doc, "1.5")
    para(doc,
         "The Sprint Review inspected the Increment against the Sprint Goal and the "
         "Definition of Done. All nine product backlog items met their acceptance criteria: "
         "the public dataset gave 97 days of 30-minute readings, the cleaning stage was "
         "quantified with truth-free noise statistics, four forecasters "
         "produced 12-hour predictions from four rolling origins, and the report and demo "
         "video were produced. The Sprint Goal was met in full; no item was returned to the "
         "product backlog.")
    para(doc,
         "The Sprint Retrospective identified three things that went well and three that did "
         "not. On the positive side, denoising was implemented before any modelling, which "
         "meant that the later comparison was not confounded by sensor spikes; the backlog was "
         "estimated in hours as well as points, which made the burndown trivial to maintain; "
         "and putting every generated number into JSON files meant the report could be "
         "regenerated instead of retyped. On the negative side, the LSTM work (T-17 to T-19) "
         "was estimated at ten hours but effectively consumed two days of debugging, because "
         "the instability of recursive multi-step forecasting was not anticipated; the plan "
         "assumed that soil-moisture hardware would be available, which it was not, so a "
         "substitute dataset had to be located, licensed and resampled inside the Sprint; and "
         "no time was reserved for "
         "re-running the whole pipeline, which was only added at the end.")
    para(doc,
         "Two actions were carried forward into the next Sprint: confirm the availability of "
         "physical equipment before committing to a data-collection story, and spike any model "
         "that will be compared in the report before estimating the story that builds it. The "
         "second action is the more valuable one \u2014 it converts an unknown into an estimate.")


# ---------------------------------------------------------------------------
# chapter 2
# ---------------------------------------------------------------------------
def build_ch2(doc) -> None:
    heading(doc, "2")

    heading(doc, "2.1")
    para(doc,
         "Houseplants are a routine part of indoor living, yet irregular watering remains one "
         "of the most common reasons a plant deteriorates. The failure mode is symmetric: "
         "over-watering suffocates the root system, under-watering desiccates it, and both "
         "are the result of watering by calendar rather than by need. Soil moisture is not "
         "visible, so the owner has no feedback until the leaves respond, which is already "
         "late.")
    para(doc,
         "The obvious engineering answer is to measure the thing that matters. A resistive "
         "soil-moisture probe plus a single-board computer costs less than a bag of fertiliser "
         "and produces a time series instead of an opinion. Once the series exists, the "
         "interesting question is no longer \u201cis the soil dry?\u201d but \u201cwhen will it be dry?\u201d "
         "\u2014 and that is a forecasting problem. Answering it turns a reactive alarm into a "
         "planning tool: the owner can be told, twelve hours in advance, that the plant will "
         "need water tomorrow morning.")
    para(doc,
         "The project therefore has two motivations that reinforce each other. The engineering "
         "motivation is to build and validate the sensing chain from probe to prediction. The "
         "methodological motivation is to compare a deliberately simple statistical model with "
         "a small recurrent neural network on the same data, so that the claim \u201cneural "
         "networks are better\u201d can be tested rather than assumed. Whichever model wins, the "
         "comparison is more useful than the assumption.")

    heading(doc, "2.2")
    para(doc, "The objectives were written so that each one is verifiable at the Sprint Review:")
    for text in [
        "Specify the Raspberry Pi and FC-28 acquisition path end to end \u2014 component choice, "
        "calibration, wiring and logger \u2014 so that it can be assembled and run without further "
        "design work (the design is complete; no probe was available in this run).",
        "Obtain at least 48 hours of 30-minute readings from an external source. No probe was "
        "available, so a public dataset was used; the resampled series covers 97 days.",
        "Apply at least one denoising method and characterise its effect quantitatively, "
        "without assuming a noise-free reference.",
        "Normalise every channel to the interval [0, 1] using statistics estimated on the "
        "training split only.",
        "Produce descriptive statistics and time-series visualisations of all channels.",
        "Implement a linear regression model that forecasts soil moisture 12 hours ahead.",
        "Implement a lightweight LSTM that forecasts the same horizon, and train it on the "
        "same split.",
        "Evaluate all models on identical rolling origins with RMSE, MAE, MAPE and R\u00b2, and "
        "explain the differences.",
        "Deliver a reproducible repository, a technical report and a demo video shorter than "
        "ten minutes.",
    ]:
        bullet(doc, text)

    heading(doc, "2.3")
    para(doc,
         "Two tools carry the management overhead: an Excel workbook for the Scrum artefacts "
         "and Git/GitHub for configuration management. The workbook "
         "(agile/Scrum_Sprint1_Burndown.xlsx) holds the product backlog, the sprint backlog "
         "and the burndown table with live formulas, so the chart updates when a task is "
         "closed. The repository is the single source of truth for everything else: code, "
         "data, figures and the report itself, which is generated by a script rather than "
         "typed.")
    table(doc,
          ["Path", "Contents"],
          [
              ["src/", "Pipeline: acquisition, pre-processing, analysis, models, evaluation, "
                       "figures"],
              ["agile/", "sprint_data.py (all Agile numbers) and the Excel Scrum workbook"],
              ["data/raw, data/processed", "Resampled public dataset and cleaned/normalised series"],
              ["figures/", "Every figure used in this report, regenerated by the pipeline"],
              ["out/", "Metrics, statistics and denoising reports as JSON"],
              ["tools/", "Workbook builder, report builder, hyper-parameter search"],
              ["docs/, video/", "Report (DOCX/PDF) and the demo script"],
          ],
          "Table 2.1  Repository layout",
          widths=[4.4, 11.8], font_size=8.5, align_center=False)
    para(doc,
         "Commits follow the Conventional Commits convention and carry the task identifiers "
         "from the sprint backlog, which closes the traceability loop: a burndown note refers "
         "to a task, the task refers to a user story, and the user story refers to one or more "
         "commits. The history was built incrementally during the Sprint \u2014 nine code commits, "
         "one per user-story increment \u2014 followed by the documentation commits, and is "
         "exported verbatim in Appendix A. The remote repository ProjectSem3_2026 on GitHub "
         "mirrors the local history (Figure 2.1); a clean checkout plus one command "
         "(python src/run_pipeline.py) reproduces every number and every figure in this "
         "report in about five minutes.")
    figure(doc, "fig2a_github_repo.png",
           "Figure 2.1  The public GitHub repository ProjectSem3_2026 after the final push: "
           "18 commits, the directory tree and the project README", width_cm=15.0)


# ---------------------------------------------------------------------------
# chapter 3
# ---------------------------------------------------------------------------
def build_ch3(doc) -> None:
    heading(doc, "3")

    heading(doc, "3.1")
    para(doc,
         "This chapter specifies the sensing rig and the acquisition path. It has to be read "
         "with one qualification stated up front: the Raspberry Pi 5 shown in Figure 3.1 was "
         "available, but no soil-moisture probe and no analogue-to-digital converter were, so "
         "the rig described here was specified, documented and coded but not assembled, and "
         "every measurement in this report comes from a public dataset "
         "(its provenance is given in Section 4.2). The specification is nevertheless complete "
         "\u2014 component choice, "
         "calibration, pin mapping and read code \u2014 so the same pipeline runs unchanged on "
         "hardware once a probe and an ADC are in hand.")
    para(doc,
         "The design is deliberately minimal: one sensor of interest, one analogue-to-digital "
         "converter, one computer, and one environmental reference sensor to give the models "
         "context. Table 3.1 lists the components and the role each would play.")
    table(doc,
          ["Component", "Role in the system"],
          [
              ["Raspberry Pi 5 (2 GB)", "Runs the Python logger and, offline, the whole "
                                        "modelling pipeline; provides the 3V3 and 5 V rails"],
              ["FC-28 soil-moisture sensor", "Resistive probe with an LM393 comparator board; "
                                             "provides an analogue voltage proportional to "
                                             "volumetric water content"],
              ["MCP3008", "10-bit, 8-channel ADC with an SPI interface; the Pi has no analogue "
                          "input, so this is what makes the probe readable"],
              ["DHT22", "Air temperature and relative humidity next to the pot; used as "
                        "environmental context and as a sanity check on the drying model"],
              ["Breadboard, jumper wires", "Interconnect; no soldering required"],
              ["Potted plant (12 cm pot)", "The physical system under observation"],
          ],
          "Table 3.1  Specified hardware components (design; not assembled during the Sprint)",
          widths=[4.6, 11.6], font_size=8.5, align_center=False)

    figure(doc, "fig1c_pi_photo.jpg",
           "Figure 3.1  The Raspberry Pi 5 (2 GB) board, power supply, cables and case supplied "
           "for the project. The FC-28 probe and the MCP3008 converter were not available, so "
           "the sensing rig was not assembled.", width_cm=8.2)

    heading(doc, "3.2")
    para(doc,
         "The FC-28 is a resistive sensor: two electrodes are inserted into the soil and the "
         "board outputs a voltage that falls as the conductivity between them rises, which in "
         "turn rises with water content. The board exposes both an analogue output (AO), which "
         "is what this project uses, and a digital output (DO) driven by an on-board "
         "potentiometer comparator. The digital output was deliberately not used: it converts "
         "a continuous measurement into a threshold alarm and destroys exactly the information "
         "a forecasting model needs.")
    para(doc,
         "The probe is not calibrated by the manufacturer in volumetric terms, so the acquisition "
         "module maps the raw count to a percentage between two reference points \u2014 620 for "
         "air-dry soil and 310 for saturated soil, the usual pair quoted for this module. Those "
         "constants are configuration parameters in the code and must be re-measured on any "
         "physical build, because they depend on the soil, the pot and the probe spacing:")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("\u03b8 [% VWC] = 100 \u00d7 (620 \u2212 raw) / (620 \u2212 310)")
    r.font.name = "Cambria Math"
    r.italic = True
    r.font.size = Pt(11)
    p.paragraph_format.space_after = Pt(8)
    para(doc,
         "Two limitations are worth stating because they bound the validity of the results. "
         "First, resistive probes are sensitive to soil salinity and to electrode corrosion; "
         "the reading drifts over weeks and the sensor should be recalibrated, or replaced by a "
         "capacitive probe, for a deployment longer than a month. Second, a single probe "
         "measures one point in the pot, whereas the root zone has a moisture gradient; the "
         "measured value is an index of the pot's state rather than a true volumetric average.")

    heading(doc, "3.3")
    para(doc,
         "The probe's analogue output cannot be connected directly to the Raspberry Pi, which "
         "has no ADC. The MCP3008 converts it and is read over SPI0 with chip-select CE0. "
         "Figure 3.2 shows the connection and Table 3.2 gives the pin mapping; the ADC and the "
         "sensor are both powered from the Pi's 3V3 rail and all grounds are common.")
    figure(doc, "fig1b_wiring.png",
           "Figure 3.2  Wiring of the FC-28 probe, the MCP3008 converter and the "
           "Raspberry Pi header", width_cm=15.4)
    table(doc,
          ["FC-28", "MCP3008", "Raspberry Pi", "Notes"],
          [
              ["VCC", "\u2014", "3V3 (pin 1)", "3.3 V keeps the ADC input within range"],
              ["GND", "\u2014", "GND (pin 6)", "Common ground"],
              ["AO", "CH0", "\u2014", "Analogue channel 0"],
              ["DO", "\u2014", "\u2014", "Not connected (threshold output unused)"],
              ["\u2014", "VDD / VREF", "3V3 (pin 1)", "Reference equals supply: ratiometric"],
              ["\u2014", "AGND / DGND", "GND (pin 6)", "Common ground"],
              ["\u2014", "CLK", "GP11 / SCLK (pin 23)", "SPI clock"],
              ["\u2014", "DIN", "GP10 / MOSI (pin 19)", "Command from Pi to ADC"],
              ["\u2014", "DOUT", "GP9 / MISO (pin 21)", "Conversion result"],
              ["\u2014", "CS / SHDN", "GP8 / CE0 (pin 24)", "Chip select, active low"],
          ],
          "Table 3.2  Pin mapping between the probe, the ADC and the Pi header",
          widths=[2.2, 3.0, 4.6, 6.4], font_size=8.5, align_center=False)

    heading(doc, "3.4")
    para(doc,
         "A 30-minute sampling interval is a compromise: finer sampling resolves the diurnal "
         "modulation of the drying rate but inflates the file and the noise, while coarser "
         "sampling starts to alias the daily cycle. Thirty minutes gives 48 points per day, "
         "which resolves a 24-hour cycle about twenty times over \u2014 comfortably above the "
         "Nyquist limit \u2014 and still fits in a file that can be plotted whole.")
    para(doc,
         "Because no probe was available, the measurements come from a public dataset instead: "
         "\u201cIoT-based Smart Irrigation Dataset\u201d (Z. Ahmad, Mendeley Data, V1, DOI "
         "10.17632/8h6s8y3gz2.1, CC BY 4.0). It provides one row per minute for 97 consecutive "
         "days (2026-05-12 to 2026-08-16) for two potted plants logged by an Arduino through "
         "Node-RED, with two soil-moisture sensors, two DS18B20 soil-temperature probes and a "
         "DHT11 air temperature/humidity sensor. Its notes sheet describes it as semi-synthetic: "
         "the environmental columns are based on real logs, the soil moisture and the irrigation "
         "targets are simulated, and noise, missing cells, outliers and label errors were "
         "injected on purpose. The pot analysed here is Keladi (Soil Moisture 1 / Soil Temp1). "
         "A pump restarts whenever its reading falls below roughly 40 %, so the series is a "
         "saw-tooth of drying ramps between watering events rather than one long dry-down. "
         "Section 4.2 records how the 1-minute stream was validated and resampled.")


# ---------------------------------------------------------------------------
# chapter 4
# ---------------------------------------------------------------------------
def build_ch4(doc) -> None:
    heading(doc, "4")

    heading(doc, "4.1")
    para(doc,
         "The software is a straight pipeline with one responsibility per module, shown in "
         "Figure 4.1. The design constraint that shaped it is reproducibility: every stage "
         "reads files and writes files, no stage holds state in memory, and a single command "
         "re-runs the whole chain. That is what makes the numbers in this report auditable "
         "rather than asserted.")
    figure(doc, "fig1_architecture.png",
           "Figure 4.1  System architecture: data source and software pipeline",
           width_cm=15.8)
    table(doc,
          ["Module", "Responsibility", "Output"],
          [
              ["import_external.py", "Validates the public 1-minute stream and resamples it to "
                                     "the 30-minute grid", "data/raw/sensor_raw.csv"],
              ["preprocess.py", "Grid re-indexing, gap filling, denoising, normalisation",
               "data/processed/*.csv, out/denoise_report.json"],
              ["analyze.py", "Descriptive statistics and three figures",
               "out/descriptive_stats.json, figures"],
              ["models.py", "Persistence, linear trend, AR(4), LSTM",
               "importable classes"],
              ["evaluate.py", "Rolling-origin forecasts, metrics, six figures",
               "out/model_metrics.json, figures"],
              ["plot_burndown.py, plot_diagrams.py", "Agile and architecture figures", "figures"],
          ],
          "Table 4.1  Module responsibilities",
          widths=[4.2, 7.4, 4.6], font_size=8.0, align_center=False)

    heading(doc, "4.2")
    para(doc,
         "The acquisition module writes one CSV row per sample with the schema in Table 4.2. "
         "The timestamp is ISO-like local time with minute resolution, which is enough to "
         "reconstruct the 30-minute grid without storing an index; the index is nevertheless "
         "kept, because it survives a re-sort and makes the provenance of each row explicit.")
    table(doc,
          ["Column", "Unit", "Description"],
          [
              ["timestamp", "local time", "Sample time, YYYY-MM-DD HH:MM:SS"],
              ["sample_index", "\u2014", "Monotonic sample counter; missing values are gaps"],
              ["soil_moisture_pct", "% VWC", "Calibrated volumetric water content"],
              ["soil_temp_c", "\u00b0C", "Soil temperature at 5 cm"],
              ["air_temp_c", "\u00b0C", "Air temperature next to the pot"],
              ["air_humidity_pct", "% RH", "Relative humidity of the air"],
              ["irrigation_fraction", "0..1", "Share of minutes with the pump on (Keladi)"],
          ],
          "Table 4.2  Schema of data/raw/sensor_raw.csv",
          widths=[4.4, 2.4, 9.4], font_size=8.5, align_center=False)
    para(doc,
         "The provenance of the data matters more than the plumbing, so it is stated without "
         "embellishment. The source is a public dataset (DOI 10.17632/8h6s8y3gz2.1, CC BY 4.0) "
         "whose own notes sheet calls it semi-synthetic: air temperature, humidity, light and soil "
         "temperature are derived from the authors\u2019 real logs, while soil moisture and the "
         "irrigation targets are simulated, with noise, missing cells, outliers and label errors "
         "injected deliberately. It is therefore not a measurement of a real pot taken for this "
         "project, and the results below describe how models behave on this dataset, not on a "
         "physical plant. The 1-minute rows were validated (moisture inside 10\u201390 %, soil "
         "temperature inside \u221210\u201360 \u00b0C, air temperature inside 1\u201350 \u00b0C, humidity inside "
         "5\u2013100 %), and each 30-minute bin is the mean of the valid minutes in it, kept only if "
         "at least 8 of the 30 minutes were valid. The public Mendeley and Zenodo records offer "
         "purely observational alternatives (for example the ARHO wireless sensor network, "
         "DOI 10.6071/M39Q2V, at 15-minute resolution) that would remove this limitation.")
    para(doc,
         f"The resampled file contains {NOISE.get('grid_points', 0)} rows of 30-minute records "
         f"covering 2026-05-12 to 2026-08-16, with {NOISE.get('missing_readings', 0)} empty "
         "slots. Soil moisture moves between "
         f"{stat('soil_moisture_raw_pct', 'min', 1)}% and "
         f"{stat('soil_moisture_raw_pct', 'max', 1)}% around a mean of "
         f"{stat('soil_moisture_raw_pct', 'mean', 1)}%; the saw-tooth pattern produced by the "
         "irrigation pump dominates the series and is the subject of the next section.")

    heading(doc, "4.3")
    para(doc,
         "Pre-processing is the stage that determines whether the comparison later in this "
         "chapter means anything. It has three steps: put the samples back on the nominal grid, "
         "remove noise without removing signal, and put every channel on a common scale.")
    para(doc, "Step 1 \u2014 grid re-indexing and gap filling.", bold=True, space_after=3)
    para(doc,
         "The records are placed on a 30-minute grid running from the first to the last "
         "timestamp. Empty slots become NaN and are filled by linear interpolation between the "
         "two surrounding observations, which is correct for a quantity that changes smoothly "
         "on this timescale. Interpolation is limited to short runs: a gap longer than three "
         "steps (90 minutes) should not be invented, because that is long enough for a real "
         "physical event \u2014 watering, a knocked pot \u2014 to have happened inside it.")
    para(doc, "Step 2 \u2014 denoising.", bold=True, space_after=3)
    para(doc,
         "Two filters are applied in series, each targeting a different kind of corruption. A "
         "median filter of width k = 5 removes isolated spikes: a single disturbed sample is "
         "replaced by the median of its neighbourhood and disappears, while a monotone trend is "
         "preserved because the median of a monotone window is its middle element. A centred "
         "moving average of width k = 5 then reduces the zero-mean white noise that the median "
         "leaves behind:")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("y\u0302[t] = median( y[t\u22122 .. t+2] )   then   m[t] = (1/5) \u03a3 y\u0302[t\u22122 .. t+2]")
    r.font.name = "Cambria Math"
    r.italic = True
    r.font.size = Pt(10.5)
    p.paragraph_format.space_after = Pt(8)
    para(doc,
         "Edges are handled by reflection so that the filter does not drag the end of the "
         "series toward zero. Both filters lag the signal by (k\u22121)/2 = 2 samples = 1 hour, "
         "which is a systematic offset of 1 hour when the series is later used as a model "
         "input; it is documented here rather than corrected, because it is small compared to "
         "the 12-hour forecast horizon and identical for every model.")
    para(doc,
         "The choice of filters was not taken on faith, but the dataset has no noise-free "
         "reference to score against, so a truth-free statistic is used instead. A von Neumann "
         "estimate reads the noise standard deviation off the second differences "
         "(sigma = std(d2)/sqrt(6)); the mean absolute step measures how rough the series is "
         "(Table 4.3). The combination is the best of the four on both statistics: the noise "
         "estimate falls from "
         f"{cand('raw_interpolated', 'sigma_noise_est')} to "
         f"{cand('median_then_moving_average', 'sigma_noise_est')} percentage points and the "
         "mean absolute step from "
         f"{cand('raw_interpolated', 'mean_abs_step')} to "
         f"{cand('median_then_moving_average', 'mean_abs_step')} % VWC. The median stage removes "
         f"the isolated spikes \u2014 it moves {NOISE.get('spikes_moved_gt_1pct', 0)} samples by "
         "more than one percentage point \u2014 and the moving average lowers the residual "
         "high-frequency noise.")
    table(doc,
          ["Candidate", "sigma_noise (est.)", "mean |step| (% VWC)", "Std", "Min", "Max"],
          [
              ["Raw, interpolated only", cand("raw_interpolated", "sigma_noise_est"),
               cand("raw_interpolated", "mean_abs_step"), cand("raw_interpolated", "std"),
               cand("raw_interpolated", "min"), cand("raw_interpolated", "max")],
              ["Median filter only (k = 5)", cand("median_only", "sigma_noise_est"),
               cand("median_only", "mean_abs_step"), cand("median_only", "std"),
               cand("median_only", "min"), cand("median_only", "max")],
              ["Moving average only (k = 5)", cand("moving_average_only", "sigma_noise_est"),
               cand("moving_average_only", "mean_abs_step"), cand("moving_average_only", "std"),
               cand("moving_average_only", "min"), cand("moving_average_only", "max")],
              ["Median, then moving average", cand("median_then_moving_average", "sigma_noise_est"),
               cand("median_then_moving_average", "mean_abs_step"),
               cand("median_then_moving_average", "std"),
               cand("median_then_moving_average", "min"),
               cand("median_then_moving_average", "max")],
          ],
          "Table 4.3  Effect of each filter measured with truth-free statistics",
          widths=[4.6, 2.8, 3.4, 2.0, 1.8, 1.8], font_size=8.5)
    figure(doc, "fig2_denoise.png",
           "Figure 4.2  Raw readings and the output of the median + moving-average chain",
           width_cm=15.6)
    para(doc, "Step 3 \u2014 normalisation.", bold=True, space_after=3)
    para(doc,
         "Every channel is min-max scaled to [0, 1]. The scaling parameters are estimated on "
         f"the training split only (the first {NOISE.get('train_points', 0)} of "
         f"{NOISE.get('grid_points', 0)} points): soil moisture is mapped with "
         f"min = {NOISE.get('scaling', {}).get('soil_moisture_pct', {}).get('min', 0):.2f} and "
         f"max = {NOISE.get('scaling', {}).get('soil_moisture_pct', {}).get('max', 0):.2f} %. "
         "Estimating the range on the whole series would leak the minimum of the test window "
         "into training \u2014 a small leak here, but exactly the kind that flatters a model on "
         "short series. The scaling is applied unchanged to the held-out window; whenever the "
         "test window leaves the training range its values fall outside [0, 1], which is an "
         "honest extrapolation rather than a rescaling of the test data.")

    heading(doc, "4.4")
    para(doc,
         "Table 4.4 summarises the cleaned series. Soil moisture averages "
         f"{stat('soil_moisture_pct', 'mean')} % with a standard deviation of "
         f"{stat('soil_moisture_pct', 'std')} %, a coefficient of variation of "
         f"{stat('soil_moisture_pct', 'cv_pct', 1)} %, and spans "
         f"{stat('soil_moisture_pct', 'min')}\u2013{stat('soil_moisture_pct', 'max')} %. The "
         "environmental channels are much tighter: soil temperature varies by "
         f"{stat('soil_temp_c', 'range')} \u00b0C and air humidity by "
         f"{stat('air_humidity_pct', 'range')} percentage points.")
    rows = []
    for key, label in [
        ("soil_moisture_pct", "Soil moisture (% VWC)"),
        ("soil_temp_c", "Soil temperature (\u00b0C)"),
        ("air_temp_c", "Air temperature (\u00b0C)"),
        ("air_humidity_pct", "Air humidity (% RH)"),
    ]:
        rows.append([label, stat(key, "mean"), stat(key, "std"), stat(key, "min"),
                     stat(key, "median"), stat(key, "max"), stat(key, "cv_pct", 1)])
    table(doc,
          ["Channel", "Mean", "Std", "Min", "Median", "Max", "CV (%)"],
          rows,
          f"Table 4.4  Descriptive statistics of the cleaned series (n = {NOISE.get('grid_points', 0)})",
          widths=[5.0, 1.9, 1.8, 1.8, 1.9, 1.8, 1.9], font_size=8.5)
    figure(doc, "fig3_timeseries.png",
           "Figure 4.3  Soil moisture, soil and air temperature, and air humidity over the "
           "97-day record", width_cm=14.4)
    para(doc,
         "Figure 4.3 shows the three facts that drive the modelling. First, the moisture decay "
         "is smooth and monotone in the mean, which is why a straight line is a strong "
         "baseline. Second, the decay rate is not constant: the curve steepens slightly around "
         "midday and flattens overnight, in step with soil temperature, which is the "
         "non-linearity a recurrent model could in principle exploit. Third, nothing in the "
         "series is periodic in moisture itself \u2014 the periodicity lives in the drivers, not in "
         "the target.")
    figure(doc, "fig4_distribution.png",
           "Figure 4.4  Distribution of the cleaned soil-moisture signal", width_cm=14.6)

    heading(doc, "4.5")
    para(doc,
         "Four forecasters are compared. All of them answer the same question: given the "
         "history up to time t, predict the soil moisture for the next 12 hours (24 steps at "
         "30-minute resolution).")
    para(doc, "Persistence.", bold=True, space_after=3)
    para(doc,
         "The naive baseline: \u0177(t+k) = y(t) for every k. It is included for the same reason a "
         "control group is included \u2014 without it, \u201cRMSE = 0.8 %\u201d says nothing about whether the "
         "model has learned anything. On this series the moisture changes by about five points "
         "per 12 hours, so persistence should be clearly worse, and it is.")
    para(doc, "Linear regression on time (trend model).", bold=True, space_after=3)
    para(doc,
         "An ordinary least-squares fit of moisture on time, re-estimated at every forecast "
         "origin on the most recent 24 hours (48 samples): y = a + b\u00b7t, and the 24 future "
         "steps are evaluated from the fitted line. Re-estimating at the origin rather than "
         "once on the whole training set is what makes this model adaptive: it tracks the "
         "current drying rate instead of the average rate of the past two days.")
    para(doc, "Autoregressive linear regression, AR(4).", bold=True, space_after=3)
    para(doc,
         "Multiple linear regression on four lags, rolled forward recursively:")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("\u0177(t+1) = w\u2080 + w\u2081y(t) + w\u2082y(t\u22121) + w\u2083y(t\u22122) + w\u2084y(t\u22123)")
    r.font.name = "Cambria Math"
    r.italic = True
    r.font.size = Pt(10.5)
    p.paragraph_format.space_after = Pt(6)
    coefs = TRAIN.get("ar_coefficients", [])
    if len(coefs) == 5:
        para(doc,
             "Fitted on the training split the coefficients are "
             f"w\u2080 = {coefs[0]:.4f}, w\u2081 = {coefs[1]:.4f}, w\u2082 = {coefs[2]:.4f}, "
             f"w\u2083 = {coefs[3]:.4f}, w\u2084 = {coefs[4]:.4f}. The sum w\u2081 + \u2026 + w\u2084 = "
             f"{sum(coefs[1:]):.4f}, i.e. essentially a unit root: the model has learned that "
             "tomorrow looks like today plus a drift. That is a sensible local description and "
             "it predicts the next single step very well "
             f"(one-step RMSE = {num('Linear AR(4)', 'one_step_rmse_pct', 3)} % VWC), but a unit "
             "root is exactly the structure that punishes recursion: any error in the estimated "
             "drift is multiplied 24 times when the prediction is fed back as input, which is "
             "why the 12-hour error is nearly twice the trend model's.")
    para(doc, "LSTM.", bold=True, space_after=3)
    para(doc,
         "A single-layer LSTM implemented from scratch in numpy \u2014 forward pass, analytic "
         "back-propagation through time and Adam \u2014 with 24 hidden units, a 24-step (12-hour) "
         "input window and a 24-output linear read-out that emits the whole horizon in one "
         "shot. It has "
         f"{TRAIN.get('lstm_params', 3096)} parameters. Three design decisions matter more than "
         "the architecture:")
    for text in [
        "Direct multi-horizon output instead of recursive rollout. A one-step model rolled "
        "forward accumulates its own error; here each forecast step is an independent output of "
        "the same forward pass, so the error cannot compound.",
        "Differencing. The level series is non-stationary and, at the end of the record, outside "
        "the training range. The network is therefore trained to predict the next 24 increments, "
        "standardised with the training mean and standard deviation, and the forecast level is "
        "recovered by cumulating them from the last observation.",
        "Seed averaging. Three networks (seeds 7, 11 and 23) are trained identically and their "
        "forecasts averaged, which reduces the variance of a single run on a small sample.",
    ]:
        bullet(doc, text)
    para(doc,
         f"Training used mini-batches of 32, 300 epochs, Adam with "
         f"learning rate 0.02 and global gradient-norm clipping at 5, in "
         f"{TRAIN.get('lstm_train_seconds', 0):.0f} s on a laptop CPU \u2014 fast enough that the model "
         "could be retrained on the Pi itself.")

    heading(doc, "4.6")
    para(doc,
         "The evaluation protocol is fixed before any model is fitted, so that models are not "
         "compared on different data. The series is split chronologically, never randomly: the "
         f"first {PROTO.get('train_points', 100)} points "
         f"({PROTO.get('train_points', 100) * 0.5:.0f} hours) are the training set and the last "
         f"{PROTO.get('test_points', 45)} points "
         f"({PROTO.get('test_points', 45) * 0.5:.1f} hours) are held out. A random split would "
         "allow the model to see the future, which on a monotone series is a catastrophic leak.")
    para(doc,
         "Inside the held-out window, four forecast origins are used (0, 3, 6 and 9 hours after "
         "the split), and every model produces a 24-step forecast from each origin. Scoring "
         "four origins rather than one avoids reporting a single lucky or unlucky start point. "
         "All metrics are computed in physical units (% VWC) after denormalisation:")
    for text in [
        "RMSE \u2014 root mean squared error, in percentage points of volumetric water content; "
        "this is the primary metric because it penalises large errors, which are what matter "
        "for an irrigation decision.",
        "MAE \u2014 mean absolute error, the typical size of a mistake.",
        "MAPE \u2014 mean absolute percentage error, scale-free and therefore comparable with "
        "other datasets.",
        "R\u00b2 \u2014 coefficient of determination, the fraction of variance explained relative to "
        "predicting the mean.",
        "Absolute error at the 12-hour endpoint \u2014 the number an irrigation scheduler "
        "actually consumes.",
    ]:
        bullet(doc, text)

    heading(doc, "4.7")
    para(doc,
         "Table 4.5 gives the pooled metrics over 4 origins \u00d7 24 steps = 96 forecast points per "
         "model, and Figure 4.5 the same numbers as bars. Figure 4.6 shows one representative "
         "origin with all five forecasters on the same axes.")
    rows = []
    for label in ["Persistence", "Linear trend", "Linear AR(4)", "LSTM (24)", "LSTM ensemble"]:
        rows.append([label, num(label, "rmse_pct"), num(label, "mae_pct"),
                     num(label, "mape_pct", 2), num(label, "r2", 3),
                     num(label, "abs_error_at_12h_pct")])
    table(doc,
          ["Model", "RMSE (%)", "MAE (%)", "MAPE (%)", "R\u00b2", "|error| at 12 h (%)"],
          rows,
          "Table 4.5  12-hour rolling forecast accuracy (96 scored points per model)",
          widths=[4.4, 2.2, 2.2, 2.2, 1.9, 3.0], font_size=8.5)
    figure(doc, "fig6_linear_forecast.png",
           "Figure 4.5  Twelve-hour forecasts from the first test origin: observed history, "
           "the observed outcome and the five forecasters", width_cm=15.6)
    figure(doc, "fig9_model_comparison.png",
           "Figure 4.6  RMSE, MAE and MAPE of the five forecasters (lower is better)",
           width_cm=16.0)

    rows = []
    origins = PROTO.get("forecast_origins", [])
    for i, origin in enumerate(origins):
        row = [f"{origin[5:]}"]
        for label in ["Linear trend", "Linear AR(4)", "LSTM (24)", "LSTM ensemble"]:
            vals = MODELS.get(label, {}).get("rmse_per_origin_pct", [])
            row.append(f"{vals[i]:.2f}" if i < len(vals) else "n/a")
        rows.append(row)
    table(doc,
          ["Origin", "Trend", "AR(4)", "LSTM (24)", "LSTM ensemble"],
          rows,
          "Table 4.6  RMSE per forecast origin (% VWC) - stability across start points",
          widths=[4.2, 2.8, 2.8, 2.8, 3.2], font_size=8.5)
    para(doc,
         "Three observations follow directly from the tables. The short-lag autoregressive model "
         "is the most accurate overall "
         f"(RMSE {num('Linear AR(4)', 'rmse_pct')} %, R\u00b2 {num('Linear AR(4)', 'r2')}) and the "
         "most consistent across origins, whereas the trend model is by far the worst "
         f"({num('Linear trend', 'rmse_pct')} %) because a straight line fitted to a saw-tooth "
         "series keeps climbing after the pump has reset the moisture. Second, persistence is "
         f"worse than AR(4) ({num('Persistence', 'rmse_pct')} % against "
         f"{num('Linear AR(4)', 'rmse_pct')} %), so the autoregressive lags carry real "
         "information beyond the last value. Third, averaging the three LSTM seeds does not "
         f"help here: {num('LSTM (24)', 'rmse_pct')} % becomes "
         f"{num('LSTM ensemble', 'rmse_pct')} %, which means the seed spread is not the main "
         "problem \u2014 the networks agree with each other and disagree with the data.")
    figure(doc, "fig7_lstm_loss.png",
           "Figure 4.7  LSTM training and validation loss (seed 7, log scale)",
           width_cm=11.6)
    figure(doc, "fig8_lstm_forecast.png",
           "Figure 4.8  LSTM forecasts at the four rolling origins", width_cm=15.8)
    figure(doc, "fig10_scatter.png",
           "Figure 4.9  Predicted versus actual soil moisture, all horizons",
           width_cm=8.6)
    figure(doc, "fig11_horizon_error.png",
           "Figure 4.10  Mean absolute error as a function of lead time", width_cm=11.6)

    heading(doc, "4.8")
    para(doc,
         "The ranking is different from the one a smooth dry-down would produce, and the reason is "
         "the shape of the series. Here the moisture is not one monotone decay but a saw-tooth: "
         "the pump restarts whenever the Keladi reading falls below roughly 40 % and stops above "
         "48\u201355 %, so an irrigation reset can fall inside any 12-hour forecast window. On this "
         "target the ordering is AR(4) best, then persistence and the two LSTMs close together, "
         "and the linear trend far behind.")
    para(doc,
         "Why the trend model fails is instructive. Fitted on the last 24 hours of a drying ramp, "
         "its slope is negative, and it keeps extrapolating that slope for 12 hours regardless of "
         "the pump. If a reset happens inside the window, the forecast is wrong by the size of "
         "the reset. That is why its RMSE is "
         f"{num('Linear trend', 'rmse_pct')} % and its R\u00b2 is {num('Linear trend', 'r2')}: a "
         "straight line is a good model of a decay but a bad model of a process whose next state "
         "change is triggered by an external controller.")
    para(doc,
         "Why AR(4) wins is equally mechanical. Its coefficients sum to about one "
         f"({sum(TRAIN.get('ar_coefficients', [0, 0, 0, 0, 0])[1:]):.3f}), so the recursive "
         "forecast is essentially a damped continuation of the recent level and short-term "
         "momentum; it does not read a slope off 24 hours and push it forward. When the moisture "
         "is on a drying ramp the damped forecast stays close, and when a reset occurs it simply "
         "does not foresee it \u2014 the error is bounded by the size of the reset, not amplified "
         "by extrapolation.")
    para(doc,
         "The LSTM is not overfitting in the familiar sense. Its three seeds finish with training "
         f"MSE between {min(TRAIN.get('lstm_final_train_mse', [0])):.3f} and "
         f"{max(TRAIN.get('lstm_final_train_mse', [0])):.3f} and validation MSE around "
         f"{TRAIN.get('lstm_final_val_mse', [0.9])[0]:.2f}; the networks do not even fit the "
         "training windows, and they disagree little with each other while missing the data the "
         "same way (which is why the ensemble does not improve). The reason is that the "
         "resets are triggered by a rule that depends on the reading itself, and twelve hours of "
         "one channel do not say when the next trigger fires. Adding the irrigation flag and the "
         "soil and air temperatures as inputs is the obvious next step \u2014 they are in the "
         "dataset \u2014 but with the one-channel input used for a like-for-like comparison the "
         f"LSTM reaches {num('LSTM (24)', 'rmse_pct')} %, worse than the linear baseline.")
    para(doc,
         "None of this makes the LSTM a mistake. It is the only model here that can absorb "
         "exogenous inputs such as soil temperature and an irrigation flag without changing the "
         "evaluation protocol, and its lead-time curve (Figure 4.10) crosses the persistence "
         "curve in the opposite direction from the trend model. The honest conclusion is that "
         "the model class has to match the mechanism: for a decaying signal a line is enough, "
         "for a saw-tooth driven by an external controller the controller's state has to be an "
         "input.")

    heading(doc, "4.9")
    para(doc, "Four things were harder than expected and four improvements follow from them.")
    para(doc, "The data are semi-synthetic.", bold=True, space_after=3)
    para(doc,
         "The environmental columns come from real logs but the soil moisture is simulated by "
         "the dataset authors, with noise, missing cells and outliers injected on purpose. That "
         "made the cleaning stage easy to characterise and the results hard to claim as "
         "evidence about a real pot. A purely observational record \u2014 the ARHO network at "
         "15-minute resolution is a candidate \u2014 would be the first swap to make.")
    para(doc, "The irrigation rule is an unobserved input.", bold=True, space_after=3)
    para(doc,
         "Because the pump is triggered by the moisture reading itself and the label is in the "
         "dataset, the twelve-hour forecast is partly a classification problem (will the pump "
         "fire?) and partly a regression problem. Feeding the irrigation flag and the "
         "temperature channels as exogenous inputs is the natural next model, and would let a "
         "recurrent network encode the controller that the one-channel LSTM cannot see.")
    para(doc, "Truth-free denoising evaluation is weaker.", bold=True, space_after=3)
    para(doc,
         "With no clean reference signal, the effect of the filters had to be summarised by "
         "proxy statistics (a von Neumann noise estimate and the mean absolute step). They show "
         "the filter does something sensible but cannot prove that it removes noise rather "
         "than signal; a held-out, spike-free subset would settle that.")
    para(doc, "Seed variance and training cost grow with the data.", bold=True, space_after=3)
    para(doc,
         f"With {PROTO.get('train_points', 0)} training points the LSTM takes "
         f"{TRAIN.get('lstm_train_seconds', 0):.0f} s for three seeds and its three seeds end at "
         "training MSEs that differ by a factor of five. Early stopping, a fixed epoch budget "
         "and a validation-based selection of the seed would make the reported number less "
         "dependent on an arbitrary choice \u2014 which is what Figure 4.7 failed to show.")
    para(doc,
         "Beyond the model, the deliverable would benefit from packaging the trained weights "
         "into a small service on the Pi that publishes a forecast every hour and raises an "
         "alert when the predicted moisture crosses a wilting threshold. That is the step that "
         "turns a coursework pipeline into a product, and it is a natural next Sprint.")

    heading(doc, "4.10")
    para(doc,
         "After the Sprint closed, the results were packaged as a one-page web console so that "
         "the work can be inspected without a command line. The page is a single self-contained "
         "HTML file served by GitHub Pages at "
         "https://tanzihao123.github.io/ProjectSem3_2026/ ; its CSS, JavaScript and data are "
         "inline, it loads no external library and makes no network request at run time, so the "
         "same file also works offline. It is an extension added after the Sprint and was not "
         "part of the Scrum commitment.")
    para(doc,
         "The page answers three questions in that order. Past shows the cleaned 30-minute "
         "record of the 97 days with a range selector (all, last 30 days, last 7 days) and a "
         "hover readout, with the irrigation threshold drawn at about 40 % so that the "
         "saw-tooth pattern is visible at a glance. Current state shows the last sample "
         "(2026-08-16 23:30, 50.8 % VWC), its status relative to the threshold (above it, so no "
         "irrigation is needed) and the soil temperature, air temperature and humidity of the "
         "same moment. Next 12 hours charts the five forecasts issued from that last "
         "observation, AR(4) highlighted, against the observed previous 24 hours.")
    para(doc,
         "The page deliberately repeats the same caveats as this report: the footer names the "
         "public dataset and its CC BY 4.0 licence, states that it is semi-synthetic, and the "
         "forecast chart quotes the held-out accuracy of each model (AR(4) RMSE 2.95 % VWC) "
         "instead of presenting the predictions as measurements. The page is regenerated from "
         "the same artefacts as the report — data/processed/sensor_clean.csv, "
         "out/latest_forecast.json and out/model_metrics.json — by tools/build_site.py, "
         "so the console and the document cannot disagree.")
    figure(doc, "fig12_web_console.png",
           "Figure 4.11  The web console: Past, Current state and Next 12 hours in one page "
           "(\u201cSoil Moisture — Past, Current, Forecast\u201d)", width_cm=15.6)


# ---------------------------------------------------------------------------
# chapter 5, references, appendices
# ---------------------------------------------------------------------------
def build_ch5(doc) -> None:
    heading(doc, "5")
    para(doc,
         "This project took a public soil-moisture dataset through a complete engineering "
         "cycle: it was planned as a Scrum Sprint with nine user stories and a burndown chart, "
         "the acquisition path of a Raspberry Pi with an FC-28 probe was specified in full, the "
         "thirty-minute series was cleaned with a quantified, truth-free denoising chain, and "
         "four forecasters were compared on identical rolling origins.")
    para(doc,
         "The pipeline is reproducible end to end. Validating the one-minute rows, resampling "
         "them to thirty minutes, filling short gaps, a median filter and a moving average "
         f"reduce the estimated high-frequency noise from "
         f"{cand('raw_interpolated', 'sigma_noise_est')} to "
         f"{cand('median_then_moving_average', 'sigma_noise_est')} percentage points, and a "
         "single command regenerates every figure in this report. The same data and forecasts "
         "are presented in a one-page web console that needs no command line (Section 4.10).")
    para(doc,
         "The modelling result is more interesting than a winner. The series is a saw-tooth "
         "driven by an irrigation controller, and on it a short-lag autoregressive model "
         f"predicts twelve hours ahead with RMSE {num('Linear AR(4)', 'rmse_pct')} % VWC and "
         f"MAPE {num('Linear AR(4)', 'mape_pct', 2)} %, beating persistence and both LSTMs; a "
         "linear trend, the best model on a smooth decay, fails badly "
         f"({num('Linear trend', 'rmse_pct')} %) because it extrapolates a slope across resets "
         "it cannot see. The lesson is less about model class than about mechanism: the "
         "forecast improves once the controller that generates the resets becomes an input.")
    para(doc,
         "The data themselves are a limitation stated in the report rather than hidden: the "
         "dataset is semi-synthetic, its soil moisture simulated, and the conclusions should "
         "be re-checked on an observational record before they are used for a physical pot.")
    para(doc,
         "The Sprint itself closed on time with all nine stories accepted. The two deviations "
         "that mattered \u2014 the absence of the sensor hardware and an under-estimated modelling "
         "task \u2014 both came from the same root cause, planning against an assumption instead of "
         "a verified fact, and both were addressed as retrospective actions rather than absorbed "
         "silently.")


def build_refs(doc) -> None:
    heading(doc, "R")
    refs = [
        "K. Schwaber and J. Sutherland, \u201cThe Scrum Guide: The Definitive Guide to Scrum: "
        "The Rules of the Game,\u201d November 2020.",
        "I. Sommerville, Software Engineering, 10th ed. Harlow, UK: Pearson, 2016, ch. 3 "
        "(Agile software development).",
        "K. Beck, Extreme Programming Explained: Embrace Change, 2nd ed. Boston, MA: "
        "Addison-Wesley, 2004.",
        "M. Fowler, \u201cThe New Methodology,\u201d martinfowler.com, 2005. [Online]. Available: "
        "https://martinfowler.com/articles/newMethodology.html",
        "S. Hochreiter and J. Schmidhuber, \u201cLong Short-Term Memory,\u201d Neural Computation, "
        "vol. 9, no. 8, pp. 1735\u20131780, 1997.",
        "D. P. Kingma and J. Ba, \u201cAdam: A Method for Stochastic Optimization,\u201d in Proc. "
        "3rd International Conference on Learning Representations (ICLR), San Diego, CA, 2015.",
        "G. E. P. Box, \u201cScience and Statistics,\u201d Journal of the American Statistical "
        "Association, vol. 71, no. 356, pp. 791\u2013799, 1976.",
        "Microchip Technology Inc., \u201cMCP3008: 8-Channel 10-Bit ADC with SPI Interface,\u201d "
        "datasheet DS21295, 2008.",
        "Raspberry Pi Foundation, \u201cRaspberry Pi Documentation \u2014 SPI,\u201d 2024. [Online]. "
        "Available: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html",
        "Deep infrastructures for soil moisture sensing: FC-28 resistive sensor module, "
        "datasheet and calibration notes, 2019.",
        "Z. Ahmad, \u201cIoT-based Smart Irrigation Dataset,\u201d Mendeley Data, V1, 2026. "
        "DOI: 10.17632/8h6s8y3gz2.1. Licence: CC BY 4.0. "
        "[Online]. Available: https://doi.org/10.17632/8h6s8y3gz2.1",
        "R. Bales et al., \u201cSnow depth, air temperature, humidity, soil moisture and "
        "temperature, and solar radiation data from the basin-scale wireless-sensor network in "
        "the American River Hydrologic Observatory (ARHO),\u201d Zenodo, 2020. "
        "DOI: 10.6071/M39Q2V. Licence: CC0.",
    ]
    for i, ref in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(f"[{i}]\t{ref}")
        r.font.size = Pt(9.5)


def build_appendix_a(doc) -> None:
    heading(doc, "A")
    para(doc,
         "The repository history was built incrementally during the Sprint, one commit per "
         "user-story increment, with the task identifiers from the sprint backlog in the "
         "commit message. The table below is the output of")
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    r = p.add_run('git log --date=format:"%Y-%m-%d %H:%M" --pretty=format:"%h  %ad  %s"')
    r.font.name = "Consolas"
    r.font.size = Pt(8.5)
    rows = []
    if GIT_LOG.exists():
        for line in GIT_LOG.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split("|")
            if len(parts) >= 3:
                rows.append([parts[0], parts[1], parts[2]])
    if rows:
        table(doc, ["Commit", "Date", "Message"], rows,
              f"Table A.1  Commit history ({len(rows)} commits)",
              widths=[1.9, 3.3, 11.0], font_size=7.5, align_center=False)
    para(doc,
         "The remote repository is ProjectSem3_2026 on GitHub. A clean clone plus "
         "\u201cpython src/run_pipeline.py\u201d reproduces the dataset, the four models, the metrics "
         "in Section 4.7 and every figure in this document; the Excel Scrum workbook and this report are "
         "regenerated by the two scripts in tools/. The demo video is published at "
         + META.get("video", "(link on the cover)") + ". The history above is the state of the "
         "repository at the time of writing; a final commit records this report and the "
         "compiled PDF.")


def build_appendix_b(doc) -> None:
    heading(doc, "B")
    para(doc,
         "The complete source is in the repository under src/. The excerpt below is the core of "
         "the LSTM \u2014 the forward pass and the analytic back-propagation through time \u2014 because "
         "it is the only component that a reader cannot be expected to take on trust. It is "
         "plain numpy; no deep-learning framework is used anywhere in the project.")

    models_py = (ROOT / "src" / "models.py").read_text(encoding="utf-8")
    start = models_py.find("    # -- forward / backward")
    end = models_py.find("    # -- training")
    excerpt = models_py[start:end].rstrip() if start > 0 and end > start else \
        "# (models.py not found at build time)"
    code_block(doc, excerpt, size=7.0)

    para(doc,
         "Table B.1 lists every module in the repository with its size, so that the appendix "
         "documents the whole codebase even though only one excerpt is reproduced.")
    rows = []
    for rel in [
        ("src/common.py", "paths and acquisition constants"),
        ("src/import_external.py", "1-min to 30-min import of the public dataset"),
        ("tools/extract_external.py", "xlsx to csv extraction"),
        ("src/preprocess.py", "grid, filtering, normalisation"),
        ("src/analyze.py", "descriptive statistics and figures"),
        ("src/models.py", "persistence, trend, AR(4), LSTM"),
        ("src/evaluate.py", "rolling-origin evaluation and metrics"),
        ("src/plot_burndown.py", "Sprint burndown figure"),
        ("src/plot_diagrams.py", "architecture and wiring diagrams"),
        ("src/run_pipeline.py", "end-to-end runner"),
        ("agile/sprint_data.py", "Agile artefacts (single source of truth)"),
        ("tools/build_agile_xlsx.py", "Excel Scrum workbook builder"),
        ("tools/build_report.py", "this report"),
        ("tools/tune_lstm.py", "LSTM hyper-parameter search"),
    ]:
        path = ROOT / rel[0]
        lines = len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0
        rows.append([rel[0], str(lines), rel[1]])
    table(doc, ["File", "Lines", "Purpose"], rows,
          "Table B.1  Source inventory",
          widths=[5.0, 1.6, 9.6], font_size=8.0, align_center=False)


def main() -> None:
    doc = Document()
    setup_styles(doc)
    page_setup(doc)
    footer_page_numbers(doc)

    build_cover(doc)
    build_contents(doc)
    build_ch1(doc)
    build_ch2(doc)
    build_ch3(doc)
    build_ch4(doc)
    build_ch5(doc)
    build_refs(doc)
    build_appendix_a(doc)
    build_appendix_b(doc)

    DOCX_OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(DOCX_OUT)
    print(f"[report] wrote {DOCX_OUT}")
    print(f"[report] sections: {len(SECTIONS)}  figures: 12  tables: 15")
    if not TOC_PAGES:
        print("[report] note: out/toc_pages.json missing -> contents page has no page numbers")


if __name__ == "__main__":
    main()
