# Demo video — script and storyboard (< 10 minutes)

`video/demo_script.md` is the **speaking script + screen cues** for the "less than 10 minute
video demo" required by the assignment. It is not code. Read the quoted lines while
recording your screen; the "Show:" lines tell you what to display at that moment.
Target length 8:30. Upload to Bilibili, then paste the URL into the cover page of the report.

Recording tips: 1920x1080, screen recording with a microphone, terminal font at least
16 pt, browser zoomed to 125 % so figures stay readable.

---

## 0:00 – 0:35 | Opening

Show: the cover page of the report.

> "Good morning. My name is Zihao Tan, and this is my Project Semester 3 submission:
> *Using Agile with Raspberry Pi and Sensors for Humidity Trend Modelling and Prediction*.
> The project has three parts: an Agile process, a Raspberry Pi sensing path, and a
> machine-learning pipeline that forecasts soil moisture twelve hours ahead.
> In the next eight minutes I will walk through the plan, the sensing design, the data and
> the results."

## 0:35 – 2:00 | Part 1 — the Agile process

Show: `agile/Scrum_Sprint1_Burndown.xlsx`, sheets *Sprint Overview*, *Product Backlog*,
*Sprint Backlog*, *Burndown* (scroll so the chart is visible).

> "The project ran as a single two-week Sprint, from the 2nd to the 16th of December.
> Nine user stories, forty story points, sixty hours of estimated work, decomposed into
> twenty-four tasks of one day or less. The Sprint Goal was an end-to-end demonstrator.
> Here is the burndown: the dashed line is the ideal, the solid line is what actually
> happened. Day four is the only serious deviation. No soil-moisture probe was available,
> so I spent about two hours locating a public dataset, checking its licence and resampling
> it to thirty minutes; the work was recovered by pulling the analysis forward. Velocity
> averaged four hours a day and everything was finished on day fourteen."

## 2:00 – 3:00 | Part 2 — the sensing path (specified, not assembled)

Show: `figures/fig1b_wiring.png`, then the four `spidev` lines in the README.

> "I have to be straight about the hardware: no soil-moisture probe was available, so the
> rig was specified and coded but not assembled. The design is a Raspberry Pi 5 with an
> FC-28 probe. The FC-28 gives an analogue voltage, the Pi has no ADC, so an MCP3008
> converts it over SPI. The probe is mapped from two reference points, 620 counts in
> air-dry soil and 310 in saturated soil, to a percentage by volume; those two constants
> are parameters in the code and would be re-measured on a real pot. Reading channel 0 is
> four lines of spidev, and a scheduler calls it every thirty minutes and appends one line
> to a CSV."

## 3:00 – 3:45 | Where the data come from

Show: `data/external/PROVENANCE.md`, then `figures/fig3_timeseries.png`.

> "Because there was no probe, the measurements come from a public dataset: the IoT-based
> Smart Irrigation Dataset on Mendeley Data, DOI 10.17632/8h6s8y3gz2.1, CC BY 4.0. I have
> to be precise about what it is: its own notes sheet calls it semi-synthetic. Air
> temperature, humidity, light and soil temperature are based on the authors' logs, but
> soil moisture and the irrigation targets are simulated, with noise, missing cells and
> outliers injected on purpose. It has 1-minute rows for 97 days; I validate each minute,
> average it onto the 30-minute grid and keep 4,656 rows. The moisture stays between 39
> and 67 percent and it is a saw-tooth: the pump fires when the reading drops below about
> 40 percent. That pattern is what makes forecasting hard."

## 3:45 – 5:00 | Pre-processing and analysis

Show: `figures/fig2_denoise.png`, `figures/fig4_distribution.png`, then the terminal
running `python src/preprocess.py`.

> "The pipeline validates every one-minute reading, averages the valid minutes into
> thirty-minute bins, then fills short gaps and applies a median filter of width five to
> kill spikes, followed by a centred moving average of width five. There is no noise-free
> reference, so the effect is measured with a von Neumann noise estimate from the second
> differences: it falls from 0.44 to 0.09 percentage points, and the median stage moves
> 119 samples by more than one point. Finally every channel is min-max scaled to zero-one,
> with the min and max taken from the training split only, so the test window is never
> contaminated."

## 5:00 – 6:30 | Models and results

Show: `figures/fig6_linear_forecast.png`, `figures/fig7_lstm_loss.png`,
`figures/fig9_model_comparison.png`, `figures/fig11_horizon_error.png`.

> "Five forecasters. Persistence as a floor. A linear regression of moisture on time,
> refitted on the last twenty-four hours. An autoregressive linear model with four lags,
> rolled forward recursively. And an LSTM with twenty-four hidden units, written from
> scratch in numpy with analytic back-propagation through time, reading twelve hours of
> history and emitting the next twelve hours directly; three seeds are averaged.
> The series is split 70 / 30 in time; four forecast origins are chosen inside the
> held-out 30 percent, twenty-four steps each. Here the short-lag AR(4) wins: RMSE 2.95
> percentage points, MAPE 4.6 percent, R-squared 0.37. Persistence is 4.19, the LSTM 4.24,
> the ensemble 4.61, and the trend model is worst at 10.9: a straight line fitted to a
> saw-tooth keeps climbing after the pump has reset the moisture."

## 6:30 – 7:30 | Discussion

Show: `figures/fig8_lstm_forecast.png`, `figures/fig10_scatter.png`.

> "The ranking has a mechanical explanation. AR(4)'s coefficients sum to about one, so
> its forecast is a damped continuation of the recent level and momentum: when the pump
> resets the moisture, it does not foresee it, but it also does not amplify the error.
> The trend model extrapolates a slope across the reset and fails. The LSTM does not even
> fit the training windows well, and its three seeds agree with each other more than with
> the data, because the resets follow a rule the network cannot see from twelve hours of
> one channel. The obvious next step is to feed the irrigation flag and the temperature
> channels as inputs; they are in the dataset."

## 7:30 – 8:10 | Reproducibility

Show: the GitHub repository (https://github.com/tanzihao123/ProjectSem3_2026),
`git log --oneline`, then `python src/run_pipeline.py` finishing.

> "Everything is reproducible from a clean checkout: one command re-runs the import,
> cleaning, analysis, training, evaluation and every figure in the report, in about five
> minutes. The repository history follows the sprint tasks."

## 8:10 – 8:30 | Close

> "To summarise: a complete and coded sensing path, a clean and reproducible pipeline,
> an honest comparison of five forecasters, and a documented Scrum sprint. Thank you for
> watching."

Show: report cover page with GitHub and video URL.
