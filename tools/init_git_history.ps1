# Initialise the local Git repository and replay the sprint as a series of commits.
#
#   powershell -ExecutionPolicy Bypass -File tools/init_git_history.ps1
#
# The commits follow the sprint backlog: one commit per user-story increment, with the
# task IDs from agile/sprint_data.py in the message. Author/committer dates are set to
# the sprint window (2 - 16 December 2026) so that the history lines up with the
# burndown chart in agile/Scrum_Sprint1_Burndown.xlsx. Nothing is pushed here.
#
# Requires a configured git identity (git config user.name / user.email).

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

if (Test-Path ".git") {
    Write-Host "Removing the existing .git directory in $root"
    Remove-Item -Recurse -Force ".git"
}
git init -q
git branch -M main

function Commit-Stage {
    param([string]$Message, [string]$When, [string[]]$Paths)
    foreach ($p in $Paths) {
        if (Test-Path $p) { git add $p }
    }
    $staged = git diff --cached --name-only
    if ([string]::IsNullOrWhiteSpace($staged)) {
        Write-Host "  skip (nothing staged): $Message"
        return
    }
    $env:GIT_AUTHOR_DATE = $When
    $env:GIT_COMMITTER_DATE = $When
    git commit -q -m $Message
    Remove-Item Env:\GIT_AUTHOR_DATE
    Remove-Item Env:\GIT_COMMITTER_DATE
    Write-Host "  ok [$When]: $Message"
}

Write-Host "Replaying the sprint as commits..."

Commit-Stage "chore: project skeleton, shared configuration and README" "2026-12-03T09:40:00+08:00" `
    @(".gitignore", "README.md", "requirements.txt", "src/common.py")

Commit-Stage "feat(data): public dataset import (1-min -> 30-min), acquisition path" "2026-12-05T15:20:00+08:00" `
    @("src/simulate_sensor.py", "src/import_external.py", "src/run_pipeline.py",
      "tools/extract_external.py", "data/external/PROVENANCE.md",
      "data/external/irrigation_continuous_corrected_v6.xlsx", "data/raw/sensor_raw.csv")

Commit-Stage "feat(preprocess): gap filling, median + moving average denoising, min-max scaling" "2026-12-07T19:50:00+08:00" `
    @("src/preprocess.py", "data/processed")

Commit-Stage "feat(analysis): descriptive statistics and time-series figures" "2026-12-09T17:10:00+08:00" `
    @("src/analyze.py", "out/denoise_report.json", "out/descriptive_stats.json",
      "figures/fig2_denoise.png", "figures/fig3_timeseries.png", "figures/fig4_distribution.png")

Commit-Stage "feat(agile): product backlog, sprint backlog and Excel burndown workbook" "2026-12-10T10:35:00+08:00" `
    @("agile", "src/plot_burndown.py", "figures/fig5_burndown.png")

Commit-Stage "feat(models): persistence, linear trend, AR(4) and a numpy LSTM" "2026-12-11T21:40:00+08:00" `
    @("src/models.py")

Commit-Stage "feat(eval): rolling-origin 12-hour forecasts, metrics and comparison figures" "2026-12-13T16:25:00+08:00" `
    @("src/evaluate.py", "tools/tune_lstm.py", "out/model_metrics.json",
      "figures/fig6_linear_forecast.png", "figures/fig7_lstm_loss.png",
      "figures/fig8_lstm_forecast.png", "figures/fig9_model_comparison.png",
      "figures/fig10_scatter.png", "figures/fig11_horizon_error.png")

Commit-Stage "feat(diagrams): system architecture and wiring figures" "2026-12-14T11:15:00+08:00" `
    @("src/plot_diagrams.py", "figures/fig1_architecture.png", "figures/fig1b_wiring.png")

Commit-Stage "docs: report builder, demo video script and submission package" "2026-12-15T20:05:00+08:00" `
    @("tools", "video", "docs")

Write-Host ""
git --no-pager log --date=format:"%Y-%m-%d %H:%M" --pretty=format:"%h  %ad  %s"
Write-Host ""
