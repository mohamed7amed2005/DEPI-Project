def calculate_dietary_needs(weight_kg: float, height_cm: float, age_years: int, gender: str, activity_minutes_per_week: float) -> dict:
    """
    Calculates BMI, BMI category, healthy weight range, and daily calorie needs
    using the Mifflin-St Jeor equation.
    """
    # 1. Calculate BMI
    height_m = height_cm / 100.0
    bmi = weight_kg / (height_m ** 2)
    
    # Define BMI Category
    if bmi < 18.5:
        bmi_category = "Underweight"
    elif 18.5 <= bmi < 25.0:
        bmi_category = "Normal Weight"
    elif 25.0 <= bmi < 30.0:
        bmi_category = "Overweight"
    else:
        bmi_category = "Obese"
        
    # Calculate Healthy Weight Range (for BMI 18.5 to 24.9)
    min_healthy_weight = 18.5 * (height_m ** 2)
    max_healthy_weight = 24.9 * (height_m ** 2)
    
    # 2. Mifflin-St Jeor BMR Equation
    if gender.lower() == 'male':
        bmr = (10.0 * weight_kg) + (6.25 * height_cm) - (5.0 * age_years) + 5.0
    else:
        bmr = (10.0 * weight_kg) + (6.25 * height_cm) - (5.0 * age_years) - 161.0
        
    # 3. Calculate Total Daily Energy Expenditure (TDEE) based on weekly activity minutes
    if activity_minutes_per_week < 30:
        activity_factor = 1.2        # Sedentary
    elif 30 <= activity_minutes_per_week < 150:
        activity_factor = 1.375      # Lightly Active
    elif 150 <= activity_minutes_per_week <= 300:
        activity_factor = 1.55       # Moderately Active
    else:
        activity_factor = 1.725      # Very Active
        
    maintenance_calories = bmr * activity_factor
    
    # 4. Target calorie recommendation
    # If overweight/obese, prescribe a healthy deficit of 500 calories
    if bmi >= 25.0:
        recommended_calories = maintenance_calories - 500.0
        # Ensure calorie levels don't drop below safety thresholds
        min_safety = 1500.0 if gender.lower() == 'male' else 1200.0
        if recommended_calories < min_safety:
            recommended_calories = min_safety
    else:
        recommended_calories = maintenance_calories
        
    return {
        'bmi': round(bmi, 2),
        'bmi_category': bmi_category,
        'healthy_weight_range': {
            'min_kg': round(min_healthy_weight, 1),
            'max_kg': round(max_healthy_weight, 1)
        },
        'bmr': round(bmr, 0),
        'maintenance_calories': round(maintenance_calories, 0),
        'recommended_calories': round(recommended_calories, 0)
    }
