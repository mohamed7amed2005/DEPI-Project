from flask import Blueprint, jsonify, request, send_file
from app.database.db import db
from app.database.models import PredictionHistory
from app.services.prediction_service import run_prediction_pipeline
from app.services.calorie_service import calculate_dietary_needs
from app.services.recommendation_service import generate_recommendations
from app.services.ai_recommendation_service import generate_ai_recommendations
from app.services.chatbot_service import ask_ai_chatbot
from app.services.report_service import generate_pdf_report
import uuid
import json

api_bp = Blueprint('api', __name__)

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint to verify backend service status."""
    return jsonify({
        'status': 'healthy',
        'message': 'DiabetesAI Clinical Backend service is running.'
    }), 200

@api_bp.route('/predict', methods=['POST'])
def predict():
    """
    Accepts biometrics, lifestyle factors, and clinical indicators.
    Calculates BMI, calories, runs ML risk model, generates guidelines,
    stores history locally, and returns the unified response.
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid request payload. Expected JSON.'}), 400
        
        answers = data.get('answers')
        session_id = data.get('session_id')
        
        if not answers:
            return jsonify({'error': 'Missing raw answers dictionary.'}), 400
        
        # Generate anonymous session ID if not provided by frontend
        if not session_id:
            session_id = str(uuid.uuid4())

        # 1. Fetch biometrics and run BMI/Calorie Calculations
        weight = float(answers.get('weight', 70))
        height = float(answers.get('height', 170))
        age = int(answers.get('age', 45))
        gender = answers.get('gender', 'Female')
        activity_mins = float(answers.get('physical_activity_minutes_per_week', 150))
        
        calorie_results = calculate_dietary_needs(
            weight_kg=weight,
            height_cm=height,
            age_years=age,
            gender=gender,
            activity_minutes_per_week=activity_mins
        )
        
        # 2. Inject calculated BMI into feature vector dynamically for ML pipeline
        answers['bmi'] = calorie_results['bmi']
        
        # 3. Run CatBoost ML prediction pipeline
        ml_results = run_prediction_pipeline(answers)
        
        # 4. Generate Highly Personalized AI diet, lifestyle, and exercise recommendations
        patient_data = {
            'age': age, 'gender': gender, 'height': height, 'weight': weight,
            'bmi': calorie_results['bmi'], 'bmi_category': calorie_results['bmi_category'],
            'physical_activity_minutes': activity_mins,
            'glucose_fasting': answers.get('glucose_fasting'),
            'glucose_postprandial': answers.get('glucose_postprandial'),
            'hba1c': answers.get('hba1c'),
            'insulin_level': answers.get('insulin_level'),
            'systolic_bp': answers.get('systolic_bp'),
            'diastolic_bp': answers.get('diastolic_bp'),
            'cholesterol_total': answers.get('cholesterol_total'),
            'hdl_cholesterol': answers.get('hdl_cholesterol'),
            'ldl_cholesterol': answers.get('ldl_cholesterol'),
            'triglycerides': answers.get('triglycerides'),
            'smoking_status': answers.get('smoking_status', 'Never'),
            'alcohol_consumption_per_week': answers.get('alcohol_consumption_per_week', 0),
            'sleep_hours_per_day': answers.get('sleep_hours_per_day', 7),
            'diet_score': answers.get('diet_score', 5)
        }
        lang = data.get('lang', 'en')
        recommendations = generate_ai_recommendations(patient_data, ml_results, lang=lang)
        
        # 5. Store record in SQLite database with serialized recommendations
        history_record = PredictionHistory(
            session_id=session_id,
            age=age,
            gender=gender,
            height=height,
            weight=weight,
            bmi=calorie_results['bmi'],
            bmi_category=calorie_results['bmi_category'],
            physical_activity_minutes=activity_mins,
            maintenance_calories=calorie_results['maintenance_calories'],
            recommended_calories=calorie_results['recommended_calories'],
            hba1c=float(answers.get('hba1c')) if answers.get('hba1c') is not None else None,
            glucose_fasting=float(answers.get('glucose_fasting')) if answers.get('glucose_fasting') is not None else None,
            systolic_bp=float(answers.get('systolic_bp')) if answers.get('systolic_bp') is not None else None,
            diastolic_bp=float(answers.get('diastolic_bp')) if answers.get('diastolic_bp') is not None else None,
            prediction=ml_results['prediction'],
            probability=ml_results['probability'],
            risk_group=ml_results['risk_group'],
            recommendations_json=json.dumps(recommendations)
        )
        db.session.add(history_record)
        db.session.commit()
        
        # 6. Compose and return final unified API response
        return jsonify({
            'id': history_record.id,
            'session_id': session_id,
            'prediction': ml_results['prediction'],
            'probability': ml_results['probability'],
            'risk_group': ml_results['risk_group'],
            'biometrics': calorie_results,
            'recommendations': recommendations,
            'status': 'success'
        }), 200

    except Exception as e:
        db.session.rollback()
        # Keep logs professional, avoid exposing stack trace in client response
        import logging
        logging.getLogger('flask.app').error(f"Error in prediction API: {str(e)}")
        return jsonify({'error': 'An internal error occurred while processing the prediction.'}), 500

@api_bp.route('/history', methods=['GET'])
def get_history():
    """Retrieves list of past predictions matching a session_id."""
    try:
        session_id = request.args.get('session_id')
        if not session_id:
            return jsonify({'error': 'Missing session_id query parameter.'}), 400
        
        records = PredictionHistory.query.filter_by(session_id=session_id).order_by(PredictionHistory.created_at.desc()).all()
        return jsonify({
            'history': [r.to_dict() for r in records],
            'count': len(records)
        }), 200
    except Exception as e:
        import logging
        logging.getLogger('flask.app').error(f"Error in history API: {str(e)}")
        return jsonify({'error': 'Could not retrieve history records.'}), 500

@api_bp.route('/chat', methods=['POST'])
def chat():
    """Handles chat inquiries via the configured AI provider with optional prediction context."""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'error': 'Missing chat message in request body.'}), 400

        message = data.get('message', '').strip()
        history = data.get('history', [])
        # Optional: frontend can send user's last prediction data for personalisation
        context = data.get('context', None)

        answer = ask_ai_chatbot(message, history, context)
        return jsonify({'answer': answer}), 200
    except Exception as e:
        import logging
        logging.getLogger('flask.app').error(f"Error in chat API: {str(e)}")
        return jsonify({'error': 'Failed to communicate with AI health assistant.'}), 500


@api_bp.route('/report', methods=['GET'])
def download_report():
    """Generates and exports a downloadable professional PDF clinical report."""
    try:
        record_id = request.args.get('id')
        if not record_id:
            return jsonify({'error': 'Missing record ID parameter.'}), 400

        record = PredictionHistory.query.get(record_id)
        if not record:
            return jsonify({'error': 'Prediction record not found.'}), 404

        lang = request.args.get('lang', 'en')  # 'en' or 'ar'
        data = record.to_dict()

        # If recommendations are not present in database, fall back to rule-based recommendations
        if not data.get('recommendations'):
            recommendations = generate_recommendations(
                bmi=record.bmi,
                prediction=record.prediction,
                diet_score=5.0,
                activity_mins=record.physical_activity_minutes,
                smoking_status='Never'
            )
            data['recommendations'] = recommendations

        pdf_buffer = generate_pdf_report(data, lang=lang)
        lang_suffix = 'AR' if lang == 'ar' else 'EN'
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"DiabetesAI-Report-{record.id}-{lang_suffix}.pdf"
        )
    except Exception as e:
        import logging
        logging.getLogger('flask.app').error(f"Error in report API: {str(e)}")
        return jsonify({'error': 'Failed to generate PDF report.'}), 500


@api_bp.route('/result/<int:record_id>', methods=['GET'])
def get_single_result(record_id):
    """Retrieves a single prediction assessment record by its database ID."""
    try:
        record = PredictionHistory.query.get(record_id)
        if not record:
            return jsonify({'error': 'Record not found.'}), 404

        payload = record.to_dict()
        
        # If recommendations are not present in database, fall back to rule-based recommendations
        if not payload.get('recommendations'):
            recommendations = generate_recommendations(
                bmi=record.bmi,
                prediction=record.prediction,
                diet_score=5.0,
                activity_mins=record.physical_activity_minutes,
                smoking_status='Never'
            )
            payload['recommendations'] = recommendations

        return jsonify(payload), 200

    except Exception as e:
        import logging
        logging.getLogger('flask.app').error(f"Error in result API: {str(e)}")
        return jsonify({'error': 'Could not retrieve result details.'}), 500


@api_bp.route('/result/<int:record_id>/update_recs', methods=['POST'])
def update_result_recommendations(record_id):
    """Updates the saved AI recommendations inside the database for a prediction record."""
    try:
        record = PredictionHistory.query.get(record_id)
        if not record:
            return jsonify({'error': 'Record not found.'}), 404

        data = request.get_json()
        if not data or not any(k in data for k in ('diet', 'exercise', 'lifestyle')):
            return jsonify({'error': 'Invalid recommendations payload.'}), 400

        # Build clean formatted recommendations object
        recs = {
            'diet': list(data.get('diet', [])),
            'exercise': list(data.get('exercise', [])),
            'lifestyle': list(data.get('lifestyle', []))
        }

        # Save to database column
        record.recommendations_json = json.dumps(recs)
        db.session.commit()

        return jsonify({'status': 'success', 'recommendations': recs}), 200

    except Exception as e:
        db.session.rollback()
        import logging
        logging.getLogger('flask.app').error(f"Error updating result recommendations: {str(e)}")
        return jsonify({'error': 'Failed to update recommendations in database.'}), 500

