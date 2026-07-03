from datetime import datetime, timezone
from app.database.db import db

class PredictionHistory(db.Model):
    __tablename__ = 'prediction_history'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), nullable=False, index=True)
    
    # Biometrics & Demographics
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    height = db.Column(db.Float, nullable=False)
    weight = db.Column(db.Float, nullable=False)
    bmi = db.Column(db.Float, nullable=False)
    bmi_category = db.Column(db.String(50), nullable=False)
    
    # Lifestyle and Calories
    physical_activity_minutes = db.Column(db.Float, nullable=False)
    maintenance_calories = db.Column(db.Float, nullable=False)
    recommended_calories = db.Column(db.Float, nullable=False)
    
    # Selected clinical markers for history profile
    hba1c = db.Column(db.Float, nullable=True)
    glucose_fasting = db.Column(db.Float, nullable=True)
    systolic_bp = db.Column(db.Float, nullable=True)
    diastolic_bp = db.Column(db.Float, nullable=True)
    
    # Prediction results
    prediction = db.Column(db.Integer, nullable=False)
    probability = db.Column(db.Float, nullable=False)
    risk_group = db.Column(db.String(20), nullable=False)
    
    # AI recommendations stored as JSON string
    recommendations_json = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        """Converts database object to dictionary for JSON API responses."""
        import json
        try:
            recs = json.loads(self.recommendations_json) if self.recommendations_json else None
        except Exception:
            recs = None

        return {
            'id': self.id,
            'session_id': self.session_id,
            'age': self.age,
            'gender': self.gender,
            'height': self.height,
            'weight': self.weight,
            'bmi': round(self.bmi, 2),
            'bmi_category': self.bmi_category,
            'physical_activity_minutes': self.physical_activity_minutes,
            'maintenance_calories': round(self.maintenance_calories, 0),
            'recommended_calories': round(self.recommended_calories, 0),
            'hba1c': self.hba1c,
            'glucose_fasting': self.glucose_fasting,
            'systolic_bp': self.systolic_bp,
            'diastolic_bp': self.diastolic_bp,
            'prediction': self.prediction,
            'probability': round(self.probability, 4),
            'risk_group': self.risk_group,
            'recommendations': recs,
            'created_at': self.created_at.isoformat()
        }
