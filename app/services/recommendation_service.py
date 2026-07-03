def generate_recommendations(bmi: float, prediction: int, diet_score: float, activity_mins: float, smoking_status: str) -> dict:
    """
    Generates tailored dietary, fitness, and lifestyle advice based on
    patient indicators using expert clinical rules.
    """
    # 1. Diet Recommendations (Foods)
    diet_tips = []
    if prediction == 1 or bmi >= 25.0:
        diet_tips.extend([
            "Focus on Low-Glycemic Index (GI) foods such as leafy greens, legumes, oats, and barley to slow glucose absorption.",
            "Prioritize lean proteins (fish, skinless poultry, tofu) and healthy fats (avocado, olive oil, almonds) to support satiety.",
            "Avoid sugar-sweetened beverages, refined carbohydrates (white bread, white rice, pastries), and processed snacks."
        ])
    else:
        diet_tips.extend([
            "Maintain a balanced Mediterranean diet rich in whole grains, fresh vegetables, fruits, and unsaturated fats.",
            "Keep portion sizes consistent throughout the day to avoid sudden energy crashes and insulin surges."
        ])
        
    if diet_score < 5.0:
        diet_tips.append("Increase your dietary fiber intake to at least 25-30g daily by incorporating more raw vegetables, seeds, and nuts.")

    # 2. Exercise Recommendations
    exercise_tips = []
    if activity_mins < 150.0:
        exercise_tips.extend([
            "Start with brisk walking for 20-30 minutes daily. Aim to accumulate at least 150 minutes of moderate activity per week.",
            "Incorporate light stretching or mobility drills to keep joints healthy and prepare your body for exercise."
        ])
    else:
        exercise_tips.extend([
            "Continue your solid activity routine. Add 2-3 sessions of progressive resistance training (weights or bodyweight exercises) per week.",
            "Vary your workouts with a combination of moderate-intensity steady-state (MISS) cardio and strength conditioning."
        ])
        
    if prediction == 1:
        exercise_tips.append("Try taking a short 10-15 minute walk immediately after major meals to significantly flatten postprandial glucose spikes.")

    # 3. Lifestyle Advice
    lifestyle_tips = []
    if smoking_status in ['Current', 'Former']:
        lifestyle_tips.append("Avoid tobacco products strictly. Smoking elevates arterial stiffness and exacerbates diabetes-associated microvascular damage by 40%.")
        
    lifestyle_tips.extend([
        "Prioritize consistent, restful sleep of 7-8 hours per night. Sleep deprivation increases cortisol production, which blocks insulin action.",
        "Practice daily stress-reduction techniques (e.g. mindfulness, deep diaphragmatic breathing) to manage chronic adrenaline levels.",
        "Limit screen time before bed to enhance melatonin synthesis and ensure deep, restorative stages of sleep."
    ])

    return {
        'diet': diet_tips,
        'exercise': exercise_tips,
        'lifestyle': lifestyle_tips
    }
