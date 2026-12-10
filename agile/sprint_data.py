"""Single source of truth for the Agile artefacts of the project.

Everything that appears in the Excel Scrum workbook, in the burndown figure and
in Chapter 1 of the report is generated from these structures, so the documents
can never disagree with each other.

Sprint: one two-week Sprint (as required by the assignment), 2 - 16 December 2026.
"""

from __future__ import annotations

SPRINT = {
    "project": "Raspberry Pi Plant Moisture Sensor Prediction",
    "sprint_name": "Sprint 1 - end-to-end moisture forecasting",
    "start": "2026-12-02",
    "end": "2026-12-16",
    "working_days": 14,
    "team": "1 developer (also acting as Product Owner and Scrum Master)",
    "goal": (
        "Deliver a working end-to-end demonstrator: an acquisition path for a Raspberry Pi "
        "with an FC-28 soil-moisture sensor (no probe was available, so the measurements come "
        "from a public semi-synthetic IoT irrigation dataset), a cleaned and normalised "
        "dataset, a linear-regression and an LSTM 12-hour forecaster, and a report comparing "
        "their accuracy."
    ),
    "definition_of_done": (
        "Code merged to main with a meaningful commit message; script runs "
        "end-to-end from a clean checkout; figures and metrics regenerated; "
        "results described in the report; demo video recorded."
    ),
    "total_hours": 0,      # filled in below
    "total_points": 0,     # filled in below
}

# ---------------------------------------------------------------------------
# Product backlog
# ---------------------------------------------------------------------------
PRODUCT_BACKLOG = [
    {
        "id": "US-01",
        "epic": "EP-1 Project management",
        "story": "As a project manager, I want a Scrum plan with a burndown chart so that progress and remaining effort are visible every day.",
        "priority": "High",
        "points": 8,
        "hours": 12,
        "owner": "Developer (PO role)",
        "acceptance": "Product backlog, sprint backlog and a burndown table (estimated vs actual, in hours) exist and are updated daily.",
    },
    {
        "id": "US-02",
        "epic": "EP-2 Data acquisition",
        "story": "As a developer, I want the Raspberry Pi and FC-28 sensor to log soil moisture every 30 minutes so that I have real measurements to model.",
        "priority": "High",
        "points": 3,
        "hours": 4,
        "owner": "Developer",
        "acceptance": "A CSV with >= 2 days of readings at 30-minute intervals is produced without manual intervention.",
    },
    {
        "id": "US-03",
        "epic": "EP-2 Data acquisition",
        "story": "As a developer, I want the readings denoised and normalised so that sensor noise and scale differences do not distort the models.",
        "priority": "High",
        "points": 5,
        "hours": 8,
        "owner": "Developer",
        "acceptance": "Median + moving-average filter applied, gaps interpolated, all channels scaled to [0, 1] with training-only statistics.",
    },
    {
        "id": "US-04",
        "epic": "EP-3 Analysis",
        "story": "As an analyst, I want descriptive statistics and time-series plots so that I can understand the drying behaviour of the soil.",
        "priority": "Medium",
        "points": 3,
        "hours": 5,
        "owner": "Developer",
        "acceptance": "Mean, standard deviation, min, max and CV reported per channel; three figures produced.",
    },
    {
        "id": "US-05",
        "epic": "EP-4 Modelling",
        "story": "As a developer, I want a linear regression baseline so that I can forecast soil moisture 12 hours ahead with a simple, explainable model.",
        "priority": "High",
        "points": 5,
        "hours": 8,
        "owner": "Developer",
        "acceptance": "Trend and AR(4) models implemented, 12-hour forecasts generated from four rolling origins.",
    },
    {
        "id": "US-06",
        "epic": "EP-4 Modelling",
        "story": "As a developer, I want a lightweight LSTM so that non-linear, temperature-modulated drying dynamics are captured.",
        "priority": "High",
        "points": 8,
        "hours": 10,
        "owner": "Developer",
        "acceptance": "LSTM implemented from scratch, trained on differenced data, 12-hour forecasts produced and training curve plotted.",
    },
    {
        "id": "US-07",
        "epic": "EP-4 Modelling",
        "story": "As an analyst, I want an evaluation harness so that all models are compared on exactly the same forecast origins and metrics.",
        "priority": "Medium",
        "points": 3,
        "hours": 5,
        "owner": "Developer",
        "acceptance": "RMSE, MAE, MAPE, R2 and 12-hour endpoint error reported per model; comparison figures generated.",
    },
    {
        "id": "US-08",
        "epic": "EP-5 Delivery",
        "story": "As a student, I want a technical report and a demo video so that the work can be assessed and reproduced.",
        "priority": "High",
        "points": 3,
        "hours": 4,
        "owner": "Developer",
        "acceptance": "Report in PDF with cover page, table of contents and video URL; demo shorter than 10 minutes.",
    },
    {
        "id": "US-09",
        "epic": "EP-5 Delivery",
        "story": "As a developer, I want the code under version control on GitHub with meaningful commits so that the work is reproducible and traceable.",
        "priority": "Medium",
        "points": 2,
        "hours": 4,
        "owner": "Developer",
        "acceptance": "Repository ProjectSem3_2025 public, >= 8 commits, commit history exported into the report appendix.",
    },
]

# ---------------------------------------------------------------------------
# Sprint backlog (task level, one day or less per task)
# ---------------------------------------------------------------------------
SPRINT_BACKLOG = [
    ("T-01", "US-01", "Write the product backlog and estimate story points", 4, 1),
    ("T-02", "US-01", "Build the Excel burndown workbook (table + chart)", 6, 1),
    ("T-03", "US-01", "Define Definition of Done and sprint goal", 2, 1),
    ("T-04", "US-09", "Create GitHub repository and project skeleton", 2, 2),
    ("T-05", "US-02", "Specify Pi + FC-28 wiring and calibration (design; no probe available)", 2, 2),
    ("T-06", "US-02", "Write the 30-min importer from the 1-min public dataset", 1, 3),
    ("T-07", "US-02", "Validate coverage: 97 days at 30-min resolution", 1, 3),
    ("T-08", "US-03", "Re-index on the 30-min grid, interpolate dropouts", 2, 4),
    ("T-09", "US-03", "Median filter (k=5) for spike removal", 2, 4),
    ("T-10", "US-03", "Moving average (k=5) and quantify denoising gain", 2, 5),
    ("T-11", "US-03", "Min-max normalisation with training-only statistics", 2, 5),
    ("T-12", "US-04", "Descriptive statistics per channel", 2, 6),
    ("T-13", "US-04", "Time-series, denoising and distribution figures", 3, 6),
    ("T-14", "US-05", "Persistence baseline and linear trend model", 3, 7),
    ("T-15", "US-05", "Autoregressive linear model AR(4)", 3, 8),
    ("T-16", "US-05", "12-hour recursive forecast driver", 2, 8),
    ("T-17", "US-06", "Implement LSTM cell, BPTT and Adam from scratch", 4, 9),
    ("T-18", "US-06", "Direct multi-horizon read-out and training loop", 3, 10),
    ("T-19", "US-06", "Differencing for stationarity, retrain and tune", 3, 10),
    ("T-20", "US-07", "Rolling-origin evaluation harness and metrics", 3, 11),
    ("T-21", "US-07", "Model comparison and error-vs-lead-time figures", 2, 11),
    ("T-22", "US-08", "Write Chapters 1-4 of the technical report", 3, 12),
    ("T-23", "US-08", "Record and upload the demo video", 1, 13),
    ("T-24", "US-09", "Final commits, README and appendix export", 2, 14),
]

# ---------------------------------------------------------------------------
# Burndown: remaining effort at the END of each sprint day (hours)
# ---------------------------------------------------------------------------
BURNDOWN = [
    # day, date, actual remaining hours, note
    (0, "2026-12-02", 60.0, "Sprint planning, backlog written"),
    (1, "2026-12-03", 55.0, "Excel burndown workbook ready (T-01..T-03)"),
    (2, "2026-12-04", 51.0, "GitHub repo + wiring and calibration spec (T-04, T-05)"),
    (3, "2026-12-05", 46.0, "Dataset search and licence check, first import (T-06, T-07)"),
    (4, "2026-12-06", 44.0, "No probe available: adopted the public dataset and wrote the 30-min importer (T-08)"),
    (5, "2026-12-07", 39.0, "Median and moving-average filters (T-09, T-10)"),
    (6, "2026-12-08", 36.0, "Normalisation and descriptive statistics (T-11, T-12)"),
    (7, "2026-12-09", 30.0, "Analysis figures on the resampled series (T-13)"),
    (8, "2026-12-10", 26.0, "Persistence and linear trend models (T-14)"),
    (9, "2026-12-11", 19.0, "AR(4) and recursive forecast driver (T-15, T-16)"),
    (10, "2026-12-12", 15.0, "LSTM cell + BPTT working, slow convergence (T-17)"),
    (11, "2026-12-13", 12.0, "Multi-horizon read-out; still unstable (T-18)"),
    (12, "2026-12-14", 6.0, "Differencing fixed instability; evaluation done (T-19, T-20)"),
    (13, "2026-12-15", 3.0, "Report drafted, video recorded (T-21..T-23)"),
    (14, "2026-12-16", 0.0, "Final commits, appendix, submission (T-24)"),
]

SPRINT["total_points"] = sum(us["points"] for us in PRODUCT_BACKLOG)
SPRINT["total_hours"] = float(sum(us["hours"] for us in PRODUCT_BACKLOG))
SPRINT["task_hours"] = float(sum(t[3] for t in SPRINT_BACKLOG))
SPRINT["tasks"] = len(SPRINT_BACKLOG)

if __name__ == "__main__":
    print("points:", SPRINT["total_points"])
    print("hours (stories):", SPRINT["total_hours"])
    print("hours (tasks):", SPRINT["task_hours"], "in", SPRINT["tasks"], "tasks")
    assert abs(SPRINT["total_hours"] - SPRINT["task_hours"]) < 1e-9, "hour mismatch"
    for us in PRODUCT_BACKLOG:
        got = sum(t[3] for t in SPRINT_BACKLOG if t[1] == us["id"])
        assert abs(got - us["hours"]) < 1e-9, f"{us['id']}: {got} h vs {us['hours']} h"
    booked = sum(t[3] for t in SPRINT_BACKLOG)
    assert abs(BURNDOWN[0][2] - booked) < 1e-9, "burndown start must equal backlog"
    assert BURNDOWN[-1][2] == 0.0, "burndown must end at zero"
    prev = booked
    for d, date, rem, note in BURNDOWN[1:]:
        assert rem <= prev, f"remaining effort increased on day {d}"
        prev = rem
    print("consistency checks passed")
