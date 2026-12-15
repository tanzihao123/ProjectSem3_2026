# Demo video — script and storyboard (< 10 minutes)

**Target length 8:30.** Upload to Bilibili, then paste the URL into the cover page and
Appendix A of the report.

Recording tips: 1920x1080, screen recording plus the wiring figure and a terminal,
terminal font at least 16 pt, browser zoomed to 125 % so figures stay readable.

---

## 0:00 – 0:35 | Opening (talking head + title slide)

> "Good morning. My name is **[NAME]**, and this is my Project Semester 3 submission:
> *Using Agile with Raspberry Pi and Sensors for Humidity Trend Modelling and Prediction*.
> The project has three parts: an Agile process, a Raspberry Pi sensing path, and a
> machine-learning pipeline that forecasts soil moisture twelve hours ahead.
> In the next eight minutes I will walk through the plan, the sensing design, the data and
> the results."

Show: title slide (cover page of the report).

## 0:35 – 2:00 | Part 1 — the Agile process

Show: `agile/Scrum_Sprint1_Burndown.xlsx`, sheets *Sprint Overview*, *Product Backlog*,
*Sprint Backlog*, *Burndown* (scroll so the chart is visible).

> "The project ran as a single two-week Sprint, from the 2nd to the 16th of March.
> Nine user stories, forty story points, sixty hours of estimated work, decomposed into
> twenty-four tasks of one day or less. The sprint goal was an end-to-end demonstrator.
> Here is the burndown: the dashed line is the ideal, the solid line is what actually
> happened. Day four is the only serious deviation. I could not get a soil-moisture sensor,
> so I spent about two hours writing the simulator that stands in for one, and the work was
> recovered by pulling the analysis forward. Velocity averaged four hours a day and
> everything was finished on day fourteen."

## 2:00 - 3:00 | Part 2 - the sensing path (specified, not assembled)

Show: igures/fig1b_wiring.png, then the four spidev lines in the README.

> "I have to be straight about the hardware: no soil-moisture probe was available, so the
> rig was specified and coded but not assembled. The design is a Raspberry Pi 4 with an
> FC-28 probe. The FC-28 gives an analogue voltage, the Pi has no ADC, so an MCP3008
> converts it over SPI. The probe is mapped from two reference points, 620 counts in
> air-dry soil and 310 in saturated soil, to a percentage by volume; those two constants
> are parameters in the code and would be re-measured on a real pot. Reading channel 0 is
> four lines of spidev, and a scheduler calls it every thirty minutes and appends one line
> to a CSV."

## 3:00 - 3:45 | Where the data come from

Show: data/external/PROVENANCE.md, then igures/fig3_timeseries.png.

> "Because there was no probe, the measurements come from a public dataset: the IoT-based
> Smart Irrigation Dataset on Mendeley Data, DOI 10.17632/8h6s8y3gz2.1, CC BY 4.0. I have
> to be precise about what it is: its own notes sheet calls it semi-synthetic. Air
> temperature, humidity, light and soil temperature are based on the authors' logs, but
> soil moisture and the irrigation targets are simulated, with noise, missing cells and
> outliers injected on purpose. It has 1-minute rows for 97 days; I validate each minute,
> average it onto the 30-minute grid and keep 4,656 rows. The moisture is 40 to 65
> percent and it is a saw-tooth: the pump fires when the reading drops below about 40
> percent. That pattern is what makes forecasting hard."

## 3:45 – 5:00 | Pre-processing and analysis

Show: `figures/fig2_denoise.png`, `figures/fig4_distribution.png`, then the terminal
running `python src/preprocess.py`.

> "The pipeline re-indexes on the nominal thirty-minute grid and interpolates the gaps,
> then applies a median filter of width five to kill spikes, one of them a six-point jump
> injected to emulate a nudged probe, followed by a centred moving average of width five.
> Against the noise-free signal, RMSE drops from 1.41 to 0.36 percentage points and the
> signal-to-noise ratio improves from 30 to 42 decibels. Finally every channel is min-max
> scaled to zero-one, with the min and max taken from the training split only, so the test
> window is never contaminated."

## 5:00 – 6:30 | Models and results

Show: `figures/fig6_linear_forecast.png`, `figures/fig7_lstm_loss.png`,
`figures/fig9_model_comparison.png`, `figures/fig11_horizon_error.png`.

> "Five forecasters. Persistence as a floor. A linear regression of moisture on time,
> refitted on the last twenty-four hours. An autoregressive linear model with four lags,
> rolled forward recursively. And an LSTM with twenty-four hidden units, written from
> scratch in numpy with analytic back-propagation through time, reading twelve hours of
> history and emitting the next twelve hours directly; three seeds are averaged.
> Forecasts are evaluated on four rolling origins inside the held-out last twenty-two
> hours, twenty-four steps each. The simple trend model wins: RMSE 0.46 percentage points,
> MAPE 1.2 percent. The LSTM ensemble reaches 0.81. The training curve explains why: the
> training loss collapses while the validation loss stays flat at around one, so three
> thousand parameters against forty-two training sequences is a textbook overfit.
> Persistence, for reference, is off by 2.8 points."

## 6:30 – 7:30 | Discussion

Show: `figures/fig8_lstm_forecast.png`.

> "The LSTM's errors are not random: it systematically over-predicts the drying rate. It
> learned the kinetics of the first two days, when the soil was wet and lost about 0.45
> points per hour, and it applies that rate to a drier pot where the true loss is closer to
> 0.25. Differencing the series before training removed the level non-stationarity and
> averaging three seeds removed part of the variance, but neither fixes the underlying
> problem, which is data volume. Two to four weeks of readings, and soil temperature as an
> exogenous input, is the principled next step. And of course the whole pipeline now needs
> to be re-run on real measurements before any of these numbers is trusted."

## 7:30 – 8:10 | Reproducibility

Show: the GitHub repository, `git log --oneline`, then `python src/run_pipeline.py`
finishing.

> "Everything is reproducible from a clean checkout: one command re-runs acquisition,
> cleaning, analysis, training, evaluation and every figure in the report, in about forty
> seconds. The repository history follows the sprint tasks, one commit per user-story
> increment."

## 8:10 – 8:30 | Close

> "To summarise: a complete and coded sensing path, a clean and reproducible pipeline, an
> honest comparison of five forecasters, and a documented Scrum sprint. Thank you for
> watching."

Show: report cover page with GitHub and video URL.
