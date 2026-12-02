<<<<<<< HEAD
# Intelligent Energy Efficiency Assessment and Carbon Reduction Framework

A machine-learning energy assessment project using the Appliances Energy Prediction dataset. The application includes the existing trained Linear Regression model, a FastAPI service, an interactive multi-view dashboard, account registration/login/logout, and per-user prediction history.

## Features

- Account registration and login with salted PBKDF2 password hashing.
- Session tokens stored server-side; logout revokes the current session.
- Overview dashboard with historical dataset KPIs, recent readings and charts.
- Energy prediction using the existing `models/linear_regression_model.pkl` model.
- Project-defined efficiency classification and anomaly flagging.
- Estimated CO₂ using the project's configured factor of 0.710 kg CO₂/kWh.
- Analytics view and CSV export of the latest assessment records.
- Carbon intelligence guidance and account-specific prediction history.

## Project structure

```text
intelligent-energy-efficiency/
├── dashboard/                 # HTML, CSS and JavaScript frontend
├── data/                      # Dataset and runtime SQLite database
├── docs/                      # Paper draft and script that builds the Word/PowerPoint versions
├── models/                    # Trained Linear Regression model
├── notebooks/                 # EDA notebook
├── results/                   # Assessment CSV and charts
├── src/main.py                # FastAPI backend, auth and ML inference
├── requirements.txt           # Runtime dependencies
└── requirements-dev.txt       # Notebook and document-generation extras
```

## Setup (Windows PowerShell)

Run commands from the project root (the folder containing `requirements.txt`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Start the application (one command)

The backend now serves the dashboard itself, so only one server is needed.

- **Windows:** double-click `run.bat` (or run `python -m uvicorn src.main:app --port 8000` after installing requirements).
- **macOS/Linux:** `./run.sh`

Then open <http://127.0.0.1:8000/dashboard/>. API docs: <http://127.0.0.1:8000/docs>.

### Use it on your phone or tablet
1. Connect the phone to the **same Wi-Fi** as your computer.
2. Start the project with **`run-phone.bat`** (Windows) or **`./run-phone.sh`** (Mac/Linux).
3. The window prints a line like `On your phone: http://192.168.x.x:8000/dashboard/`. Open that address in the phone's browser.
4. If Windows asks about the firewall, choose **Allow** for private networks.

The dashboard is responsive: on a phone the menu becomes a swipeable bar, and the members list turns into cards. Use `run.sh` / `run.bat` when you only need the computer (they listen on this computer only, which is safer on shared Wi-Fi).

## How to use the dashboard

1. **Overview** - click **Run an energy prediction**.
2. **Energy prediction** - enter values and click **Generate prediction**.
3. **Analytics & reports** - see predicted energy, CO2, efficiency status and recommendation.

Create an account on first use (stored locally in `data/energy_portal.db`, which is created automatically on first start).


**Members & devices.** *Profile & settings* shows how many members are registered, who is active now, who logged in before, each member's email, and the device they use (phone, tablet or laptop/desktop, with browser and OS). A member counts as active while their dashboard has checked in within the last 5 minutes. Data comes from the `/members` endpoint and the `login_activity` table.

## Authentication and data

User accounts, password hashes, active sessions and prediction history are stored in `data/energy_portal.db`, which is created automatically on first backend startup. Passwords are not stored in plain text. Sessions expire after seven days and logout revokes the session. Prediction history is scoped to the signed-in account. Historical dataset summary endpoints remain available for the project dashboard; individual predictions are saved when the request includes a valid session token.

For a public deployment, set a strong secret/configuration, use HTTPS, restrict CORS to the deployed frontend origin, and add rate limiting and account recovery. The included setup is intended for a local academic demonstration, not production deployment.

## Model notes

The existing Linear Regression model is loaded from `models/linear_regression_model.pkl`. The API preserves the original `/predict`, `/summary`, `/latest`, `/health` and `/` routes, and adds `/auth/register`, `/auth/login`, `/auth/me`, `/auth/logout` and `/history`.

The configured efficiency boundaries (50 Wh and 100 Wh), anomaly threshold (175 Wh), and carbon factor (0.710 kg CO₂/kWh) are project assumptions, not universal standards. Model predictions are estimates, not direct meter readings.

## Assessment rules (single source of truth in `src/main.py`)

Each prediction is appliance energy in Wh for one 10-minute interval, the same unit as the dataset's `Appliances` column.

| Status | Rule |
|---|---|
| Efficient | predicted energy ≤ 50 Wh (dataset 25th percentile) |
| Normal | 50 Wh < predicted energy ≤ 100 Wh (dataset 75th percentile) |
| High | predicted energy > 100 Wh |
| Anomaly flag | predicted energy > 175 Wh |

- Energy (kWh) = Wh ÷ 1000; Estimated CO₂ (kg) = kWh × 0.710.
- The same functions classify live predictions and the dataset summary, and `/config` exposes the thresholds to the dashboard.
- Recommendations are generated from the predicted energy, CO₂, status, anomaly flag and the inputs that push the estimate up most (lighting, room temperatures and humidity, evening peak, weekend). Inputs outside the training data range are flagged.
- The prediction form opens with the dataset's median (typical) conditions, which predict about 79.8 Wh (Normal). Example: set T3 to 21 for Efficient (about 48.8 Wh), or lighting to 20 Wh for High (about 120.9 Wh).
- Weekend status follows the day of week (0 = Monday … 6 = Sunday; 5 and 6 are weekend), as in training.

Run the tests with `python -m unittest src.test_models -v`.

## Dataset and research material

The original dataset, exploratory notebook, project results and paper draft are retained in the repository. Run `pip install -r requirements-dev.txt` and then `python docs/generate_final_outputs.py` to build the Word paper and PowerPoint deck. The repository archive supplied for this upgrade did not contain the `random_forest_lag_model.pkl` file mentioned in the previous test script/README tree; the current application therefore continues to use the supplied Linear Regression model and does not fabricate a missing model.
=======
# intelligent-energy-efficiency

>>>>>>> dc2c3cd578f054ed5b296ee9780e27bfc8544705
