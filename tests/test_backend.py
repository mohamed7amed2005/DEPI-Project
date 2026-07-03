import unittest
import os
import io
import json
import joblib
import pandas as pd
from app import create_app
from app.database.db import db
from app.database.models import PredictionHistory
from app.services.prediction_service import MODEL, SCALER, run_prediction_pipeline
from app.services.calorie_service import calculate_dietary_needs
from app.services.recommendation_service import generate_recommendations
from app.services.chatbot_service import ask_ai_chatbot
from app.services.report_service import generate_pdf_report

class TestDiabetesAIBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Set up Flask app in testing mode
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'  # Use in-memory SQLite for tests
        cls.client = cls.app.test_client()
        
        # Initialize database tables
        with cls.app.app_context():
            db.create_all()

    def test_01_flask_health_check(self):
        """Verify Flask configurations and health check endpoint."""
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'healthy')
        self.assertIn('DiabetesAI', data['message'])

    def test_02_sqlite_database_and_models(self):
        """Verify SQLite table creation and database models operations."""
        with self.app.app_context():
            # Insert a record
            test_record = PredictionHistory(
                session_id='test-session-123',
                age=45,
                gender='Female',
                height=165.0,
                weight=70.0,
                bmi=25.71,
                bmi_category='Overweight',
                physical_activity_minutes=150.0,
                maintenance_calories=2000.0,
                recommended_calories=1500.0,
                prediction=0,
                probability=0.235,
                risk_group='Low'
            )
            db.session.add(test_record)
            db.session.commit()
            
            # Query the record
            queried = PredictionHistory.query.filter_by(session_id='test-session-123').first()
            self.assertIsNotNone(queried)
            self.assertEqual(queried.age, 45)
            self.assertEqual(queried.bmi_category, 'Overweight')
            
            # Clean up
            db.session.delete(queried)
            db.session.commit()

    def test_03_ml_model_loads(self):
        """Verify CatBoost model loads and contains predict functions."""
        self.assertIsNotNone(MODEL)
        self.assertTrue(hasattr(MODEL, 'predict'))
        self.assertTrue(hasattr(MODEL, 'predict_proba'))

    def test_04_scaler_loads(self):
        """Verify RobustScaler loads and contains transform methods."""
        self.assertIsNotNone(SCALER)
        self.assertTrue(hasattr(SCALER, 'transform'))

    def test_05_prediction_pipeline(self):
        """Verify end-to-end prediction pipeline with raw inputs."""
        test_answers = {
            'age': 55,
            'gender': 'Male',
            'income_level': 'High',
            'ethnicity': 'White',
            'education_level': 'Postgraduate',
            'employment_status': 'Employed',
            'smoking_status': 'Never',
            'alcohol_consumption_per_week': 2,
            'physical_activity_minutes_per_week': 120,
            'diet_score': 6.5,
            'sleep_hours_per_day': 8,
            'screen_time_hours_per_day': 3,
            'family_history_diabetes': 'Yes',
            'hypertension_history': 'No',
            'cardiovascular_history': 'No',
            'bmi': 28.5,
            'waist_to_hip_ratio': 0.92,
            'systolic_bp': 135,
            'diastolic_bp': 85,
            'heart_rate': 72,
            'cholesterol_total': 210,
            'hdl_cholesterol': 45,
            'ldl_cholesterol': 120,
            'triglycerides': 160,
            'glucose_fasting': 110,
            'glucose_postprandial': 150,
            'insulin_level': 18,
            'hba1c': 5.8
        }
        res = run_prediction_pipeline(test_answers)
        self.assertIn('prediction', res)
        self.assertIn('probability', res)
        self.assertIn('risk_group', res)
        self.assertIn(res['prediction'], [0, 1])
        self.assertTrue(0.0 <= res['probability'] <= 1.0)

    def test_06_calorie_needs_calculations(self):
        """Verify Mifflin-St Jeor daily maintenance and target calories equations."""
        # 1. Test standard female parameters
        female_res = calculate_dietary_needs(
            weight_kg=60.0,
            height_cm=160.0,
            age_years=30,
            gender='Female',
            activity_minutes_per_week=100.0  # Lightly Active (1.375)
        )
        self.assertEqual(female_res['bmi_category'], 'Normal Weight')
        self.assertEqual(female_res['bmi'], 23.44)
        # BMR = 10 * 60 + 6.25 * 160 - 5 * 30 - 161 = 600 + 1000 - 150 - 161 = 1289
        self.assertEqual(female_res['bmr'], 1289)
        # TDEE = 1289 * 1.375 = 1772.375 -> 1772
        self.assertEqual(female_res['maintenance_calories'], 1772)
        # Normal weight -> recommended = maintenance
        self.assertEqual(female_res['recommended_calories'], 1772)
        
        # 2. Test overweight male parameters (should trigger deficit of 500 kcal)
        male_res = calculate_dietary_needs(
            weight_kg=90.0,
            height_cm=180.0,
            age_years=40,
            gender='Male',
            activity_minutes_per_week=10.0  # Sedentary (1.2)
        )
        # BMR = 10 * 90 + 6.25 * 180 - 5 * 40 + 5 = 900 + 1125 - 200 + 5 = 1830
        self.assertEqual(male_res['bmr'], 1830)
        # TDEE = 1830 * 1.2 = 2196
        self.assertEqual(male_res['maintenance_calories'], 2196)
        # BMI = 90 / 1.8^2 = 27.78 -> Overweight -> Recommended = 2196 - 500 = 1696
        self.assertEqual(male_res['recommended_calories'], 1696)

    def test_07_recommendations_rules(self):
        """Verify rule-based dietary, lifestyle, and exercise suggestions."""
        rec = generate_recommendations(
            bmi=28.5,
            prediction=1,
            diet_score=4.0,
            activity_mins=90,
            smoking_status='Current'
        )
        self.assertIn('diet', rec)
        self.assertIn('exercise', rec)
        self.assertIn('lifestyle', rec)
        # Verify specific triggers
        self.assertTrue(any("Low-Glycemic Index" in d for d in rec['diet']))
        self.assertTrue(any("brisk walking" in e for e in rec['exercise']))
        self.assertTrue(any("tobacco products" in l for l in rec['lifestyle']))

    def test_08_pdf_report_generation(self):
        """Verify report PDF generator creates a binary in-memory file stream."""
        test_data = {
            'id': 1,
            'session_id': 'test-session',
            'age': 45,
            'gender': 'Male',
            'height': 175.0,
            'weight': 80.0,
            'bmi': 26.12,
            'bmi_category': 'Overweight',
            'physical_activity_minutes': 150.0,
            'maintenance_calories': 2200.0,
            'recommended_calories': 1700.0,
            'hba1c': 6.1,
            'glucose_fasting': 115.0,
            'systolic_bp': 130.0,
            'diastolic_bp': 82.0,
            'prediction': 1,
            'probability': 0.725,
            'risk_group': 'High'
        }
        pdf_stream = generate_pdf_report(test_data)
        self.assertIsInstance(pdf_stream, io.BytesIO)
        pdf_bytes = pdf_stream.getvalue()
        # Verify standard PDF file signature
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

    def test_09_predict_api_route(self):
        """Verify prediction REST endpoint validates input, processes DB, and returns JSON."""
        payload = {
            'session_id': 'test-session-api',
            'answers': {
                'age': 45,
                'gender': 'Female',
                'income_level': 'Middle',
                'ethnicity': 'Asian',
                'education_level': 'Graduate',
                'employment_status': 'Employed',
                'smoking_status': 'Never',
                'alcohol_consumption_per_week': 1,
                'physical_activity_minutes_per_week': 180,
                'diet_score': 7.0,
                'sleep_hours_per_day': 7.5,
                'screen_time_hours_per_day': 2.0,
                'family_history_diabetes': 'No',
                'hypertension_history': 'No',
                'cardiovascular_history': 'No',
                'weight': 62.0,
                'height': 165.0,
                'waist_to_hip_ratio': 0.81,
                'systolic_bp': 115,
                'diastolic_bp': 75,
                'heart_rate': 68,
                'cholesterol_total': 180,
                'hdl_cholesterol': 55,
                'ldl_cholesterol': 95,
                'triglycerides': 120,
                'glucose_fasting': 90,
                'glucose_postprandial': 125,
                'insulin_level': 12,
                'hba1c': 5.2
            }
        }
        response = self.client.post(
            '/api/predict',
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('prediction', data)
        self.assertIn('probability', data)
        self.assertIn('biometrics', data)
        self.assertIn('recommendations', data)
        self.assertEqual(data['session_id'], 'test-session-api')

    def test_10_history_api_route(self):
        """Verify history REST endpoint returns past predictions."""
        response = self.client.get('/api/history?session_id=test-session-api')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('history', data)
        self.assertGreaterEqual(data['count'], 1)

if __name__ == '__main__':
    unittest.main()
