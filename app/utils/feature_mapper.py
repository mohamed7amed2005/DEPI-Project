import os
import json
import pandas as pd

# Path to feature columns mapping metadata
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEAT_COLS_PATH = os.path.join(BASE_DIR, 'ml', 'feature_columns.json')

with open(FEAT_COLS_PATH, 'r') as f:
    FEATURE_COLUMNS = json.load(f)

INCOME_MAP = {
    'Low': 0,
    'Lower-Middle': 1,
    'Middle': 2,
    'Upper-Middle': 3,
    'High': 4
}

def map_raw_answers_to_features(answers: dict) -> pd.DataFrame:
    """
    Transforms raw JSON inputs into a 1-row DataFrame containing the 35 model features
    in the exact order used during training.
    """
    row = {col: 0.0 for col in FEATURE_COLUMNS}

    # 1. Numeric and mapped ordinal/binary variables
    row['age'] = float(answers.get('age', 45))
    gender = answers.get('gender', 'Female')
    row['gender'] = 1.0 if gender == 'Male' else 0.0

    income = answers.get('income_level', 'Middle')
    row['income_level'] = float(INCOME_MAP.get(income, 2))

    row['alcohol_consumption_per_week'] = float(answers.get('alcohol_consumption_per_week', 0))
    row['physical_activity_minutes_per_week'] = float(answers.get('physical_activity_minutes_per_week', 150))
    row['diet_score'] = float(answers.get('diet_score', 5.0))
    row['sleep_hours_per_day'] = float(answers.get('sleep_hours_per_day', 7.0))
    row['screen_time_hours_per_day'] = float(answers.get('screen_time_hours_per_day', 4.0))

    # Binary flags (supporting yes/no, True/False, or 1/0 from UI)
    row['family_history_diabetes'] = 1.0 if answers.get('family_history_diabetes') in [True, 'Yes', '1', 1] else 0.0
    row['hypertension_history'] = 1.0 if answers.get('hypertension_history') in [True, 'Yes', '1', 1] else 0.0
    row['cardiovascular_history'] = 1.0 if answers.get('cardiovascular_history') in [True, 'Yes', '1', 1] else 0.0

    row['bmi'] = float(answers.get('bmi', 25.0))
    row['waist_to_hip_ratio'] = float(answers.get('waist_to_hip_ratio', 0.85))
    row['systolic_bp'] = float(answers.get('systolic_bp', 120))
    row['diastolic_bp'] = float(answers.get('diastolic_bp', 80))
    row['heart_rate'] = float(answers.get('heart_rate', 70))
    
    row['cholesterol_total'] = float(answers.get('cholesterol_total', 200))
    row['hdl_cholesterol'] = float(answers.get('hdl_cholesterol', 50))
    row['ldl_cholesterol'] = float(answers.get('ldl_cholesterol', 100))
    row['triglycerides'] = float(answers.get('triglycerides', 150))
    
    row['glucose_fasting'] = float(answers.get('glucose_fasting', 100))
    row['glucose_postprandial'] = float(answers.get('glucose_postprandial', 140))
    row['insulin_level'] = float(answers.get('insulin_level', 15.0))
    row['hba1c'] = float(answers.get('hba1c', 5.5))

    # 2. One-hot encoded categorical variables (reference groups dropped)
    
    # Ethnicity reference: Asian
    ethnicity = answers.get('ethnicity', 'Asian')
    if ethnicity == 'Black':
        row['ethnicity_Black'] = 1.0
    elif ethnicity == 'Hispanic':
        row['ethnicity_Hispanic'] = 1.0
    elif ethnicity == 'White':
        row['ethnicity_White'] = 1.0

    # Education reference: Graduate
    education = answers.get('education_level', 'Graduate')
    if education == 'Highschool':
        row['education_level_Highschool'] = 1.0
    elif education == 'No formal':
        row['education_level_No formal'] = 1.0
    elif education == 'Postgraduate':
        row['education_level_Postgraduate'] = 1.0

    # Employment reference: Employed
    employment = answers.get('employment_status', 'Employed')
    if employment == 'Retired':
        row['employment_status_Retired'] = 1.0
    elif employment == 'Student':
        row['employment_status_Student'] = 1.0
    elif employment == 'Unemployed':
        row['employment_status_Unemployed'] = 1.0

    # Smoking reference: Current
    smoking = answers.get('smoking_status', 'Current')
    if smoking == 'Former':
        row['smoking_status_Former'] = 1.0
    elif smoking == 'Never':
        row['smoking_status_Never'] = 1.0

    # Convert to pandas DataFrame, matching exact ordered list of features
    df = pd.DataFrame([row])
    df = df[FEATURE_COLUMNS]
    
    for col in FEATURE_COLUMNS:
        df[col] = df[col].astype('float64')

    return df
