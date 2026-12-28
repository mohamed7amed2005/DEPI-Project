import base64
from datetime import datetime
import io
import json
import os
import pickle
import re

import numpy as np
import pandas as pd
import requests
from catboost import CatBoostClassifier, Pool
from flask import Flask, Response, jsonify, render_template, request, send_file, stream_with_context

app = Flask(__name__)

# ---------------------------------------------------------
# 1. LOAD TRAINED MODEL & SCALER
# ---------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "diabetes_model.cbm")
SCALER_PATH = os.path.join(BASE_DIR, "scaler.pkl")

model = CatBoostClassifier()
model.load_model(MODEL_PATH)

try:
    import joblib
    scaler = joblib.load(SCALER_PATH)
except Exception:
    with open(SCALER_PATH, "rb") as f:
        scaler = pickle.load(f)

MODEL_FEATURES = list(model.feature_names_)
CAT_INDICES = set(model.get_cat_feature_indices())

_rapid_ocr_engine = None


def get_rapid_ocr():
    """Lazily initializes RapidOCR engine for offline lab report text extraction."""
    global _rapid_ocr_engine
    if _rapid_ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _rapid_ocr_engine = RapidOCR()
    return _rapid_ocr_engine


# ---------------------------------------------------------
# 2. VALIDATION RULES & HUMAN-READABLE LABELS
# ---------------------------------------------------------
NUMERIC_RULES = {
    "age": (18, 100, int),
    "alcohol_consumption_per_week": (0, 30, int),
    "physical_activity_minutes_per_week": (0, 1000, int),
    "diet_score": (0.0, 10.0, float),
    "sleep_hours_per_day": (3.0, 12.0, float),
    "screen_time_hours_per_day": (0.0, 18.0, float),
    "bmi": (15.0, 45.0, float),
    "waist_to_hip_ratio": (0.6, 1.3, float),
    "systolic_bp": (70, 240, int),
    "diastolic_bp": (40, 140, int),
    "heart_rate": (35, 180, int),
    "cholesterol_total": (80, 450, float),
    "hdl_cholesterol": (10, 150, float),
    "ldl_cholesterol": (20, 350, float),
    "triglycerides": (30, 500, float),
    "glucose_fasting": (50, 400, float),
    "glucose_postprandial": (60, 500, float),
    "insulin_level": (1.0, 100.0, float),
    "hba1c": (3.5, 16.0, float),
}

BINARY_FIELDS = [
    "family_history_diabetes",
    "hypertension_history",
    "cardiovascular_history",
]

CATEGORICAL_ALLOWED = {
    "gender": ["Female", "Male"],
    "ethnicity": ["White", "Hispanic", "Black", "Asian"],
    "education_level": ["No formal", "Highschool", "Graduate", "Postgraduate"],
    "income_level": ["Low", "Lower-Middle", "Middle", "Upper-Middle", "High"],
    "employment_status": ["Employed", "Unemployed", "Retired", "Student"],
    "smoking_status": ["Never", "Former", "Current"],
}

ORDINAL_MAPS = {
    "gender": {"Female": 0, "Male": 1},
    "education_level": {"No formal": 0, "Highschool": 1, "Graduate": 2, "Postgraduate": 3},
    "income_level": {"Low": 0, "Lower-Middle": 1, "Middle": 2, "Upper-Middle": 3, "High": 4},
    "smoking_status": {"Never": 0, "Former": 1, "Current": 2},
    "employment_status": {"Unemployed": 0, "Student": 1, "Retired": 2, "Employed": 3},
    "ethnicity": {"Asian": 0, "Black": 1, "Hispanic": 2, "White": 3},
}

FEATURE_LABELS = {
    "age": "Age",
    "gender": "Gender",
    "ethnicity": "Ethnicity",
    "education_level": "Education Level",
    "income_level": "Income Level",
    "employment_status": "Employment Status",
    "smoking_status": "Smoking Status",
    "alcohol_consumption_per_week": "Alcohol Consumption",
    "physical_activity_minutes_per_week": "Physical Activity",
    "diet_score": "Diet Quality Score",
    "sleep_hours_per_day": "Daily Sleep",
    "screen_time_hours_per_day": "Daily Screen Time",
    "family_history_diabetes": "Family History of Diabetes",
    "hypertension_history": "History of Hypertension",
    "cardiovascular_history": "Cardiovascular Disease History",
    "bmi": "Body Mass Index (BMI)",
    "waist_to_hip_ratio": "Waist-to-Hip Ratio",
    "systolic_bp": "Systolic Blood Pressure",
    "diastolic_bp": "Diastolic Blood Pressure",
    "heart_rate": "Resting Heart Rate",
    "cholesterol_total": "Total Cholesterol",
    "hdl_cholesterol": "HDL Cholesterol",
    "ldl_cholesterol": "LDL Cholesterol",
    "triglycerides": "Triglycerides",
    "glucose_fasting": "Fasting Glucose",
    "glucose_postprandial": "Postprandial Glucose",
    "insulin_level": "Serum Insulin",
    "hba1c": "Glycated Hemoglobin (HbA1c)",
}

FEATURE_UNITS = {
    "age": "yrs",
    "alcohol_consumption_per_week": "drinks/wk",
    "physical_activity_minutes_per_week": "min/wk",
    "diet_score": "/ 10",
    "sleep_hours_per_day": "hrs/day",
    "screen_time_hours_per_day": "hrs/day",
    "bmi": "kg/m2",
    "systolic_bp": "mmHg",
    "diastolic_bp": "mmHg",
    "heart_rate": "bpm",
    "cholesterol_total": "mg/dL",
    "hdl_cholesterol": "mg/dL",
    "ldl_cholesterol": "mg/dL",
    "triglycerides": "mg/dL",
    "glucose_fasting": "mg/dL",
    "glucose_postprandial": "mg/dL",
    "insulin_level": "uU/mL",
    "hba1c": "%",
}


def format_feature_value(key: str, val) -> str:
    if key in BINARY_FIELDS:
        return "Yes (1)" if int(val) == 1 else "No (0)"
    if isinstance(val, float) and val.is_integer() and key in (
        "cholesterol_total", "hdl_cholesterol", "ldl_cholesterol",
        "triglycerides", "glucose_fasting", "glucose_postprandial"
    ):
        val = int(val)
    unit = FEATURE_UNITS.get(key)
    return f"{val} {unit}" if unit else str(val)


def validate_features(raw: dict):
    clean = {}

    for col, (lo, hi, typ) in NUMERIC_RULES.items():
        if col not in raw or raw[col] in (None, ""):
            return None, f"Missing required field: {col}"
        try:
            val = float(raw[col])
            if typ is int:
                if not val.is_integer():
                    return None, f"{col} must be an integer."
                val = int(val)
        except (ValueError, TypeError):
            return None, f"Invalid number for {col}."
        if val < lo or val > hi:
            return None, f"{col} must be between {lo} and {hi}."
        clean[col] = val

    for col in BINARY_FIELDS:
        if col not in raw or str(raw[col]) not in ("0", "1"):
            return None, f"{col} must be 0 or 1."
        clean[col] = int(raw[col])

    for col, allowed in CATEGORICAL_ALLOWED.items():
        val = str(raw.get(col, "")).strip()
        if val not in allowed:
            return None, f"Invalid value for {col}. Allowed: {allowed}"
        clean[col] = val

    # Cross-field clinical checks
    if clean["systolic_bp"] <= clean["diastolic_bp"]:
        return None, "Systolic BP must be greater than Diastolic BP."
    if (clean["hdl_cholesterol"] + clean["ldl_cholesterol"]) > clean["cholesterol_total"]:
        return None, "Total cholesterol cannot be less than HDL + LDL."

    return clean, None


def prepare_model_dataframe(clean: dict) -> pd.DataFrame:
    """Aligns form input to the exact feature names & encoding saved in diabetes_model.cbm & scaler.pkl."""
    row = {}

    for idx, feat in enumerate(MODEL_FEATURES):
        # 1. Direct numeric/binary match
        if feat in clean and feat not in CATEGORICAL_ALLOWED:
            row[feat] = clean[feat]
            continue

        # 2. Direct categorical match
        if feat in CATEGORICAL_ALLOWED:
            if idx in CAT_INDICES:
                row[feat] = str(clean[feat])
            else:
                row[feat] = ORDINAL_MAPS[feat][clean[feat]]
            continue

        # 3. One-hot encoded columns (e.g., ethnicity_White, smoking_status_Current)
        matched_ohe = False
        for base_col in CATEGORICAL_ALLOWED:
            prefix = f"{base_col}_"
            if feat.startswith(prefix):
                category_name = feat[len(prefix):]
                row[feat] = 1 if clean[base_col] == category_name else 0
                matched_ohe = True
                break
        if matched_ohe:
            continue

        # Fallback for any unrecognized engineered column
        row[feat] = 0

    df = pd.DataFrame([row], columns=MODEL_FEATURES)

    # Apply scaler strictly to the columns it was fitted on
    scaler_cols = getattr(scaler, "feature_names_in_", None)
    if scaler_cols is not None:
        scaler_cols = list(scaler_cols)
        df[scaler_cols] = scaler.transform(df[scaler_cols])
    else:
        n_expected = getattr(scaler, "n_features_in_", None)
        num_cols = [c for i, c in enumerate(MODEL_FEATURES) if i not in CAT_INDICES]
        if n_expected == df.shape[1] and not CAT_INDICES:
            df[MODEL_FEATURES] = scaler.transform(df[MODEL_FEATURES])
        elif n_expected == len(num_cols):
            df[num_cols] = scaler.transform(df[num_cols])

    return df


def compute_top_shap_factors(df: pd.DataFrame, clean: dict, top_k: int = 5) -> list:
    """Computes native CatBoost SHAP values and aggregates one-hot columns back to the 28 user features."""
    pool = Pool(df, cat_features=list(CAT_INDICES)) if CAT_INDICES else Pool(df)
    shap_matrix = model.get_feature_importance(pool, type="ShapValues")
    # Last column is expected base value; first N columns match MODEL_FEATURES
    feature_shaps = shap_matrix[0][:-1]

    aggregated = {}
    for feat_name, shap_val in zip(MODEL_FEATURES, feature_shaps):
        parent_key = feat_name
        for base_col in CATEGORICAL_ALLOWED:
            if feat_name.startswith(f"{base_col}_"):
                parent_key = base_col
                break
        aggregated[parent_key] = aggregated.get(parent_key, 0.0) + float(shap_val)

    ranked = sorted(aggregated.items(), key=lambda kv: abs(kv[1]), reverse=True)[:top_k]
    top_factors = []
    for key, impact in ranked:
        raw_val = clean.get(key, "")
        top_factors.append({
            "feature": key,
            "label": FEATURE_LABELS.get(key, key),
            "value": format_feature_value(key, raw_val),
            "impact": round(float(impact), 4),
            "direction": "increases_risk" if impact >= 0 else "reduces_risk",
        })
    return top_factors


# ---------------------------------------------------------
# 3. LLM & OCR HELPERS (LOCAL OLLAMA + CLOUD APIS)
# ---------------------------------------------------------
def is_local_model_text_only(endpoint: str, model_name: str) -> bool:
    """Checks Ollama /api/show metadata to detect if a local model lacks vision support."""
    try:
        resp = requests.post(
            f"{endpoint.rstrip('/')}/api/show",
            json={"name": model_name},
            timeout=4,
        )
        if not resp.ok:
            return False
        info = resp.json()
        caps = info.get("capabilities")
        if isinstance(caps, list) and len(caps) > 0:
            return "vision" not in [str(c).lower() for c in caps]
        if "projector_info" in info:
            return False
        model_info = info.get("model_info")
        if isinstance(model_info, dict) and model_info:
            has_vision_key = any("vision" in str(k).lower() or "mmproj" in str(k).lower() for k in model_info.keys())
            return not has_vision_key
    except Exception:
        pass
    return False


def extract_ocr_text_from_images(raw_images: list) -> str:
    """Runs offline RapidOCR over uploaded image bytes and returns combined extracted text."""
    from PIL import Image, ImageOps

    ocr = get_rapid_ocr()
    extracted_blocks = []
    for idx, img_bytes in enumerate(raw_images, start=1):
        ocr_input = img_bytes
        try:
            with Image.open(io.BytesIO(img_bytes)) as pil_img:
                pil_rgb = pil_img.convert("RGB")
                w, h = pil_rgb.size
                # Pad narrow single-line crops so RapidOCR text detection preserves every character cleanly
                if h < 240 or (w / max(h, 1)) > 3.5:
                    pad_y = max(80, h)
                    padded = ImageOps.expand(pil_rgb, border=(40, pad_y, 40, pad_y), fill=(255, 255, 255))
                    buf = io.BytesIO()
                    padded.save(buf, format="PNG")
                    ocr_input = buf.getvalue()
        except Exception:
            ocr_input = img_bytes

        result, _ = ocr(ocr_input)
        if result:
            lines = [str(item[1]).strip() for item in result if len(item) >= 2 and str(item[1]).strip()]
            if lines:
                extracted_blocks.append(f"[Image {idx} OCR Text]\n" + "\n".join(lines))
    return "\n\n".join(extracted_blocks)


def call_llm(engine: dict, prompt: str, images_b64=None) -> str:
    mode = engine.get("mode", "local")
    images_b64 = images_b64 or []

    if mode == "local":
        endpoint = (engine.get("endpoint") or "http://localhost:11434").rstrip("/")
        model_name = engine.get("model")
        if not model_name:
            raise ValueError("No local model selected.")

        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "10m",
        }
        if images_b64:
            payload["images"] = [img["data"] for img in images_b64]

        resp = requests.post(f"{endpoint}/api/generate", json=payload, timeout=(15, 600))
        resp.raise_for_status()
        return resp.json().get("response", "").strip()

    # Cloud API mode
    provider = engine.get("provider", "gemini")
    api_key = (engine.get("api_key") or "").strip()
    if not api_key:
        raise ValueError("API key is required.")

    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        parts = [{"text": prompt}]
        for img in images_b64:
            parts.append({
                "inline_data": {
                    "mime_type": img["mime"],
                    "data": img["data"],
                }
            })
        resp = requests.post(url, json={"contents": [{"parts": parts}]}, timeout=90)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    # OpenAI-compatible providers (openai, groq, openrouter)
    provider_cfg = {
        "openai": ("https://api.openai.com/v1/chat/completions", "gpt-4o-mini"),
        "groq": (
            "https://api.groq.com/openai/v1/chat/completions",
            "meta-llama/llama-4-scout-17b-16e-instruct" if images_b64 else "llama-3.3-70b-versatile",
        ),
        "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "google/gemini-2.0-flash-001"),
    }
    if provider not in provider_cfg:
        raise ValueError(f"Unsupported provider: {provider}")

    url, model_id = provider_cfg[provider]
    if images_b64:
        content = [{"type": "text", "text": prompt}]
        for img in images_b64:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{img['mime']};base64,{img['data']}"},
            })
    else:
        content = prompt

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(
        url,
        headers=headers,
        json={"model": model_id, "messages": [{"role": "user", "content": content}]},
        timeout=90,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def stream_ollama_events(engine: dict, prompt: str):
    """Streams live thinking tokens and report tokens as NDJSON lines from Ollama."""
    endpoint = (engine.get("endpoint") or "http://localhost:11434").rstrip("/")
    model_name = engine.get("model")
    if not model_name:
        yield json.dumps({"type": "error", "text": "No local model selected."}) + "\n"
        return

    yield json.dumps({"type": "status", "text": f"Loading {model_name} and starting generation..."}) + "\n"

    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": True,
        "keep_alive": "10m",
    }
    if engine.get("fast_mode"):
        payload["think"] = False

    def open_stream(req_payload):
        return requests.post(
            f"{endpoint}/api/generate",
            json=req_payload,
            stream=True,
            timeout=(15, 600),
        )

    resp = open_stream(payload)
    # Fallback if a specific model does not support the `think` flag
    if resp.status_code == 400 and "think" in payload:
        resp.close()
        payload.pop("think", None)
        resp = open_stream(payload)

    resp.raise_for_status()

    in_think_tag = False
    with resp:
        for raw_line in resp.iter_lines(chunk_size=1, decode_unicode=True):
            if not raw_line:
                continue
            chunk = json.loads(raw_line)
            if chunk.get("error"):
                yield json.dumps({"type": "error", "text": str(chunk["error"])}) + "\n"
                return

            # 1. Native Ollama thinking field (used by gemma4, qwen3, deepseek-r1, etc.)
            thinking_piece = chunk.get("thinking")
            if thinking_piece:
                yield json.dumps({"type": "thinking", "text": thinking_piece}) + "\n"

            # 2. Main response field (also handles inline <think>...</think> tags if emitted)
            text_piece = chunk.get("response")
            if text_piece:
                if "<think>" in text_piece:
                    before, after = text_piece.split("<think>", 1)
                    if before:
                        yield json.dumps({"type": "report", "text": before}) + "\n"
                    in_think_tag = True
                    text_piece = after

                if "</think>" in text_piece:
                    before, after = text_piece.split("</think>", 1)
                    if before:
                        yield json.dumps({"type": "thinking", "text": before}) + "\n"
                    in_think_tag = False
                    text_piece = after

                if text_piece:
                    event_type = "thinking" if in_think_tag else "report"
                    yield json.dumps({"type": event_type, "text": text_piece}) + "\n"

            if chunk.get("done"):
                break

    yield json.dumps({"type": "done"}) + "\n"


def parse_extracted_json(raw_text: str, valid_keys: list):
    """Parses and filters valid clinical keys from LLM JSON output."""
    cleaned_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)
    match = re.search(r"\{.*\}", cleaned_text, re.DOTALL)
    if not match:
        return None
    parsed = json.loads(match.group(0))
    if not isinstance(parsed, dict):
        return None
    filtered = {}
    for k, v in parsed.items():
        if k in valid_keys and v not in (None, ""):
            filtered[k] = v
    return filtered


def build_biomarker_rows(f: dict) -> list:
    """Builds clinical biomarker evaluation rows matching WHO / ADA / CDC guidelines."""
    gf = float(f.get("glucose_fasting", 0))
    gp = float(f.get("glucose_postprandial", 0))
    hba1c = float(f.get("hba1c", 0))
    bmi = float(f.get("bmi", 0))
    sbp = float(f.get("systolic_bp", 0))
    dbp = float(f.get("diastolic_bp", 0))
    chol = float(f.get("cholesterol_total", 0))
    ldl = float(f.get("ldl_cholesterol", 0))
    trig = float(f.get("triglycerides", 0))

    return [
        (
            "Fasting Glucose",
            f"{f.get('glucose_fasting', '--')} mg/dL",
            "70 - 99 mg/dL",
            "Diabetes Range" if gf >= 126 else "Prediabetes Range" if gf >= 100 else "Normal",
        ),
        (
            "Postprandial Glucose",
            f"{f.get('glucose_postprandial', '--')} mg/dL",
            "< 140 mg/dL",
            "Diabetes Range" if gp >= 200 else "Prediabetes Range" if gp >= 140 else "Normal",
        ),
        (
            "HbA1c",
            f"{f.get('hba1c', '--')}%",
            "< 5.7%",
            "Diabetes Range" if hba1c >= 6.5 else "Prediabetes Range" if hba1c >= 5.7 else "Normal",
        ),
        (
            "Body Mass Index (BMI)",
            f"{f.get('bmi', '--')} kg/m2",
            "18.5 - 24.9 kg/m2",
            "Obese" if bmi >= 30 else "Overweight" if bmi >= 25 else "Underweight" if bmi < 18.5 else "Normal",
        ),
        (
            "Blood Pressure",
            f"{f.get('systolic_bp', '--')} / {f.get('diastolic_bp', '--')} mmHg",
            "< 120 / < 80 mmHg",
            "Hypertension Stage 2" if (sbp >= 140 or dbp >= 90)
            else "Hypertension Stage 1" if (sbp >= 130 or dbp >= 80)
            else "Elevated" if sbp >= 120 else "Normal",
        ),
        (
            "Total / LDL Cholesterol",
            f"{f.get('cholesterol_total', '--')} / {f.get('ldl_cholesterol', '--')} mg/dL",
            "< 200 / < 100 mg/dL",
            "Above Target" if (chol >= 200 or ldl >= 100) else "Healthy",
        ),
        (
            "Triglycerides",
            f"{f.get('triglycerides', '--')} mg/dL",
            "< 150 mg/dL",
            "Above Target" if trig >= 150 else "Healthy",
        ),
    ]


# ---------------------------------------------------------
# 4. ROUTES
# ---------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/local-models", methods=["GET"])
def list_local_models():
    endpoint = (request.args.get("endpoint") or "http://localhost:11434").rstrip("/")
    try:
        resp = requests.get(f"{endpoint}/api/tags", timeout=4)
        resp.raise_for_status()
        models = [m["name"] for m in resp.json().get("models", []) if "name" in m]
        return jsonify({"models": models})
    except Exception:
        return jsonify({
            "models": [],
            "message": f"Could not connect to {endpoint}. Start Ollama or switch to Cloud API Key.",
        })


@app.route("/api/extract-lab", methods=["POST"])
def extract_lab():
    files = request.files.getlist("files")
    if not files:
        return jsonify({"error": "No files uploaded."}), 400

    engine = {
        "mode": request.form.get("mode", "local"),
        "model": request.form.get("model", ""),
        "endpoint": request.form.get("endpoint", "http://localhost:11434"),
        "provider": request.form.get("provider", "gemini"),
        "api_key": request.form.get("api_key", ""),
    }

    images_b64 = []
    raw_images = []
    pdf_texts = []

    for f in files:
        content = f.read()
        mime = (f.mimetype or "").lower()
        filename = (f.filename or "").lower()

        if mime.startswith("image/") or filename.endswith((".png", ".jpg", ".jpeg", ".webp")):
            if not mime.startswith("image/"):
                mime = "image/png" if filename.endswith(".png") else "image/jpeg"
            raw_images.append(content)
            images_b64.append({
                "mime": mime,
                "data": base64.b64encode(content).decode("utf-8"),
            })
        elif mime == "application/pdf" or filename.endswith(".pdf"):
            try:
                from pypdf import PdfReader
                reader = PdfReader(io.BytesIO(content))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                if text.strip():
                    pdf_texts.append(text.strip())
            except ImportError:
                return jsonify({"error": "Install pypdf (pip install pypdf) to read PDF files, or upload an image."}), 400

    valid_keys = list(NUMERIC_RULES.keys()) + BINARY_FIELDS + list(CATEGORICAL_ALLOWED.keys())
    base_prompt = (
        "You are a clinical lab report data extractor. Extract ONLY values explicitly present in the provided lab report(s).\n"
        f"Return a STRICT valid JSON object using ONLY these exact keys when found: {json.dumps(valid_keys)}.\n"
        "Rules:\n"
        "- Do NOT guess or fabricate missing values; omit keys not found.\n"
        "- Use exact categorical strings: gender (Female/Male), ethnicity (White/Hispanic/Black/Asian), "
        "education_level (No formal/Highschool/Graduate/Postgraduate), income_level (Low/Lower-Middle/Middle/Upper-Middle/High), "
        "employment_status (Employed/Unemployed/Retired/Student), smoking_status (Never/Former/Current).\n"
        "- Binary history fields must be 0 or 1.\n"
        "- Numeric values must be numbers only without unit strings (tolerate minor OCR spelling noise in biomarker labels).\n"
        "- Return ONLY the raw JSON object with no extra explanation.\n"
    )
    if pdf_texts:
        base_prompt += "\nExtracted PDF Text:\n" + "\n---\n".join(pdf_texts)

    try:
        use_direct_ocr = (
            bool(raw_images)
            and engine["mode"] == "local"
            and bool(engine["model"])
            and is_local_model_text_only(engine["endpoint"], engine["model"])
        )

        # 1. Try multimodal vision extraction first when model supports images
        if images_b64 and not use_direct_ocr:
            try:
                raw_text = call_llm(engine, base_prompt, images_b64=images_b64)
                filtered = parse_extracted_json(raw_text, valid_keys)
                if filtered:
                    return jsonify({"extracted_fields": filtered, "method": "vision"})
            except Exception as vision_exc:
                # Fall through to RapidOCR text pipeline for uploaded images
                if not raw_images:
                    raise vision_exc

        # 2. Hybrid RapidOCR fallback for text-only local models or when vision extraction fails
        if raw_images:
            ocr_text = extract_ocr_text_from_images(raw_images)
            if not ocr_text.strip() and not pdf_texts:
                return jsonify({"error": "No readable text could be detected in the uploaded image(s)."}), 422

            ocr_prompt = base_prompt + "\n\nExtracted Lab Image OCR Text:\n" + ocr_text
            raw_text = call_llm(engine, ocr_prompt, images_b64=None)
            filtered = parse_extracted_json(raw_text, valid_keys)
            if filtered is None:
                return jsonify({"error": "Model did not return valid JSON from OCR text."}), 422
            return jsonify({"extracted_fields": filtered, "method": "ocr_fallback"})

        # 3. PDF-only text extraction path
        raw_text = call_llm(engine, base_prompt, images_b64=None)
        filtered = parse_extracted_json(raw_text, valid_keys)
        if filtered is None:
            return jsonify({"error": "Model did not return valid JSON from PDF text."}), 422
        return jsonify({"extracted_fields": filtered, "method": "pdf_text"})

    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    features = data.get("features")
    if not isinstance(features, dict):
        return jsonify({"error": "Missing or invalid features object."}), 400

    clean, err = validate_features(features)
    if err:
        return jsonify({"error": err}), 400

    try:
        df = prepare_model_dataframe(clean)
        pred = int(model.predict(df)[0])
        proba = float(model.predict_proba(df)[0][1])
        top_factors = compute_top_shap_factors(df, clean, top_k=5)
        return jsonify({
            "prediction": pred,
            "probability": round(proba, 4),
            "model_name": "CatBoostClassifier (diabetes_model.cbm)",
            "top_factors": top_factors,
        })
    except Exception as exc:
        return jsonify({"error": f"Model inference error: {exc}"}), 500


@app.route("/api/generate-report", methods=["POST"])
def generate_report():
    data = request.get_json(silent=True) or {}
    features = data.get("features", {})
    prediction = data.get("prediction", 0)
    probability = data.get("probability", 0.0)
    top_factors = data.get("top_factors", [])
    engine = data.get("engine", {})

    language_raw = str(engine.get("language") or data.get("language") or "English").strip()
    is_arabic = language_raw.lower() in ("arabic", "ar")

    risk_label = "Positive (Elevated Diabetes Risk)" if int(prediction) == 1 else "Negative (Lower Diabetes Risk)"
    prob_pct = round(float(probability) * 100, 1)

    shap_summary_lines = []
    for idx, tf in enumerate(top_factors or [], start=1):
        direction_str = "increases risk" if tf.get("direction") == "increases_risk" else "reduces risk"
        shap_summary_lines.append(
            f"  {idx}. {tf.get('label', tf.get('feature'))}: {tf.get('value')} "
            f"(SHAP impact: {tf.get('impact'):+.3f}, {direction_str})"
            if isinstance(tf.get("impact"), (int, float))
            else f"  {idx}. {tf.get('label', tf.get('feature'))}: {tf.get('value')} ({direction_str})"
        )
    shap_block = "\n".join(shap_summary_lines) if shap_summary_lines else "  Not provided."

    if is_arabic:
        prompt = f"""You are a clinical nutrition and preventive health advisor.
Based strictly on the patient's screening result, SHAP risk drivers, and clinical profile below, write the ENTIRE personalized health and nutrition report in clear, medically accurate Arabic.

Screening Result: {risk_label} (Estimated Probability: {prob_pct}%)
Top 5 Patient-Specific SHAP Risk Drivers:
{shap_block}

Patient Data:
{json.dumps(features, indent=2)}

Strict Rules:
- Write entirely in clear, professional medical Arabic (plain text only, strictly NO emojis, NO markdown asterisks if possible or keep clean plain text).
- Explicitly reference and explain the patient's top SHAP risk drivers in Section 1.
- Structure your response with these exact 4 numbered Arabic sections:
1. نظرة عامة على المخاطر السريرية والعوامل المؤثرة (اذكر المؤشرات خارج النطاق الطبيعي وأهم عوامل SHAP المؤثرة لدى المريض)
2. خطة التغذية والوجبات المخصصة (الإفطار، الغداء، العشاء، الوجبات الخفيفة، الأطعمة الموصى بها والأطعمة التي يجب تقليلها)
3. النشاط البدني والروتين اليومي (مخصص بناءً على دقائق الرياضة الحالية، ساعات النوم، وقت الشاشة، ومؤشر كتلة الجسم)
4. الفحوصات الطبية والمتابعة الموصى بها والخطوات القادمة
"""
    else:
        prompt = f"""You are a clinical nutrition and preventive health advisor.
Based strictly on the patient's screening result, SHAP risk drivers, and clinical profile below, write a clear, concise, actionable health and diet report in English.

Screening Result: {risk_label} (Estimated Probability: {prob_pct}%)
Top 5 Patient-Specific SHAP Risk Drivers:
{shap_block}

Patient Data:
{json.dumps(features, indent=2)}

Strict Rules:
- Plain text only, strictly NO emojis.
- Explicitly reference the patient's top SHAP risk drivers in Section 1.
- Structure your response with these exact 4 numbered sections:
1. Clinical Risk Overview (explicitly discuss the patient's top SHAP drivers and biomarkers outside target range)
2. Personalized Nutrition & Meal Plan (breakfast, lunch, dinner, snacks, foods to prioritize and limit)
3. Physical Activity & Daily Routine (tailored to current exercise minutes, sleep, screen time, and BMI)
4. Recommended Follow-Up Tests & Next Steps
"""

    def event_stream():
        try:
            if engine.get("mode", "local") == "local":
                yield from stream_ollama_events(engine, prompt)
            else:
                yield json.dumps({"type": "status", "text": "Requesting report from cloud API..."}) + "\n"
                report_text = call_llm(engine, prompt)
                yield json.dumps({"type": "report", "text": report_text}) + "\n"
                yield json.dumps({"type": "done"}) + "\n"
        except Exception as exc:
            yield json.dumps({"type": "error", "text": f"Report generation failed: {exc}"}) + "\n"

    return Response(
        stream_with_context(event_stream()),
        mimetype="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.route("/api/export-docx", methods=["POST"])
def export_docx():
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Pt, RGBColor

    data = request.get_json(silent=True) or {}
    features = data.get("features") or {}
    prediction = int(data.get("prediction", 0))
    probability = float(data.get("probability", 0.0))
    top_factors = data.get("top_factors") or []
    report_text = (data.get("report") or "").strip()
    language = str(data.get("language") or "English").strip()
    is_arabic = language.lower() in ("arabic", "ar") or bool(re.search(r"[\u0600-\u06FF]", report_text))

    # Recompute SHAP factors if omitted
    if not top_factors and isinstance(features, dict) and features:
        clean, err = validate_features(features)
        if not err and clean:
            df = prepare_model_dataframe(clean)
            top_factors = compute_top_shap_factors(df, clean, top_k=5)

    NAVY = RGBColor(0x0F, 0x29, 0x42)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    NAVY_HEX = "0F2942"
    WHITE_HEX = "FFFFFF"

    def set_cell_shading(cell, hex_color: str):
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    def set_table_navy_borders(table):
        tbl_pr = table._tbl.tblPr
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{NAVY_HEX}"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{NAVY_HEX}"/>'
            f'</w:tblBorders>'
        )
        tbl_pr.append(borders)

    def style_run(run, size_pt=10.5, bold=False, color=NAVY):
        run.font.name = "Segoe UI"
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.color.rgb = color

    def add_section_heading(doc_obj, text: str):
        p = doc_obj.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p_pr = p._p.get_or_add_pPr()
        p_bdr = parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:bottom w:val="single" w:sz="6" w:space="4" w:color="{NAVY_HEX}"/>'
            f'</w:pBdr>'
        )
        p_pr.append(p_bdr)
        r = p.add_run(text)
        style_run(r, size_pt=13, bold=True, color=NAVY)
        return p

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # 1. Title Banner & Timestamp (Strict #0F2942 Navy + #FFFFFF White)
    banner_table = doc.add_table(rows=1, cols=1)
    banner_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    banner_cell = banner_table.cell(0, 0)
    set_cell_shading(banner_cell, NAVY_HEX)
    set_table_navy_borders(banner_table)

    bp1 = banner_cell.paragraphs[0]
    bp1.paragraph_format.space_before = Pt(8)
    bp1.paragraph_format.space_after = Pt(2)
    br1 = bp1.add_run("DIABETES CLINICAL ASSESSMENT & CARE REPORT")
    style_run(br1, size_pt=15, bold=True, color=WHITE)

    bp2 = banner_cell.add_paragraph()
    bp2.paragraph_format.space_before = Pt(0)
    bp2.paragraph_format.space_after = Pt(8)
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    br2 = bp2.add_run(f"Generated: {timestamp_str}  |  Model: CatBoostClassifier (diabetes_model.cbm)")
    style_run(br2, size_pt=9.5, bold=False, color=WHITE)

    # 2. Prediction Verdict & Probability
    add_section_heading(doc, "1. Predictive Screening Verdict")
    verdict_label = (
        "Elevated Diabetes Risk Detected (Positive)"
        if prediction == 1
        else "Low Diabetes Risk Detected (Negative)"
    )
    prob_pct = round(probability * 100, 1)

    verdict_table = doc.add_table(rows=1, cols=2)
    verdict_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_navy_borders(verdict_table)

    vc0, vc1 = verdict_table.cell(0, 0), verdict_table.cell(0, 1)
    set_cell_shading(vc0, WHITE_HEX)
    set_cell_shading(vc1, NAVY_HEX if prediction == 1 else WHITE_HEX)

    vp0 = vc0.paragraphs[0]
    vp0.paragraph_format.space_before = Pt(6)
    vp0.paragraph_format.space_after = Pt(6)
    vr0_lbl = vp0.add_run("Clinical Screening Classification:\n")
    style_run(vr0_lbl, size_pt=9.5, bold=False, color=NAVY)
    vr0_val = vp0.add_run(verdict_label)
    style_run(vr0_val, size_pt=12, bold=True, color=NAVY)

    vp1 = vc1.paragraphs[0]
    vp1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    vp1.paragraph_format.space_before = Pt(6)
    vp1.paragraph_format.space_after = Pt(6)
    prob_color = WHITE if prediction == 1 else NAVY
    vr1_lbl = vp1.add_run("Estimated Risk Probability:\n")
    style_run(vr1_lbl, size_pt=9.5, bold=False, color=prob_color)
    vr1_val = vp1.add_run(f"{prob_pct}%")
    style_run(vr1_val, size_pt=14, bold=True, color=prob_color)

    # 3. Clinical Biomarker Breakdown Table
    add_section_heading(doc, "2. Clinical Biomarker Breakdown")
    bio_rows = build_biomarker_rows(features)
    bio_table = doc.add_table(rows=1 + len(bio_rows), cols=4)
    bio_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_navy_borders(bio_table)

    bio_headers = ["Indicator", "Entered Value", "Reference Target", "Classification"]
    for idx, h_text in enumerate(bio_headers):
        cell = bio_table.rows[0].cells[idx]
        set_cell_shading(cell, NAVY_HEX)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(h_text)
        style_run(r, size_pt=9.5, bold=True, color=WHITE)

    for row_idx, row_vals in enumerate(bio_rows, start=1):
        cells = bio_table.rows[row_idx].cells
        for col_idx, val_text in enumerate(row_vals):
            set_cell_shading(cells[col_idx], WHITE_HEX)
            p = cells[col_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(str(val_text))
            style_run(r, size_pt=9.5, bold=(col_idx in (0, 3)), color=NAVY)

    # 4. Top SHAP Risk Drivers
    add_section_heading(doc, "3. Key Risk Drivers (SHAP Explanation)")
    if top_factors:
        shap_table = doc.add_table(rows=1 + len(top_factors), cols=4)
        shap_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_navy_borders(shap_table)

        shap_headers = ["Feature", "Patient Value", "Effect Direction", "SHAP Impact"]
        for idx, h_text in enumerate(shap_headers):
            cell = shap_table.rows[0].cells[idx]
            set_cell_shading(cell, NAVY_HEX)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(h_text)
            style_run(r, size_pt=9.5, bold=True, color=WHITE)

        for row_idx, tf in enumerate(top_factors, start=1):
            cells = shap_table.rows[row_idx].cells
            direction_label = (
                "Increases Risk" if tf.get("direction") == "increases_risk" else "Reduces Risk"
            )
            impact_val = tf.get("impact", 0.0)
            impact_str = f"{float(impact_val):+.4f}" if isinstance(impact_val, (int, float)) else str(impact_val)
            vals = [
                tf.get("label", tf.get("feature", "")),
                tf.get("value", ""),
                direction_label,
                impact_str,
            ]
            for col_idx, val_text in enumerate(vals):
                set_cell_shading(cells[col_idx], WHITE_HEX)
                p = cells[col_idx].paragraphs[0]
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(3)
                r = p.add_run(str(val_text))
                style_run(r, size_pt=9.5, bold=(col_idx == 0), color=NAVY)
    else:
        p = doc.add_paragraph()
        r = p.add_run("No SHAP feature attributions available.")
        style_run(r, size_pt=10, color=NAVY)

    # 5. Personalized Health & Nutrition Report
    add_section_heading(doc, "4. Personalized Health & Nutrition Report")
    body_text = report_text or "No personalized report text generated."
    for line in body_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        if is_arabic:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p_pr = p._p.get_or_add_pPr()
            bidi = OxmlElement("w:bidi")
            p_pr.append(bidi)
        is_sec_header = bool(re.match(r"^[1-9][\.\)]\s+", stripped))
        r = p.add_run(stripped)
        style_run(r, size_pt=11 if is_sec_header else 10, bold=is_sec_header, color=NAVY)

    # Medical Disclaimer
    disc_p = doc.add_paragraph()
    disc_p.paragraph_format.space_before = Pt(16)
    p_pr = disc_p._p.get_or_add_pPr()
    p_pr.append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="6" w:color="{NAVY_HEX}"/>'
            f'</w:pBdr>'
        )
    )
    disc_run = disc_p.add_run(
        "Disclaimer: This tool is for academic screening and educational planning only. "
        "It does not replace clinical diagnosis or medical advice from a licensed physician."
    )
    style_run(disc_run, size_pt=8.5, bold=False, color=NAVY)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name="diabetes_clinical_report.docx",
    )


if __name__ == "__main__":
    # use_reloader=False prevents Flask from killing active Ollama streams mid-response when files change
    app.run(debug=True, use_reloader=False, threaded=True, port=5000)
