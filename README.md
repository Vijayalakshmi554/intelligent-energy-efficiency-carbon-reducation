# Intelligent Energy Efficiency Assessment and Carbon Reduction Framework

A machine-learning-based energy assessment project using the Appliances Energy Prediction dataset. The application includes a trained Linear Regression model, a FastAPI backend, an interactive dashboard, user authentication, and individual prediction history.

## Features

- User registration, login, and logout.
- Password hashing using PBKDF2.
- Overview dashboard with historical energy consumption data and charts.
- Energy prediction using a trained Linear Regression model.
- Energy efficiency classification and anomaly detection.
- Estimated CO₂ emission calculation.
- Analytics dashboard and CSV export.
- Carbon reduction recommendations.
- User-specific prediction history.

## Technology Stack

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, FastAPI
- **Machine Learning:** Scikit-learn, Linear Regression
- **Database:** SQLite
- **Data Analysis:** Pandas, NumPy, Jupyter Notebook

## Project Structure

```text
intelligent-energy-efficiency/
├── dashboard/       # HTML, CSS and JavaScript frontend
├── data/            # Dataset and runtime database
├── docs/            # Research paper and document-generation script
├── models/          # Trained machine learning model
├── notebooks/       # Exploratory data analysis
├── results/         # Assessment results and charts
├── src/             # FastAPI backend and model inference
├── requirements.txt
├── requirements-dev.txt
├── run.bat
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Vijayalakshmi554/intelligent-energy-efficiency-carbon-reducation.git
cd intelligent-energy-efficiency-carbon-reducation
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Run the Application

Start the FastAPI application from the project root:

```bash
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Open the following URLs:

- **Dashboard:** http://127.0.0.1:8000/dashboard/
- **API Documentation:** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/health

The FastAPI backend serves the dashboard, so only one server is required.

## How to Use

1. Register a new account or log in.
2. Open the overview dashboard.
3. Navigate to the energy prediction section.
4. Enter the required input values.
5. Generate an energy consumption prediction.
6. View the predicted energy, CO₂ estimate, efficiency status, and recommendations.
7. Explore analytics and prediction history.

## Model and Assessment Details

The application uses the trained Linear Regression model stored at:

`models/linear_regression_model.pkl`

Each prediction represents appliance energy consumption in Wh for a 10-minute interval, matching the dataset's `Appliances` column.

### Assessment Rules

| Category | Condition |
|---|---|
| Efficient | Predicted energy ≤ 50 Wh |
| Normal | 50 Wh < predicted energy ≤ 100 Wh |
| High | Predicted energy > 100 Wh |
| Anomaly | Predicted energy > 175 Wh |

**CO₂ calculation:**

- Energy (kWh) = Energy (Wh) / 1000
- Estimated CO₂ (kg) = Energy (kWh) × 0.710

The efficiency boundaries, anomaly threshold, and carbon emission factor are project-defined assumptions, not universal standards. Predictions are estimates, not direct meter readings.

## Authentication and Data Storage

The application stores user accounts, password hashes, sessions, and prediction history in:

`data/energy_portal.db`

The database is created automatically when the backend starts. Passwords are not stored in plain text. Prediction history is associated with the signed-in user.

## Run Tests

```bash
python -m unittest src.test_models -v
```

## Research and Project Materials

The repository includes:

- Original energy consumption dataset
- Exploratory data analysis notebook
- Model assessment results
- Visualization charts
- Conference paper draft

To install development dependencies and generate the research documents:

```bash
pip install -r requirements-dev.txt
python docs/generate_final_outputs.py
```

## Future Scope

- Integration with additional machine learning models.
- Improved energy efficiency recommendations.
- More detailed carbon emission analysis.
- Cloud deployment and persistent database storage.

## Project Purpose

The objective of this project is to assess household appliance energy consumption, identify inefficient usage patterns, estimate associated carbon emissions, and provide recommendations that support energy efficiency and carbon reduction.