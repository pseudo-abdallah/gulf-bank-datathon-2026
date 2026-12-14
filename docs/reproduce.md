# Run the portfolio

[Project](../README.md) · [Results](results.md) · [Private-data boundary](audit.md)

## 1 · Offline dashboard

Open [`dashboard/index.html`](../dashboard/index.html) from the cloned repository in a modern browser. Keep the dashboard directory together. The committed [demo snapshot](../dashboard/demo.js) uses only seeded fictional values. No web server, account or model is required.

To regenerate the demo, run `python dashboard/build_data.py` from the repository root using the environment below. The generator accepts no data paths. With seed `20261212` it creates 16,000 fictional credit profiles, two alternative scores for the same 40,000 payments, and another 40,000 independent payments. It saves summaries, example rankings and chart data. The simulation is independent of the fitted models.

## 2 · Python installation

Use 64-bit CPython 3.12. Run the commands from the repository root. The credit model was serialized with scikit-learn 1.9.1. The fraud Isolation Forest used 1.10.0. For a clean replay, keep the interpreters separate. The first environment is sufficient for the synthetic tests.

### PowerShell

```powershell
py -3.12 -m venv .venv
py -3.12 -m venv .venv-fraud
$credit = (Resolve-Path .venv/Scripts/python.exe).Path
$fraud = (Resolve-Path .venv-fraud/Scripts/python.exe).Path
& $credit -m pip install -r requirements.txt -r requirements-dev.txt
& $fraud -m pip install -r requirements-fraud.txt -r requirements-dev.txt
& $credit -m pytest -q
& $fraud -m pytest -q
```

### macOS or Linux

```bash
python3.12 -m venv .venv
python3.12 -m venv .venv-fraud
credit="$PWD/.venv/bin/python"
fraud="$PWD/.venv-fraud/bin/python"
"$credit" -m pip install -r requirements.txt -r requirements-dev.txt
"$fraud" -m pip install -r requirements-fraud.txt -r requirements-dev.txt
"$credit" -m pytest -q
"$fraud" -m pytest -q
```

The Python tests build fictional monthly histories and payments in temporary directories. They exercise all credit specialists, five card folds, both LightGBM stages and the anomaly model. The synthetic fraud fit reduces boosting to four rounds for speed. Real training uses 400. The repository hygiene check needs a Git checkout.

### Optional browser tests

Use Node.js 22 and a browser installed by Playwright. The checks load the local HTML file, reject network requests and exercise keyboard navigation, thresholds, chart tables, themes and scenario selection at 320, 390, 768 and 1440 pixels.

```bash
npm install --ignore-scripts --no-save --no-package-lock playwright@1.62.1
npx playwright install chromium
node tests/dashboard.cjs
```

Set `CHROME_PATH` to an installed Chrome executable to skip the browser download. Use `node tests/dashboard.cjs --screenshots` to refresh the three README screenshots from the synthetic demo. Rendering varies slightly by platform and fonts.

## 3 · Restore the exact fitted models

This step is only needed for frozen-model replay. Use a trusted full Git clone of the team repository with both historical commits available. A default-branch ZIP omits them. The command below creates a separate read-only source copy for extraction.

```bash
git clone --bare https://github.com/Abdulla5w5/gulf-bank-datathon-models.git ../byte-me-source.git
python -m byteme.artifacts ../byte-me-source.git
```

The restore command uses only Python’s standard library and Git. Substitute `py -3.12` if needed. It reads three blobs by commit and path, verifies SHA-256 against [the manifest](../byteme/artifacts.json), and stores them in ignored `.models/`. Existing files with different hashes stop restoration. Prediction verifies the exact bytes again before deserialization. Only use trusted artifacts and a trusted manifest. Joblib can execute code when loaded.

## 4 · Score authorized data

Keep all competition data and outputs outside the checkout. Use a **new** destination for each run. These examples assume an authorized kit at `../private/data`. For the second portfolio, swap only the data path and output directory. The same saved models apply.

```powershell
& $credit predict.py ../private/data ../private/replay-main --fraud-python $fraud
& $credit predict.py ../private/new-data ../private/replay-new --fraud-python $fraud
```

```bash
"$credit" predict.py ../private/data ../private/replay-main --fraud-python "$fraud"
"$credit" predict.py ../private/new-data ../private/replay-new --fraud-python "$fraud"
```

For the two-argument handover convention, set `BYTEME_FRAUD_PYTHON` to the absolute fraud interpreter path and invoke `python predict.py DATA_DIR OUT_DIR` with the credit interpreter. For one task, run its own interpreter with `--task credit` or `--task fraud`. The CLI checks for existing submission files and stages results until both pipelines finish.

### Input contract

The implementation reads organizer-compatible CSVs with header rows. Keep IDs as strings and supply complete history. The last account month determines the credit scoring date. Fraud timestamps use whole seconds within the competition period.

| File | Required fields |
| --- | --- |
| `accounts.csv` | account_id, customer_id, product, principal_or_limit, open_date, annual_rate, tenor_months, installment |
| `account_months.csv` | account_id, month_end, dpd, balance, spend, due, paid |
| `customers.csv` | customer_id, age, monthly_salary, tenure_years, employer_type, segment |
| `customer_months.csv` | customer_id, month_end, salary_credit, end_balance, debit_spend, cash_withdrawn, debit_count |
| `credit_test_accounts.csv` | account_id |
| `transactions.csv` | txn_id, account_id, ts, amount_kwd, merchant_id, channel, country, device_id |
| `merchants.csv` | merchant_id, country, category |
| `fraud_test_ids.csv` | txn_id |
| `fraud_train_labels.csv` | txn_id, is_fraud (training only) |

Each output has a header and one row per requested ID in request order. `credit_submission.csv` contains `account_id,p_default`. `fraud_submission.csv` contains `txn_id,p_fraud`. The second score is a monotone transform of estimated review value. Processing all payments together can be memory-intensive and take several minutes.

### Verify a saved submission

```bash
python verify_replay.py ../private/reference/credit_submission.csv ../private/replay-main/credit_submission.csv
python verify_replay.py ../private/reference/fraud_submission.csv ../private/replay-main/fraud_submission.csv
```

This standard-library comparator rejects empty submissions, repeated IDs, out-of-range values and mismatches. It compares decimal values by ID without displaying rows. Repeat with the second portfolio’s references. Use the organizer’s separate scorer only with authorized labels.

## 5 · Retrain independently

Use the matching interpreter for each task. The final configuration expects the original kit timeline. The direct credit model starts at June 2024 and requires complete follow-up. Fraud requires both classes of labeled transactions. Keep the original training directory fixed when scoring a different target.

```powershell
& $credit train.py credit ../private/data ../private/refit-credit
& $fraud train.py fraud ../private/data ../private/refit-fraud
```

```bash
"$credit" train.py credit ../private/data ../private/refit-credit
"$fraud" train.py fraud ../private/data ../private/refit-fraud
```

Add `--target ../private/new-data` to score a different portfolio after fitting. Each trainer saves new artifacts and predictions in its own fresh directory. Fresh fits do not replace the locked submission models. Platform differences in numerical libraries, tree construction and sampling can change a refit. Use the locked artifacts to reproduce historical outputs.
