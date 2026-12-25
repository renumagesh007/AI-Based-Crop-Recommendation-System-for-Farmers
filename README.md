# AI-Based Smart Agriculture and Crop Recommendation System for Farmers

A full-stack smart agriculture decision-support web application built with **Flask**, **MySQL / SQLAlchemy**, **Bootstrap 5**, **Scikit-learn**, **Chart.js / Plotly**, **ReportLab**, and optional **TensorFlow** leaf disease classification.

---
## Live Demo

🌐 Project Website: https://ai-based-crop-recommendation-system-for-qbn3.onrender.com


## Core Modules Implemented

1. **User Authentication & Role-Based Access**: Registration, secure password hashing (`werkzeug.security`), login/logout, forgot-password token workflow, farmer profile management, and Farmer vs. Admin authorization.
2. **Farmer Dashboard**: Total recommendations, soil health score, weather overview, crop recommendation summary, recent activity timeline, unread alerts, and interactive Chart.js visualizations.
3. **Soil Analysis**: Validates and analyzes Nitrogen (N), Phosphorus (P), Potassium (K), Soil pH, and Soil Type with a 0–100 health score and visual chart.
4. **Weather Analysis**: Integrates OpenWeatherMap API when `OPENWEATHER_API_KEY` is configured; otherwise provides manual entry and clearly labeled sample regional climate presets with automated weather alerts.
5. **AI Crop Recommendation**: Trained `RandomForestClassifier` (22 crops, 2,200 agronomic rows) predicting the top 5 suitable crops with probability rankings and saved history.
6. **Crop Comparison**: Side-by-side comparison of soil types, temperature, rainfall, water needs, growing duration, and indicative cultivation costs using Chart.js and Plotly.
7. **Fertilizer Recommendation**: Transparent rule-based NPK & pH deficiency analyzer with organic/inorganic options, explanations, and agricultural disclaimers.
8. **Crop Disease Detection**: Leaf image upload + live preview + TensorFlow `MobileNetV2` inference (`ml/train_disease_model.py`). Never fabricates predictions when model weights are absent—displays a clear setup guide instead.
9. **Smart Irrigation**: Climate + crop water-need advisory with suggested irrigation intervals and water-saving tips (explicitly advisory-only, no hardware control).
10. **Crop Yield Prediction**: Trained `RandomForestRegressor` predicting tonnes/hectare and total harvest tonnage with statistical estimate disclaimers.
11. **Market Price Information**: Crop selector, min/modal/max price table, and trend line chart (clearly labeled sample mandi data unless connected to a live feed).
12. **Crop Calendar**: Sowing dates, growth stage updates, expected harvest dates, and reminder notifications.
13. **AI Agriculture Assistant & Voice Help**: Bilingual English & Tamil (`தமிழ்`) chatbot using Gemini/OpenAI API when keys are provided, or a clearly identified rule-based FAQ assistant, paired with browser Web Speech API voice input and text-to-speech.
14. **Multilingual UI**: Instant English / Tamil switcher persisted in session and user profile.
15. **Notifications**: Weather alerts, crop calendar reminders, and recommendation updates.
16. **PDF Report Generation**: ReportLab PDF downloads for Soil Analysis, Crop Recommendation, Fertilizer Recommendation, Crop Comparison, and Recommendation History.
17. **Admin Panel**: Manage farmer accounts, crop catalog, datasets & ML model retraining, system statistics, recommendation monitoring, and module toggles.

---

## Project Structure

```text
smart_agriculture_system/
├── app.py                        # Flask entry point
├── config.py                     # Configuration & environment variables
├── requirements.txt
├── .env.example
├── database/
│   ├── schema.sql                # Normalized MySQL DDL (15 tables with PKs/FKs)
│   └── seed_data.py              # Initial crops, sample prices, modules & demo accounts
├── datasets/
│   ├── generate_datasets.py      # Agronomic dataset builder
│   ├── crop_recommendation.csv   # 2,200 rows, 22 crops
│   └── crop_yield.csv            # 2,400 rows multi-crop/region yield dataset
├── ml/
│   ├── train_models.py           # Trains & evaluates Random Forest classifier & regressor
│   ├── train_disease_model.py    # TensorFlow MobileNetV2 transfer-learning script
│   ├── predictor.py              # Model inference & honest disease-weight check
│   └── models/                   # Saved .joblib models & metrics.json
├── app/
│   ├── __init__.py               # Flask app factory
│   ├── extensions.py             # SQLAlchemy, LoginManager, CSRFProtect
│   ├── models.py                 # Normalized ORM models
│   ├── utils.py                  # Decorators, history logging, notifications
│   ├── i18n/translations.py      # English & Tamil translations
│   ├── services/                 # Soil, Weather, Fertilizer, Irrigation, Chatbot, PDF
│   ├── blueprints/               # main, auth, dashboard, agriculture, market_calendar, admin
│   ├── static/                   # CSS, JS (Chart/Plotly/Voice), uploaded leaf images
│   └── templates/                # 19 responsive Bootstrap 5 Jinja templates
└── tests/
    └── test_app.py               # Automated pytest test suite
```

---

## Database Setup (MySQL)

1. Install MySQL Server 8.x (or MariaDB) and ensure the service is running.
2. Create the database and normalized tables using the provided schema:
   ```bash
   mysql -u root -p < database/schema.sql
   ```
3. Copy `.env.example` to `.env` and set your MySQL connection string:
   ```ini
   DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/smart_agriculture_db
   SECRET_KEY=your-strong-secret-key
   ```
   *(If `DATABASE_URL` is left unset, the application automatically uses a local SQLite database `smart_agriculture.db` for immediate offline testing.)*

---

## Local Setup & Run Instructions

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Generate datasets and train ML models**:
   ```powershell
   python datasets/generate_datasets.py
   python ml/train_models.py
   ```
4. **Run the Flask application**:
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

---

## Demo Accounts

- **Farmer**: `farmer@smartagri.local` / `Farmer@123`
- **Admin**: `admin@smartagri.local` / `Admin@123`

---

## Optional Enhancements (API Keys & TensorFlow)

- **Live Weather**: Add `OPENWEATHER_API_KEY` to `.env`.
- **Live AI Chatbot**: Add `GEMINI_API_KEY` or `OPENAI_API_KEY` to `.env`.
- **Leaf Disease Vision Model**:
  1. `pip install tensorflow==2.18.0`
  2. Place labeled `train/` and `val/` folders in `datasets/plant_disease/`
  3. Run `python ml/train_disease_model.py --data_dir datasets/plant_disease --epochs 10`

---

## Running Tests

```powershell
pytest -v
```
