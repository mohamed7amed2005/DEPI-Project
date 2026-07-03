import requests
import json
from flask import current_app
from app.services.recommendation_service import generate_recommendations

def generate_ai_recommendations(patient_data: dict, risk_outcome: dict, lang: str = 'en') -> dict:
    """
    Calls the configured AI model to generate highly customized, structured
    diet, exercise, and lifestyle recommendations based on the patient's biometrics,
    clinical blood markers, and CatBoost risk classification.
    
    If the AI API call fails or takes too long, it gracefully falls back
    to the rule-based clinical recommendation engine.
    """
    # Fallback default recommendations
    fallback_recs = generate_recommendations(
        bmi=patient_data.get('bmi', 25.0),
        prediction=risk_outcome.get('prediction', 0),
        diet_score=float(patient_data.get('diet_score', 5.0)),
        activity_mins=float(patient_data.get('physical_activity_minutes', 150.0)),
        smoking_status=patient_data.get('smoking_status', 'Never')
    )

    api_key = current_app.config.get('CHAT_API_KEY')
    url = current_app.config.get('CHAT_URL')
    model = current_app.config.get('CHAT_MODEL', 'gpt-5.5')

    # If no key configured, immediately return fallback
    if not api_key:
        return fallback_recs

    lang_instr = (
        "CRITICAL RULE: You MUST return all text values inside the diet, exercise, and lifestyle arrays in the ARABIC language. Do not output English recommendations."
        if lang == 'ar' else
        "All text values inside the diet, exercise, and lifestyle arrays must be in the ENGLISH language."
    )

    # Prompt instructing the AI to act as a clinical endocrinologist and return structured JSON
    prompt = (
        "You are an expert clinical endocrinologist and sports nutritionist.\n"
        "Analyze the following patient profile and generate a highly personalized, "
        "evidence-based medical wellness plan containing specific diet, exercise, and lifestyle recommendations.\n\n"
        
        "PATIENT BIOMETRICS & LABORATORY RESULTS:\n"
        f"- Age: {patient_data.get('age')} years\n"
        f"- Gender: {patient_data.get('gender')}\n"
        f"- Height: {patient_data.get('height')} cm\n"
        f"- Weight: {patient_data.get('weight')} kg\n"
        f"- BMI: {patient_data.get('bmi'):.2f} ({patient_data.get('bmi_category')})\n"
        f"- Fasting Blood Glucose: {patient_data.get('glucose_fasting')} mg/dL\n"
        f"- 2-Hour Postprandial Glucose: {patient_data.get('glucose_postprandial')} mg/dL\n"
        f"- HbA1c: {patient_data.get('hba1c')} %\n"
        f"- Insulin Level: {patient_data.get('insulin_level')} uIU/mL\n"
        f"- Blood Pressure: {patient_data.get('systolic_bp')}/{patient_data.get('diastolic_bp')} mmHg\n"
        f"- Total Cholesterol: {patient_data.get('cholesterol_total')} mg/dL\n"
        f"- HDL: {patient_data.get('hdl_cholesterol')} | LDL: {patient_data.get('ldl_cholesterol')} | Triglycerides: {patient_data.get('triglycerides')} mg/dL\n"
        f"- Weekly Physical Activity: {patient_data.get('physical_activity_minutes')} minutes\n"
        f"- Smoking Status: {patient_data.get('smoking_status')}\n"
        f"- Alcohol Intake/Week: {patient_data.get('alcohol_consumption_per_week')} drinks\n"
        f"- Sleep Duration: {patient_data.get('sleep_hours_per_day')} hours/day\n"
        f"- Diet Quality Score (1-10): {patient_data.get('diet_score')}\n\n"
        
        "AI RISK CLASSIFICATION OUTCOME:\n"
        f"- Diabetes Classification: {risk_outcome.get('risk_group')} (Risk Probability: {risk_outcome.get('probability') * 100:.1f}%)\n\n"
        
        "OUTPUT FORMAT RULE:\n"
        f"{lang_instr}\n"
        "You MUST return ONLY a raw JSON block with the following exact keys and no extra text or markdown formatting. "
        "All recommendations must be specific, medically accurate, and tailored to their laboratory values:\n"
        "{\n"
        '  "diet": ["3 to 4 specific nutrition points"],\n'
        '  "exercise": ["3 to 4 specific activity guidelines"],\n'
        '  "lifestyle": ["3 to 4 specific daily habits"]\n'
        "}"
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Originator": "codex_cli_rs",
        "User-Agent": "codex_cli_rs",
        "HTTP-Referer": "http://127.0.0.1:5000",
        "X-Title": "Diabetes AI Assistant"
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a precise medical API that outputs structured JSON recommendations."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            res_content = response.json()["choices"][0]["message"]["content"].strip()
            
            # Clean possible markdown wrap (```json ... ```)
            if res_content.startswith("```"):
                lines = res_content.splitlines()
                if lines[0].startswith("```json") or lines[0].startswith("```"):
                    lines = lines[1:-1]
                res_content = "\n".join(lines).strip()
                
            parsed = json.loads(res_content)
            
            # Verify keys are present
            if all(k in parsed for k in ("diet", "exercise", "lifestyle")):
                return {
                    "diet": list(parsed["diet"]),
                    "exercise": list(parsed["exercise"]),
                    "lifestyle": list(parsed["lifestyle"])
                }
                
        # Log error in case of API issue or parsing issue
        import logging
        logging.getLogger('flask.app').warning(
            f"AI Recommendation API failed (Status {response.status_code}). Using rule-based fallback."
        )
    except Exception as e:
        import logging
        logging.getLogger('flask.app').warning(f"AI Recommendation exception: {str(e)}. Using rule-based fallback.")
        
    return fallback_recs
