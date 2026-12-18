# Speech for the 13-slide presentation (about 5.5 minutes, simple English)

Read at a calm pace (about 130–140 words per minute). Each block matches one slide of
`docs/ProjectSemester3_Presentation.pptx`. Aim to finish around 5:30.

---

**Slide 1 · Cover (0:00 – 0:18)**

Good morning everyone. My name is Zihao Tan. My project is about predicting soil
moisture with a Raspberry Pi. Today I will show you the plan, the hardware design, the
data, the models and a small web page demo.

**Slide 2 · Contents (0:18 – 0:27)**

The talk has five parts: the project, the process, the hardware, the data and software,
and the demo.

**Slide 3 · The project (0:27 – 0:56)**

First, why this project. Many people water plants by the calendar. But soil moisture is
invisible until the leaves respond. If we can measure moisture and forecast it twelve
hours ahead, the owner can act before the soil gets too dry. We also compare a simple
linear model with a small LSTM, so we do not just assume that neural networks are better.

**Slide 4 · The process (0:56 – 1:20)**

For the process, I used one Scrum Sprint of two weeks, from 2 to 16 December. The
backlog has nine user stories, forty story points and sixty hours, broken into twenty-four
tasks. Each task is one day or less. I used Excel for the backlog and burndown, and Git
for version control.

**Slide 5 · Burndown (1:20 – 1:45)**

This is the burndown chart. The dashed line is the ideal plan, the red line is the real
work. The only big deviation was day four. No probe was available, so I spent about two
hours finding a public dataset. After that the plan was recovered, and we finished on
day fourteen.

**Slide 6 · Hardware (1:45 – 2:15)**

The third part is the hardware. I had a Raspberry Pi 5, but no soil moisture probe and
no ADC. So the circuit is designed and coded, but not assembled. The FC-28 probe gives
an analog voltage. The MCP3008 converts it, and the Pi reads it over SPI. The calibration
uses 620 and 310 for dry and wet; these are just parameters and must be re-measured on
a real pot.

**Slide 7 · The data (2:15 – 2:51)**

Because there was no probe, the data comes from a public dataset: the IoT-based Smart
Irrigation Dataset from Mendeley, CC BY 4.0. The authors say it is semi-synthetic. The
environmental columns are based on real logs, but soil moisture is simulated. It has 97
days of one-minute rows. I validate each minute and average it to 30 minutes. That gives
4,656 rows. You can see a saw-tooth pattern: the pump waters when moisture falls below
about forty percent.

**Slide 8 · Cleaning (2:51 – 3:13)**

Next is cleaning. I used a median filter and a moving average. There is no clean
reference, so I use a noise estimate from the second differences. It falls from 0.436 to
0.088. The median filter also fixes 119 spikes. The scaling uses only the training part.

**Slide 9 · Models (3:13 – 3:41)**

For modelling I compared five forecasters: persistence, linear trend, AR(4), LSTM, and
an LSTM ensemble. The data is split by time: seventy percent for training, thirty percent
for testing. Each model forecasts 24 steps, which is twelve hours, from four origins in
the test part. All models see the same history and are scored in the same way.

**Slide 10 · Results (3:41 – 4:04)**

These are the results. AR(4) is the best. Its RMSE is 2.95, and R-squared is 0.37.
Persistence is 4.19. The LSTM is 4.24. The linear trend is the worst at 10.9. This is
surprising: on this data, a simple model beats a neural network.

**Slide 11 · Why (4:04 – 4:41)**

Why? The data is a saw-tooth. The pump resets the moisture. The trend model fits a
straight line on the drying part, and keeps going down after the reset, so it is very
wrong. AR(4) just continues the recent level and momentum, so its error is smaller. The
LSTM only sees one channel for twelve hours. It cannot see the pump rule. A good next
step is to add the irrigation flag and the temperature as inputs.

**Slide 12 · Demo (4:41 – 5:08)**

This is the demo. I built a one-page website with three parts: Past, Current state, and
Next 12 hours. Past shows the 97 days with a threshold line. Current shows the last
reading, 50.8 percent, which is above the threshold. Next 12 hours shows the five
forecasts. You can open it at the link on the page. It needs no command line.

**Slide 13 · Wrap-up (5:08 – 5:33)**

Finally, everything can be reproduced with one command. The code, report and website
are on GitHub. The limit is that the data is semi-synthetic, so the results should be
checked on real measurements. My main lesson is: the model must match the mechanism.
Thank you. Any questions?
