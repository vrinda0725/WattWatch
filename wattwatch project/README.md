# WattWatch — Anomalous Energy Usage Detection for Fault and Waste
LPU CSE276 CA-1 · Section K3P25OR · G20
Vrinda (12518126, RK3P25ORB38).

**Prototype status:** This is a reproducible educational benchmark on generated readings, not actual DrivenData or facility data. Injected event labels are used only for scoring; the detector is unsupervised. Human verification has NOT been completed. The report is an AI-assisted draft for the members to run, review, correct, and sign. Do not represent simulated results as measured results.

## macOS / MacBook M5 (Apple Silicon)
Read START_HERE_MAC.txt. In Finder, extract the ZIP, then:
- Double-click `run_pipeline.command`: first run automatically installs project-local uv, native Python 3.12 and the pinned libraries. It then runs the complete AI pipeline.
- Double-click `run_app.command`: starts a local server at http://127.0.0.1:8501 (or a free port if occupied) and opens the default browser. Keep Terminal open; Control+C stops it.
- Or double-click `run_project.command` to do both in one go.
- `open_dashboard.command` opens the already generated offline dashboard without Python or internet.

The first setup needs internet to download the official uv installer, managed Python binaries and PyPI wheels. No sudo, Homebrew, manual Python install or shell profile changes are required. Later runs reuse the project-local environment if valid. If Finder blocks the script, review the specific launcher and see START_HERE_MAC.txt. These scripts target Apple Silicon macOS 14 or later; the core pipeline and localhost server were tested on Linux, not on an actual MacBook M5. Pinning the core libraries retains the benchmark configuration. See https://docs.astral.sh/uv/configuration/installer/ and https://docs.astral.sh/uv/guides/install-python/.

## Quick start (no installation)
Extract the entire ZIP and double-click `app/dashboard.html` (or `open_dashboard.bat` on Windows). The saved interactive dashboard works offline. Six sidebar pages provide:
1. Overview — selected-period KPIs, daily consumption, flag comparison and latest alerts.
2. Energy Analysis — hourly observed/expected chart, peak and mean consumption, daily aggregates.
3. Anomaly Detection — score, direction and date filters, explanations and filtered CSV exports.
4. Model Comparison — benchmark metrics, comparison bars and confusion counts.
5. Manual Verification — candidate selector, human assessment with evidence and CSV exports. Entries exist in browser memory only until exported.
6. About Project — team, official objectives, pipeline, data split and limitations.
The root index.html also points to app/dashboard.html for static GitHub Pages hosting if the students enable it; no external hosting is required for local use.

## Reproduce the experiment
Python 3.12 recommended. From the extracted project folder:
```
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python src/pipeline.py
python -m unittest discover -s tests -v
```
Open app/dashboard.html again. On macOS the launcher-created interpreter is `.venv/bin/python`; use it for custom CSV and review commands. The pipeline writes metrics.json, scored_test.csv, figures and review_candidates.csv in results/, and rebuilds the dashboard. The seeded hourly data are regenerated in data/. No downloaded models are required. Do not overwrite the supplied benchmark metrics with real data unless you preserve a separate copy first.

## Real facility data
Official challenge: https://www.drivendata.org/competitions/52/anomaly-detection-electricity/
Access requires a DrivenData account/rules acceptance; follow the current organizer terms. Not bundled. Download permitted data manually and convert one meter to hourly interval energy (kWh), not cumulative readings. Use CSV columns `timestamp,kwh`; timestamp format YYYY-MM-DD HH:MM:SS. At least 28 consecutive days, no duplicate times, gaps, negatives, missing/invalid values, or timezone offsets. Resolve DST by converting to a fixed time basis; report cleaning decisions. Do not use a facility's private data without permission.
```
python src/pipeline.py --csv path/to/hourly_meter.csv
```
The real-data path trains on the first 50%, calibrates on the next 20%, scores the final 30%, and does not display synthetic metrics. It assumes the training period is mostly normal.

## Independent verification (required for Objective 2)
1. Open Manual Verification in the dashboard. The candidate list intentionally omits injected truth and model identity. Alternatively export a blank queue or copy results/review_candidates.csv.
2. Inspect each candidate using independent meter/equipment logs, schedules or maintenance records. Choose normal, anomaly or uncertain; enter reviewer and evidence note, click Save review in session. Do not invent entries. Export before closing or refreshing. Alternatively edit these same three columns directly in the CSV; keep timestamps unchanged.
3. Save/export as reviewed.csv, then run `python src/review.py reviewed.csv`. Reviewed Precision@50 is reported only if all top 50 are labeled normal/anomaly with reviewer and evidence note. No result is reported if review is incomplete.
4. Real detection delay/lead time needs independently documented event onset and a real comparison discovery time; false alarms/month requires verified non-events throughout the period. The demo metrics use only known simulated events and a hypothetical 24-hour review delay.
5. Replace the draft report's simulated results with verified results if real data are obtained, and update the screenshot/report. Both members must understand and demonstrate their work.

## Baseline and method
The baseline raises an alert when absolute percentage deviation from a training-only weekday-hour median reaches 25%. The proposed Isolation Forest uses signed deviation, previous-hour change and trailing 6/24-hour deviation averages. Fit only on training, threshold at the 99th percentile of validation scores; no test labels used. Precision@50 uses score ranking and may include hours below alert thresholds. Detection delay is first alert during each injected event minus onset; lead is 24h minus delay (hypothetical review reference; not real early warning). False alarms per month = false-positive hours / (test hours / 730.5). Lower is better; hours are counted, not grouped incidents.

## Files
data/ generated readings, provenance; notebooks/ runnable EDA notebook; src/ pipeline and review script; index.html root entry for static hosting; app/ six-page HTML dashboard, template and localhost server; scripts/ macOS setup helper; results/ metrics, scores, candidate review and figures; report/ report draft; presentation/ suggested slide outline; tests/ smoke and metric checks.
