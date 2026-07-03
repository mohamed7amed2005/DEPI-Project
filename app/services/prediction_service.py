import os
import joblib
import pandas as pd
from app.utils.feature_mapper import map_raw_answers_to_features

# Paths to serialized artifacts
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, 'ml', 'catboost_model.pkl')
SCALER_PATH = os.path.join(BASE_DIR, 'ml', 'scaler.pkl')

# Load the model and scaler on app startup
MODEL = joblib.load(MODEL_PATH)
SCALER = joblib.load(SCALER_PATH)

# Ordered list of continuous features requiring robust scaling
CONTINUOUS_COLS = [
    'age',
    'alcohol_consumption_per_week',
    'physical_activity_minutes_per_week',
    'diet_score',
    'sleep_hours_per_day',
    'screen_time_hours_per_day',
    'bmi',
    'waist_to_hip_ratio',
    'systolic_bp',
    'diastolic_bp',
    'heart_rate',
    'cholesterol_total',
    'hdl_cholesterol',
    'ldl_cholesterol',
    'triglycerides',
    'glucose_fasting',
    'glucose_postprandial',
    'insulin_level',
    'hba1c'
]

def run_prediction_pipeline(answers: dict) -> dict:
    """
    Accepts raw JSON questionnaire answers, formats features,
    scales numerical columns using the RobustScaler, and feeds
    the vector into the CatBoost classifier.
    """
    # 1. Build ordered feature DataFrame
    df = map_raw_answers_to_features(answers)
    
    # 2. Apply RobustScaler to continuous columns
    df_scaled = df.copy()
    df_scaled[CONTINUOUS_COLS] = SCALER.transform(df[CONTINUOUS_COLS])
    
    # 3. Predict class and probability
    pred = int(MODEL.predict(df_scaled)[0])
    proba = MODEL.predict_proba(df_scaled)[0]
    prob_diabetes = float(proba[1])
    
    return {
        'prediction': pred,
        'probability': prob_diabetes,
        'risk_group': 'High' if pred == 1 or prob_diabetes >= 0.5 else 'Low'
    }
