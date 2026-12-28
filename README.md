# Diabetes Clinical Assessment & Personalized Health Report

An end-to-end Machine Learning, Deep Learning, and Clinical AI web application for **diabetes risk screening**, **explainable AI (SHAP)**, **automated lab report extraction**, and **personalized bilingual (English / Arabic) care plan generation**.

---

## Key Features

- **Predictive Screening (Best Model: CatBoostClassifier)**
  - Benchmarked 8 models (Logistic Regression, KNN, Decision Tree, Random Forest, XGBoost, CatBoost, SVC, and a TensorFlow/Keras Deep Learning ANN) on 100,000 clinical records in [Diabets_prediction.ipynb](Diabets_prediction.ipynb).
  - **CatBoostClassifier** achieved the highest performance (**91.44% Accuracy**, **0.9419 ROC-AUC**) and powers the production backend (`diabetes_model.cbm` + `scaler.pkl`).
- **Explainable AI (Per-Patient SHAP Drivers)**
  - Computes native CatBoost SHAP values per prediction, aggregates one-hot encoded categoricals back to the 28 user-facing clinical features, and renders the top 5 risk drivers.
- **Auto-Fill from Lab Reports (Vision + Offline OCR Fallback)**
  - Supports multi-file image/PDF lab report uploads with multimodal LLM extraction and an automatic **RapidOCR** offline fallback for text-only local models.
- **Live Streaming Personalized Care Plans (English & Arabic)**
  - Streams live model thinking tokens and structured 4-section nutrition/lifestyle reports via **Ollama** (with a **Fast Mode** toggle) or Cloud APIs (Gemini, OpenAI, Groq, OpenRouter), including full **RTL Arabic** support.
- **Clinical Utilities & Export**
  - Strict 28-field clinical validation, inline **BMI** and **Waist-to-Hip Ratio** calculators, demo clinical presets (`Load High-Risk Case` / `Load Healthy Case`), **Print / Save PDF**, and **Export Word (`.docx`)** reports.

---

## Model Benchmark Summary

Evaluated on the 20,000-sample stratified test set (`80/20` split, `RobustScaler` on 19 continuous features):

| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **CatBoostClassifier (Production)** | **0.9144** | **0.9909** | 0.8652 | **0.9238** | **0.9419** |
| Deep Learning (TensorFlow ANN) | 0.9077 | 0.9891 | 0.8557 | 0.9176 | 0.9410 |
| Random Forest | 0.9143 | 0.9897 | 0.8661 | 0.9238 | 0.9396 |
| XGBoost | 0.9131 | 0.9880 | 0.8657 | 0.9228 | 0.9387 |
| Support Vector Classifier (SVC) | 0.8862 | 0.9387 | 0.8670 | 0.9014 | 0.9335 |
| Logistic Regression | 0.8547 | 0.8669 | 0.8952 | 0.8808 | 0.9317 |
| Decision Tree | 0.8558 | 0.8735 | 0.8882 | 0.8808 | 0.8477 |
| K-Nearest Neighbors | 0.8058 | 0.8455 | 0.8276 | 0.8364 | 0.8766 |

---

## Project Structure

```text
├── app.py                      # Flask backend (CatBoost, SHAP, RapidOCR, Ollama/API streaming, .docx export)
├── templates/
│   └── index.html              # Clinical assessment web UI
├── static/
│   ├── css/style.css           # Strict two-color (#0F2942 / #FFFFFF) responsive & print styling
│   └── js/app.js               # Validation, calculators, SHAP bars, streaming & export client logic
├── Diabets_prediction.ipynb    # Full EDA, preprocessing, ML benchmark & Deep Learning ANN notebook
├── diabetes_model.cbm          # Trained CatBoostClassifier artifact
├── scaler.pkl                  # Fitted RobustScaler artifact
├── diabetes_dataset.csv        # 100k-record clinical dataset
├── requirements.txt            # Python dependencies for the web application
└── .gitignore
```

---

## Quick Start

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   *(To re-run the Deep Learning section of `Diabets_prediction.ipynb`, also install `tensorflow` and `xgboost`.)*

2. **Start the Flask application**
   ```bash
   python app.py
   ```
   Then open `http://127.0.0.1:5000` in your browser.

3. **Optional: Local AI Reports with Ollama**
   - Start Ollama locally (`http://localhost:11434`) with any installed model (e.g., `gemma3`, `qwen3`, `llama3`), or switch to **Cloud API Key** in Step 03.

---

> **Disclaimer:** This project is for academic screening and educational planning only. It does not replace clinical diagnosis or medical advice from a licensed physician.
