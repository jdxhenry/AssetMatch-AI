# AssetMatch AI

Local prototype for reconciling IT asset inventories from discovery and CMDB tools. It standardizes inventory fields, retrieves plausible cross-source pairs, scores those pairs, and leaves every decision to a human reviewer. It never writes to, merges, or deletes source-system records.

The demo represents Lansweeper, ServiceNow CMDB, SCCM, Snow, and Flexera with fictional records. It uses pandas, scikit-learn, and Streamlit and runs on a CPU without a paid AI API.

## Features

- Reproducible synthetic datasets with hidden ground-truth IDs for evaluation.
- CSV validation and normalization for hostnames, serial numbers, manufacturers, models, operating systems, and device types.
- TF-IDF character n-gram cosine similarity and nearest-neighbor candidate retrieval, supplemented by exact-serial blocking.
- Logistic regression pair scoring with hostname/model/vendor/OS/device-type features and explicit serial conflict evidence.
- Identity-level train/test separation, precision, recall, F1, confusion matrix, candidate retrieval recall, false-positive counts, and an exact-serial baseline.
- Streamlit dashboard with CSV uploads, side-by-side match review, local decision history, and CSV downloads.

## Quick start

Use Python 3.10 or later:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Select **Synthetic demo** in the sidebar to explore the generated multi-source records. To use your own inventory, select **Upload CSV files** and provide at least two CSV files. Each file should contain one or more identity fields, such as `hostname`, `serial_number`, `manufacturer`, `model`, `operating_system`, and `device_type`. Source names are taken from the upload filenames. Common aliases such as `computer_name`, `serial`, and `vendor` are accepted.

## Generate a synthetic CSV

```powershell
python -m assetmatch.synthetic --assets 60 --seed 17 --output data\synthetic_inventory.csv
```

The CSV includes `ground_truth_id` for offline evaluation. The application removes it before matching and never uses it as a model feature.

## Evaluation and safeguards

The model's 120 synthetic asset identities are split before pair generation: no identity appears in both training and test partitions. Candidate retrieval recall is reported separately from pair classification metrics. Results are illustrative, depend on the synthetic data design, and are not evidence of real-world accuracy. Similar descriptions do not prove identity; conflicting serial numbers are shown as a warning, and missing identifiers are not treated as matches.

Analyst confirmations and rejections are stored locally in `~/.assetmatch-ai/review_history.sqlite3` (Windows: the current user's home directory). Set `ASSETMATCH_DB_PATH` to choose another local database file. Uploaded inventories are processed in the app session and are not sent to an external service. Treat inventory exports as sensitive; use only data you are authorized to process.

## Tests

```powershell
python -m pytest
```

## Project layout

```text
app.py                    Streamlit dashboard
assetmatch/normalization.py
assetmatch/schema.py      Common inventory schema and validation
assetmatch/synthetic.py   Synthetic data generator
assetmatch/matching.py    Candidate retrieval, scoring, evaluation
assetmatch/review_store.py
tests/test_assetmatch.py
```

## Project status

- [x] Synthetic multi-source inventory and known duplicate labels
- [x] Data normalization and CSV validation
- [x] TF-IDF candidate retrieval and logistic-regression scoring
- [x] Held-out evaluation and exact-identifier baseline
- [x] Streamlit review workflow and local decision history
- [x] CSV exports and focused tests
- [ ] Screenshots and hosted working demo
- [ ] Publish implementation to GitHub

AssetMatch AI is an independent educational project. It is not affiliated with or endorsed by Lansweeper, ServiceNow, Microsoft, Snow Software, Flexera, or the other vendors referenced in the demo.
