# Data provenance — the measurements used in this report

| Field | Value |
|---|---|
| Dataset | IoT-based Smart Irrigation Dataset |
| Author | Zameer Ahmad (Universiti Sains Malaysia) |
| Publisher | Mendeley Data, V1 |
| DOI | 10.17632/8h6s8y3gz2.1 |
| Licence | **CC BY 4.0** — https://creativecommons.org/licenses/by/4.0/ |
| File used | `irrigation_continuous_corrected_v6.xlsx` (5 683 816 bytes) |
| SHA-256 | `72caa811a7ce365e8b2a9de255cb626e40ce8e662b290fd92f427315569178e1` |
| Downloaded | 2026-12-16 (by the student) |
| Coverage | 2026-05-12 00:00 → 2026-08-16 23:59, one row per minute, 139 680 rows |
| Period used | the whole record, resampled to 30 minutes → 4 656 rows |

## What the dataset is

Its own "Notes" sheet states that the dataset is **semi-synthetic**: the environmental
columns (air temperature, humidity, light, soil temperature) are based on the authors' real
logs, while **soil moisture and the irrigation targets are simulated**, and realistic
sensor noise, missing cells, outliers and label errors were injected on purpose.
The report therefore describes it as a public semi-synthetic dataset and never as
measurements taken for this project.

## Transformations performed here (CC BY "indicate if changes were made")

1. Column subset: `Soil Moisture 1` (Keladi pot), `Soil Temp1`, `Env Temp`, `Humidity`,
   `Keladi` (pump state) are used; the remaining columns (Soil Moisture 2, Soil Temp2,
   LDR, Jasmine, Best Time) are not used.
2. Row validation per minute: moisture within 10–90 %, soil temperature within
   −10–60 °C, air temperature within 1–50 °C, humidity within 5–100 %; otherwise the
   minute is dropped. 129 702 of 139 680 minutes survive.
3. Resampling to the nominal 30-minute grid (assignment's sampling interval): the value
   of each bin is the mean of the valid minutes in it; a bin is kept only if at least 8 of
   the 30 minutes are valid.
4. Column renaming to the project schema: `soil_moisture_pct`, `soil_temp_c`,
   `air_temp_c`, `air_humidity_pct`, and `irrigation_fraction` (share of minutes with the
   pump on, from `Keladi`).
5. No interpolation, no rescaling, no rescaling at this stage; cleaning happens in
   `src/preprocess.py`.

## Files produced

| File | Content |
|---|---|
| `data/external/irrigation_continuous_corrected_v6.xlsx` | original download, unmodified |
| `data/external/irrigation_continuous_v6.csv` | full 139 680-row sheet as CSV (`tools/extract_external.py`) |
| `data/raw/sensor_raw.csv` | 4 656 rows, project schema (`src/import_external.py`) |

## Citation

Ahmad, Z. (2026). *IoT-based Smart Irrigation Dataset* (Version 1) [Data set]. Mendeley Data.
https://doi.org/10.17632/8h6s8y3gz2.1
