from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, model_validator
from pathlib import Path
from typing import Optional
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json, pandas as pd, joblib, sqlite3, hashlib, secrets, hmac

app = FastAPI(title="Intelligent Energy Efficiency & Carbon Intelligence", version="2.1.0", description="ML-powered energy prediction, assessment and carbon intelligence.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_FILE = BASE_DIR / "results" / "energy_assessment_results.csv"
DATASET_FILE = BASE_DIR / "data" / "energydata_complete.csv"
MODEL_FILE = BASE_DIR / "models" / "linear_regression_model.pkl"
DB_FILE = BASE_DIR / "data" / "energy_portal.db"
model = joblib.load(MODEL_FILE)
# The model was trained on a DataFrame, so it knows its exact feature order.
FEATURES = [str(f) for f in getattr(model, "feature_names_in_", [])]

# ---------------------------------------------------------------------------
# Assessment configuration (single source of truth for backend and dashboard)
# ---------------------------------------------------------------------------
# Each dataset reading (and each prediction) is appliance energy in Wh for one 10-minute interval.
INTERVAL_MINUTES = 10
INTERVALS_PER_DAY = 24 * 60 // INTERVAL_MINUTES          # 144
EMISSION_FACTOR_KG_PER_KWH = 0.710                        # project carbon factor (kg CO2 per kWh)
EFFICIENT_MAX_WH = 50.0     # 25th percentile of the dataset's Appliances readings
NORMAL_MAX_WH = 100.0       # 75th percentile of the dataset's Appliances readings
ANOMALY_THRESHOLD_WH = 175.0  # project anomaly threshold (unusually high consumption)
THRESHOLDS = {"efficient_max_wh": EFFICIENT_MAX_WH, "normal_max_wh": NORMAL_MAX_WH, "anomaly_wh": ANOMALY_THRESHOLD_WH, "emission_factor_kg_per_kwh": EMISSION_FACTOR_KG_PER_KWH, "interval_minutes": INTERVAL_MINUTES}

# Room names of the sensors in the UCI Appliances Energy Prediction dataset.
ZONES = {"1": "kitchen", "2": "living room", "3": "laundry room", "4": "office room", "5": "bathroom", "6": "outside (north side)", "7": "ironing room", "8": "teenager's room", "9": "parents' room"}


def classify_efficiency(energy_wh: float) -> str:
    """Efficient <= 50 Wh < Normal <= 100 Wh < High (per 10-minute interval)."""
    if energy_wh <= EFFICIENT_MAX_WH:
        return "Efficient"
    if energy_wh <= NORMAL_MAX_WH:
        return "Normal"
    return "High"


def is_anomaly(energy_wh: float) -> bool:
    return energy_wh > ANOMALY_THRESHOLD_WH


def co2_from_kwh(energy_kwh: float) -> float:
    return energy_kwh * EMISSION_FACTOR_KG_PER_KWH


@lru_cache(maxsize=1)
def feature_reference():
    """Typical (median) value and observed range of every model feature in the training dataset."""
    df = pd.read_csv(DATASET_FILE, parse_dates=["date"])
    df["hour"] = df["date"].dt.hour
    df["minute"] = df["date"].dt.minute
    df["day_of_week"] = df["date"].dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    stats = df[FEATURES].agg(["median", "min", "max"])
    return {f: {"median": float(stats.at["median", f]), "min": float(stats.at["min", f]), "max": float(stats.at["max", f])} for f in FEATURES}


@lru_cache(maxsize=1)
def load_results():
    df = pd.read_csv(RESULTS_FILE)
    df["Anomaly"] = df["Anomaly"].astype(str).str.lower().eq("true")
    return df


class PredictionInput(BaseModel):
    lights: float = Field(ge=0)
    T1: float; RH_1: float = Field(ge=0, le=100); T2: float; RH_2: float = Field(ge=0, le=100); T3: float; RH_3: float = Field(ge=0, le=100)
    T4: float; RH_4: float = Field(ge=0, le=100); T5: float; RH_5: float = Field(ge=0, le=100); T6: float; RH_6: float = Field(ge=0, le=100)
    T7: float; RH_7: float = Field(ge=0, le=100); T8: float; RH_8: float = Field(ge=0, le=100); T9: float; RH_9: float = Field(ge=0, le=100)
    T_out: float; Press_mm_hg: float = Field(gt=0); RH_out: float = Field(ge=0, le=100); Windspeed: float = Field(ge=0); Visibility: float = Field(ge=0); Tdewpoint: float
    hour: int = Field(ge=0, le=23); minute: int = Field(ge=0, le=59)
    day_of_week: int = Field(ge=0, le=6); is_weekend: int = Field(ge=0, le=1)

    @model_validator(mode="after")
    def weekend_matches_day(self):
        # Same definition used for training: Monday=0 ... Sunday=6, weekend = Saturday/Sunday.
        if self.is_weekend != int(self.day_of_week >= 5):
            raise ValueError("Weekend status must match the day of week (5 = Saturday and 6 = Sunday are weekend days).")
        return self


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=8, max_length=128)
class LoginInput(BaseModel):
    email: str
    password: str


def connect_db():
    con = sqlite3.connect(DB_FILE); con.row_factory = sqlite3.Row; return con

def init_db():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    with connect_db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,salt TEXT NOT NULL,created_at TEXT NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL,expires_at TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id))")
        con.execute("CREATE TABLE IF NOT EXISTS prediction_history(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,predicted_energy_wh REAL NOT NULL,energy_kwh REAL NOT NULL,estimated_co2_kg REAL NOT NULL,efficiency_status TEXT NOT NULL,anomaly INTEGER NOT NULL,recommendation TEXT NOT NULL,created_at TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id))")
        con.execute("CREATE TABLE IF NOT EXISTS login_activity(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,token_hash TEXT NOT NULL,device_type TEXT NOT NULL,device_label TEXT NOT NULL,logged_in_at TEXT NOT NULL,last_seen TEXT NOT NULL,logged_out_at TEXT,FOREIGN KEY(user_id) REFERENCES users(id))")
        for old in con.execute("SELECT token_hash,user_id,expires_at FROM sessions WHERE token_hash NOT IN (SELECT token_hash FROM login_activity)").fetchall():  # sessions from before activity tracking existed
            started = (datetime.fromisoformat(old["expires_at"]) - timedelta(days=7)).isoformat()
            con.execute("INSERT INTO login_activity(user_id,token_hash,device_type,device_label,logged_in_at,last_seen) VALUES(?,?,?,?,?,?)", (old["user_id"], old["token_hash"], "Unknown", "Unknown device", started, started))
        columns = {row["name"] for row in con.execute("PRAGMA table_info(prediction_history)")}
        if "recommendations_json" not in columns:
            con.execute("ALTER TABLE prediction_history ADD COLUMN recommendations_json TEXT NOT NULL DEFAULT '[]'")
init_db()

def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240000).hex()

ACTIVE_WINDOW_MINUTES = 5  # a member counts as "active now" if their dashboard checked in within this time

def detect_device(user_agent):
    ua = (user_agent or "").lower()
    if not ua: return "Unknown", "Unknown device"
    if "ipad" in ua or "tablet" in ua or ("android" in ua and "mobile" not in ua): kind = "Tablet"
    elif "iphone" in ua or "ipod" in ua or "mobile" in ua or "android" in ua: kind = "Phone"
    else: kind = "Laptop / Desktop"
    os_name = next((n for k, n in (("windows", "Windows"), ("iphone", "iOS"), ("ipad", "iPadOS"), ("android", "Android"), ("mac os", "macOS"), ("cros", "ChromeOS"), ("linux", "Linux")) if k in ua), "Unknown OS")
    browser = next((n for k, n in (("edg/", "Edge"), ("opr/", "Opera"), ("firefox", "Firefox"), ("chrome", "Chrome"), ("crios", "Chrome"), ("safari", "Safari")) if k in ua), "Browser")
    return kind, f"{browser} on {os_name}"

def create_session(user_id, user_agent=""):
    token = secrets.token_urlsafe(36); digest = hashlib.sha256(token.encode()).hexdigest()
    expiry = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    with connect_db() as con:
        con.execute("DELETE FROM sessions WHERE expires_at < ?", (datetime.now(timezone.utc).isoformat(),))  # purge stale sessions
        con.execute("INSERT INTO sessions VALUES(?,?,?)", (digest, user_id, expiry))
        now = datetime.now(timezone.utc).isoformat(); kind, label = detect_device(user_agent)
        con.execute("INSERT INTO login_activity(user_id,token_hash,device_type,device_label,logged_in_at,last_seen) VALUES(?,?,?,?,?,?)", (user_id, digest, kind, label, now, now))
    return token

def get_user(authorization):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401, "Please sign in to continue.")
    digest = hashlib.sha256(authorization[7:].encode()).hexdigest()
    with connect_db() as con:
        row = con.execute("SELECT users.id,users.name,users.email,sessions.expires_at FROM sessions JOIN users ON users.id=sessions.user_id WHERE sessions.token_hash=?", (digest,)).fetchone()
        if not row: raise HTTPException(401, "Session is invalid. Please sign in again.")
        expired = datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc)
        if expired: con.execute("DELETE FROM sessions WHERE token_hash=?", (digest,))
        else: con.execute("UPDATE login_activity SET last_seen=? WHERE token_hash=?", (datetime.now(timezone.utc).isoformat(), digest))
    if expired: raise HTTPException(401, "Session expired. Please sign in again.")  # raised after the with-block so the delete is committed
    return dict(row), digest


# ---------------------------------------------------------------------------
# Recommendation engine
# ---------------------------------------------------------------------------
def _feature_label(name):
    if name == "lights":
        return "Lighting"
    kind, _, zone = name.partition("_")
    if name.startswith("RH_") and zone in ZONES:
        return f"Humidity in the {ZONES[zone]}"
    if name.startswith("T") and name[1:] in ZONES:
        return f"Temperature in the {ZONES[name[1:]]}"
    return name

def _driver_advice(name, value, typical, delta):
    if name == "lights":
        return f"Lighting ({value:g} Wh) adds about {delta:.0f} Wh to this estimate compared with a typical interval. Switch off lights in empty rooms and use daylight or LED lamps."
    label = _feature_label(name)
    if name.startswith("RH_"):
        return f"{label} ({value:g}% vs a typical {typical:.0f}%) adds about {delta:.0f} Wh. Ventilate the room, use the exhaust fan while cooking or bathing, and avoid drying clothes indoors."
    direction = "higher" if value > typical else "lower"
    return f"{label} ({value:g} °C, {direction} than the typical {typical:.1f} °C) adds about {delta:.0f} Wh. Check heating settings and appliances running in that room, and keep doors and windows closed while heating."

def _top_drivers(values, limit=2, min_delta_wh=5.0):
    """Controllable features that push this prediction up the most, relative to typical dataset conditions."""
    ref = feature_reference()
    controllable = ["lights"] + [f"T{i}" for i in (1, 2, 3, 4, 5, 7, 8, 9)] + [f"RH_{i}" for i in (1, 2, 3, 4, 5, 7, 8, 9)]
    coefs = dict(zip(FEATURES, getattr(model, "coef_", [])))
    drivers = []
    for name in controllable:
        if name not in coefs: continue
        typical = ref[name]["median"]
        delta = float(coefs[name]) * (values[name] - typical)
        if delta >= min_delta_wh:
            drivers.append((delta, name, values[name], typical))
    drivers.sort(reverse=True)
    return drivers[:limit]

def build_recommendations(values, energy_wh, co2_kg, status, anomaly, out_of_range=(), raw_prediction=None):
    daily_kwh = energy_wh * INTERVALS_PER_DAY / 1000
    daily_co2 = co2_from_kwh(daily_kwh)
    if anomaly:
        headline = (f"Unusually high consumption: {energy_wh:.1f} Wh in a {INTERVAL_MINUTES}-minute interval is above the {ANOMALY_THRESHOLD_WH:.0f} Wh anomaly limit "
                    f"({co2_kg:.4f} kg CO₂). If this continued all day it would reach {daily_kwh:.1f} kWh and {daily_co2:.1f} kg CO₂.")
    elif status == "High":
        headline = (f"High consumption: {energy_wh:.1f} Wh is {energy_wh - NORMAL_MAX_WH:.1f} Wh above the {NORMAL_MAX_WH:.0f} Wh Normal limit "
                    f"({co2_kg:.4f} kg CO₂ per interval, about {daily_co2:.1f} kg CO₂ per day at this rate).")
    elif status == "Normal":
        headline = (f"Normal consumption: {energy_wh:.1f} Wh is within the {EFFICIENT_MAX_WH:.0f}–{NORMAL_MAX_WH:.0f} Wh range "
                    f"({co2_kg:.4f} kg CO₂ per interval, about {daily_co2:.1f} kg CO₂ per day at this rate).")
    else:
        headline = (f"Efficient consumption: {energy_wh:.1f} Wh is at or below the {EFFICIENT_MAX_WH:.0f} Wh efficient limit "
                    f"({co2_kg:.4f} kg CO₂ per interval, about {daily_co2:.1f} kg CO₂ per day at this rate).")

    actions = []
    if out_of_range:
        note = "The model returned a negative value, shown as 0 Wh. " if raw_prediction is not None and raw_prediction < 0 else ""
        actions.append(f"{note}These inputs are outside the range the model was trained on: {', '.join(out_of_range)}. Treat this estimate with caution and check those values.")
    if anomaly:
        actions.append("Check which high-power appliances are running now (oven, washer, dryer, iron, water heater) and switch off anything that is not needed.")
    if status in ("High", "Normal"):
        actions += [_driver_advice(name, value, typical, delta) for delta, name, value, typical in _top_drivers(values)]
    if status == "Normal" and not _top_drivers(values):
        actions.append("Conditions are close to typical for this home, so savings come from habits: switch off idle appliances and devices on standby.")
    if status == "High":
        save_wh = energy_wh - NORMAL_MAX_WH
        save_co2_day = co2_from_kwh(save_wh * INTERVALS_PER_DAY / 1000)
        actions.append(f"Cutting {save_wh:.1f} Wh per interval would bring this into the Normal range and avoid about {save_co2_day:.2f} kg CO₂ per day.")
    elif status == "Normal":
        save_wh = energy_wh - EFFICIENT_MAX_WH
        save_co2_day = co2_from_kwh(save_wh * INTERVALS_PER_DAY / 1000)
        actions.append(f"Trimming {save_wh:.1f} Wh per interval would reach the Efficient level and avoid about {save_co2_day:.2f} kg CO₂ per day.")
    if status != "Efficient" and 17 <= values["hour"] <= 21:
        actions.append("This is the evening peak (5–10 pm). Shift flexible loads such as laundry and dishwashing to later or earlier hours.")
    if status != "Efficient" and values["is_weekend"] == 1:
        actions.append("Weekend use runs higher in this home. Batch cooking and laundry into one run instead of several smaller ones.")
    if status == "Efficient":
        if values["lights"] > 0:
            actions.append(f"Lighting is still using {values['lights']:g} Wh. Switching off unused lights keeps this interval efficient.")
        actions.append("Keep the current usage pattern and appliance settings. Review the estimate again when conditions change.")
    # Remove duplicates while keeping order, and keep the list short.
    seen, unique = set(), []
    for a in actions:
        if a not in seen:
            seen.add(a); unique.append(a)
    return headline, unique[:4]

def input_warnings(values):
    ref = feature_reference()
    out = [f for f in FEATURES if f in ref and not (ref[f]["min"] <= values[f] <= ref[f]["max"])]
    return out


@app.get("/api")
def home(): return {"message": "Intelligent Energy Efficiency API is running successfully!", "version": app.version}
@app.get("/", include_in_schema=False)
def root(): return RedirectResponse("/dashboard/")
@app.get("/health")
def health_check(): return {"status": "healthy"}
@app.get("/config")
def get_config(): return THRESHOLDS
@app.post("/auth/register")
def register(data: RegisterInput, request: Request = None):
    email = data.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]: raise HTTPException(422, "Enter a valid email address.")
    salt = secrets.token_hex(16); digest = password_hash(data.password, salt)
    try:
        with connect_db() as con:
            cur = con.execute("INSERT INTO users(name,email,password_hash,salt,created_at) VALUES(?,?,?,?,?)", (data.name.strip(), email, digest, salt, datetime.now(timezone.utc).isoformat())); uid = cur.lastrowid
    except sqlite3.IntegrityError: raise HTTPException(409, "An account with this email already exists.")
    return {"token": create_session(uid, request.headers.get("user-agent", "") if request else ""), "user": {"id": uid, "name": data.name.strip(), "email": email}}
@app.post("/auth/login")
def login(data: LoginInput, request: Request = None):
    with connect_db() as con: user = con.execute("SELECT * FROM users WHERE email=?", (data.email.strip().lower(),)).fetchone()
    if not user or not hmac.compare_digest(password_hash(data.password, user["salt"]), user["password_hash"]): raise HTTPException(401, "Incorrect email or password.")
    return {"token": create_session(user["id"], request.headers.get("user-agent", "") if request else ""), "user": {"id": user["id"], "name": user["name"], "email": user["email"]}}
@app.get("/auth/me")
def me(authorization: Optional[str] = Header(default=None)):
    user, _ = get_user(authorization); return {"user": {k: user[k] for k in ("id", "name", "email")}}
@app.post("/auth/logout")
def logout(authorization: Optional[str] = Header(default=None)):
    _, digest = get_user(authorization)
    with connect_db() as con:
        con.execute("UPDATE login_activity SET logged_out_at=? WHERE token_hash=?", (datetime.now(timezone.utc).isoformat(), digest))
        con.execute("DELETE FROM sessions WHERE token_hash=?", (digest,))
    return {"message": "Signed out successfully."}

@app.get("/members")
def members(authorization: Optional[str] = Header(default=None)):
    """Member activity for Profile & settings: who is active now, who logged in before, and on which devices."""
    current, _ = get_user(authorization)
    now = datetime.now(timezone.utc); cutoff = now - timedelta(minutes=ACTIVE_WINDOW_MINUTES)
    with connect_db() as con:
        users = con.execute("SELECT id,name,email,created_at FROM users ORDER BY name COLLATE NOCASE").fetchall()
        rows = con.execute("SELECT * FROM login_activity ORDER BY last_seen DESC").fetchall()
    by_user = {}
    for r in rows: by_user.setdefault(r["user_id"], []).append(r)
    result = []; device_counts = {"Phone": 0, "Tablet": 0, "Laptop / Desktop": 0, "Unknown": 0}
    for u in users:
        devices = {}; logins = by_user.get(u["id"], []); last_active = None
        for r in logins:
            seen = datetime.fromisoformat(r["last_seen"]); live = r["logged_out_at"] is None and seen >= cutoff
            key = (r["device_type"], r["device_label"])
            d = devices.setdefault(key, {"type": key[0], "label": key[1], "active": False, "last_seen": r["last_seen"], "logins": 0})
            d["logins"] += 1; d["active"] = d["active"] or live
            if r["last_seen"] > d["last_seen"]: d["last_seen"] = r["last_seen"]
            if last_active is None or r["last_seen"] > last_active: last_active = r["last_seen"]
        device_list = sorted(sorted(devices.values(), key=lambda d: d["last_seen"], reverse=True), key=lambda d: not d["active"])  # active first, then most recent
        is_active = any(d["active"] for d in device_list)
        for d in device_list:
            if d["active"]: device_counts[d["type"]] = device_counts.get(d["type"], 0) + 1
        result.append({"id": u["id"], "name": u["name"], "email": u["email"], "is_you": u["id"] == current["id"], "joined_at": u["created_at"],
                       "status": "active" if is_active else ("previous" if logins else "never"), "login_count": len(logins), "last_active": last_active, "devices": device_list})
    active = sum(m["status"] == "active" for m in result)
    return {"totals": {"total_members": len(result), "active_now": active, "previously_logged_in": sum(m["status"] == "previous" for m in result),
                       "never_logged_in": sum(m["status"] == "never" for m in result), "active_devices": sum(device_counts.values()), "active_devices_by_type": device_counts},
            "active_window_minutes": ACTIVE_WINDOW_MINUTES, "members": result}
@app.get("/summary")
def get_summary():
    df = load_results()
    energy = df["Appliances"].astype(float)
    # Classes and anomalies are derived with the same functions used for live predictions.
    status = energy.map(classify_efficiency)
    anomalies = energy.map(is_anomaly)
    counts = {k: int(status.eq(k).sum()) for k in ("Efficient", "Normal", "High")}
    total_kwh = float((energy / 1000).sum())
    return {"total_energy_kwh": round(total_kwh, 2), "total_co2_kg": round(co2_from_kwh(total_kwh), 2), "efficiency_status": counts, "anomalies": int(anomalies.sum()), "normal_readings": int((~anomalies).sum()), "total_readings": int(len(df)), "thresholds": THRESHOLDS}
@app.get("/latest")
def get_latest_readings(): return load_results().tail(10).to_dict(orient="records")
@app.get("/history")
def get_history(authorization: Optional[str] = Header(default=None)):
    user, _ = get_user(authorization)
    with connect_db() as con: rows = con.execute("SELECT id,predicted_energy_wh,energy_kwh,estimated_co2_kg,efficiency_status,anomaly,recommendation,recommendations_json,created_at FROM prediction_history WHERE user_id=? ORDER BY id DESC LIMIT 100", (user["id"],)).fetchall()
    out = []
    for row in rows:
        item = dict(row)
        try: item["recommendations"] = json.loads(item.pop("recommendations_json") or "[]")
        except ValueError: item["recommendations"] = []
        out.append(item)
    return out
@app.post("/predict")
def predict_energy(data: PredictionInput, request: Request = None):
    authorization = request.headers.get("authorization") if request is not None else None
    values = data.model_dump()
    frame = pd.DataFrame([values], columns=FEATURES)          # exact training column order
    raw_prediction = float(model.predict(frame)[0])
    energy_wh = round(max(0.0, raw_prediction), 2)            # energy cannot be negative
    energy_kwh = energy_wh / 1000
    co2_kg = co2_from_kwh(energy_kwh)
    status = classify_efficiency(energy_wh)                   # classify the value that is displayed
    anomaly = is_anomaly(energy_wh)
    warnings = input_warnings(values)
    recommendation, recommendations = build_recommendations(values, energy_wh, co2_kg, status, anomaly, warnings, raw_prediction)
    result = {"predicted_energy_wh": energy_wh, "energy_kwh": round(energy_kwh, 4), "estimated_co2_kg": round(co2_kg, 4), "efficiency_status": status, "anomaly": anomaly,
              "recommendation": recommendation, "recommendations": recommendations, "raw_model_output_wh": round(raw_prediction, 2),
              "out_of_range_features": warnings, "thresholds": THRESHOLDS}
    if authorization:
        user, _ = get_user(authorization)
        with connect_db() as con: con.execute("INSERT INTO prediction_history(user_id,predicted_energy_wh,energy_kwh,estimated_co2_kg,efficiency_status,anomaly,recommendation,recommendations_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (user["id"], result["predicted_energy_wh"], result["energy_kwh"], result["estimated_co2_kg"], status, int(anomaly), recommendation, json.dumps(recommendations), datetime.now(timezone.utc).isoformat()))
    return result

# Serve the dashboard from the same server so one command runs everything.
app.mount("/dashboard", StaticFiles(directory=BASE_DIR / "dashboard", html=True), name="dashboard")
