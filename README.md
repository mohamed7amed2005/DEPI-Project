# DiabetesAI - Backend Architecture & Model Integration

DiabetesAI is a graduation-quality AI web application built to predict diabetes risk using a pre-trained CatBoost machine learning model and provide personalized metabolic, caloric, dietary, and lifestyle recommendations.

---

## 1. Directory Structure

The backend follows a modular, micro-service-oriented factory pattern to maximize separation of concerns:
```
c:\Users\moham\Downloads\task\archive/
├── app/
│   ├── __init__.py         # Flask App Factory (CORS, DB, and blueprint registers)
│   ├── config.py           # Configuration management (instance path, DB configs, API keys)
│   ├── database/
│   │   ├── db.py           # SQLAlchemy db initializer
│   │   └── models.py       # SQLite database model schemas
│   ├── ml/
│   │   ├── catboost_model.pkl   # Serialized CatBoost classifier
│   │   ├── scaler.pkl           # Serialized RobustScaler
│   │   └── feature_columns.json # Feature execution ordering metadata
│   ├── routes/
│   │   ├── __init__.py
│   │   └── api.py          # Unified REST endpoints
│   ├── services/
│   │   ├── prediction_service.py # Inference pipeline wrapper (mapping, scaling, prediction)
│   │   ├── calorie_service.py    # BMI, Mifflin-St Jeor TDEE, & Calorie targets calculation
│   │   ├── recommendation_service.py # Expert rule-based diet/lifestyle/exercise engine
│   │   ├── chatbot_service.py    # AgentRouter AI medical coach wrapper (with offline fallback)
│   │   └── report_service.py     # ReportLab PDF report compiler
│   └── utils/
│       └── feature_mapper.py     # Maps raw front-end variables to ML features vector
│
├── static/                 # Styles, scripts, and media resources
├── templates/              # HTML layout templates
├── tests/
│   └── test_backend.py     # Comprehensive automated test suite
├── run.py                  # Dev server entrypoint
├── requirements.txt        # Backend dependencies manifest
├── .env.example            # Environment variables blueprint
└── README.md               # Backend documentation
```

---

## 2. API Endpoints Documentation

All endpoints receive and return JSON (with the exception of `/api/report` which returns a binary PDF stream) and are prefix-grouped under `/api`.

### 1. Health Status check
* **Route**: `/api/health`
* **Method**: `GET`
* **Response**:
  ```json
  {
    "status": "healthy",
    "message": "DiabetesAI Clinical Backend service is running."
  }
  ```

### 2. Predict Risk & Get Clinical Advice
* **Route**: `/api/predict`
* **Method**: `POST`
* **Request Payload**:
  ```json
  {
    "session_id": "optional-uuid-string",
    "answers": {
      "age": 45,
      "gender": "Male",
      "weight": 85.0,
      "height": 175.0,
      "physical_activity_minutes_per_week": 150,
      "diet_score": 6.5,
      "hba1c": 5.8,
      "glucose_fasting": 110,
      "systolic_bp": 135,
      "diastolic_bp": 85,
      ...
    }
  }
  ```
* **Response**:
  ```json
  {
    "status": "success",
    "session_id": "test-session-api",
    "prediction": 1,
    "probability": 0.725,
    "risk_group": "High",
    "biometrics": {
      "bmi": 27.76,
      "bmi_category": "Overweight",
      "healthy_weight_range": { "min_kg": 56.7, "max_kg": 76.3 },
      "bmr": 1780.0,
      "maintenance_calories": 2759.0,
      "recommended_calories": 2259.0
    },
    "recommendations": {
      "diet": [...],
      "exercise": [...],
      "lifestyle": [...]
    }
  }
  ```

### 3. Fetch Prediction History
* **Route**: `/api/history`
* **Method**: `GET`
* **Parameters**: `?session_id=<uuid>`
* **Response**:
  ```json
  {
    "count": 1,
    "history": [
      {
        "id": 1,
        "session_id": "test-session-api",
        "age": 45,
        "gender": "Male",
        "bmi": 27.76,
        "bmi_category": "Overweight",
        "maintenance_calories": 2759.0,
        "recommended_calories": 2259.0,
        "prediction": 1,
        "probability": 0.725,
        "risk_group": "High",
        "created_at": "2026-07-03T00:30:15+00:00"
      }
    ]
  }
  ```

### 4. Talk with AI Medical Assistant
* **Route**: `/api/chat`
* **Method**: `POST`
* **Request Payload**:
  ```json
  {
    "message": "What is the normal fasting blood glucose range?",
    "history": [
      {"role": "user", "content": "Hi"},
      {"role": "assistant", "content": "Hello! How can I assist you today?"}
    ]
  }
  ```
* **Response**:
  ```json
  {
    "answer": "Fasting blood glucose levels are classified as: \n- Normal: < 100 mg/dL...\n\n*Disclaimer: Always consult your physician.*"
  }
  ```

### 5. Download Assessment PDF Report
* **Route**: `/api/report`
* **Method**: `GET`
* **Parameters**: `?id=<record_database_id>`
* **Response**: Downloads a printable `application/pdf` containing structured assessment summary tables and clinical disclaimers.

---

## 3. Database Schema

Uses a local serverless **SQLite** engine. The database file is placed inside the `instance/` folder for clean environment organization.

### Table: `prediction_history`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | Integer | Primary Key | Assessment ID |
| `session_id` | String(100) | Index | User session reference (for anonymous tracking) |
| `age` | Integer | Not Null | Age in years |
| `gender` | String(20) | Not Null | Male or Female |
| `height` | Float | Not Null | Height in centimeters |
| `weight` | Float | Not Null | Weight in kilograms |
| `bmi` | Float | Not Null | Calculated Body Mass Index |
| `bmi_category` | String(50) | Not Null | Clinical category of weight |
| `physical_activity_minutes` | Float | Not Null | Activity minutes per week |
| `maintenance_calories` | Float | Not Null | Daily energy intake target (TDEE) |
| `recommended_calories` | Float | Not Null | Target calorie ceiling (with deficit if overweight) |
| `hba1c` | Float | Nullable | HbA1c blood marker % |
| `glucose_fasting` | Float | Nullable | Fasting blood glucose mg/dL |
| `systolic_bp` | Float | Nullable | Systolic blood pressure mmHg |
| `diastolic_bp` | Float | Nullable | Diastolic blood pressure mmHg |
| `prediction` | Integer | Not Null | CatBoost predicted label (0 or 1) |
| `probability` | Float | Not Null | CatBoost predicted probability (0.0 to 1.0) |
| `risk_group` | String(20) | Not Null | Risk classification (High/Low) |
| `created_at` | DateTime | Not Null (Default UTC) | Submission timestamp |

---

## 4. Run Locally

Ensure you have Python installed, then execute:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the automated verification tests
python -m unittest tests/test_backend.py

# 3. Start the Flask application server
python run.py
```
The application will boot up at `http://127.0.0.1:5000/`.
The database file `instance/diabetes_ai.db` will be initialized automatically on the first execution.
