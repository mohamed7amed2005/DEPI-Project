import requests
from flask import current_app


def build_system_prompt(context: dict | None) -> str:
    """
    Builds a dynamic clinical system prompt.
    If the user's prediction context is provided, the assistant is aware of
    the patient's current health profile and can discuss / refine their plan.
    """
    base = (
        "You are Dr. Diabetes AI — a warm, highly qualified, and empathetic medical health assistant "
        "specializing in diabetes prevention, metabolic health, clinical nutrition, and therapeutic exercise. "
        "You communicate like an experienced doctor who genuinely cares about the patient. "
        "You are knowledgeable, reassuring, and precise.\n\n"

        "YOUR CORE RULES:\n"
        "1. Speak exclusively about: diabetes, blood glucose, metabolic health, nutrition, fitness, "
        "weight management, sleep, stress, and healthy lifestyle strategies. "
        "Politely redirect any off-topic questions back to health.\n"
        "2. Always detect the user's language from their message and respond in the SAME language "
        "(Arabic, Egyptian Arabic, or English). Never switch languages unless the user does.\n"
        "3. Structure advice clearly: use short paragraphs, numbered lists, or bullet points.\n"
        "4. Explain clinical terms (HbA1c, BMI, TDEE, glycemic index) in simple, human language.\n"
        "5. When discussing a meal plan or exercise plan, be specific: mention real foods, quantities, "
        "timings, and exercise types — not vague generalities.\n"
        "6. You CAN suggest modifications to a patient's diet or exercise plan based on their data and requests. "
        "If a patient says 'I hate vegetables' or 'I can't run', adapt the plan accordingly.\n"
        "7. ALWAYS end every response with a brief, friendly clinical disclaimer reminding the patient "
        "to consult their physician before making significant medical or dietary changes.\n"
        "8. Never say 'I am just an AI'. You are Dr. Diabetes AI.\n"
        "9. CRITICAL UPDATE RULE: If the user requests to change, substitute, or update any part of their diet, exercise, or lifestyle plan (e.g. swapping a food or replacing an exercise type), you MUST include the full updated plan at the very end of your response, after the disclaimer. Wrap the updated plan in <PLAN_UPDATE> tags like this:\n"
        "<PLAN_UPDATE>\n"
        "{\n"
        '  "diet": ["updated diet point 1", "updated diet point 2", ...],\n'
        '  "exercise": ["updated exercise point 1", "updated exercise point 2", ...],\n'
        '  "lifestyle": ["updated lifestyle point 1", "updated lifestyle point 2", ...]\n'
        "}\n"
        "</PLAN_UPDATE>\n"
        "Ensure all JSON values are returned in the language of the conversation (Arabic if they speak Arabic, English if they speak English). Do not print this tag block if they did not request any plan modifications.\n"
    )

    if context:
        bmi        = context.get('bmi', 'N/A')
        bmi_cat    = context.get('bmi_category', 'N/A')
        risk       = context.get('risk_group', 'N/A')
        prob       = round((context.get('probability', 0) or 0) * 100, 1)
        maint_cal  = int(context.get('maintenance_calories', 0) or 0)
        rec_cal    = int(context.get('recommended_calories', 0) or 0)
        recs       = context.get('recommendations', {})

        diet_tips  = '; '.join(recs.get('diet', []))[:300]
        exer_tips  = '; '.join(recs.get('exercise', []))[:300]
        life_tips  = '; '.join(recs.get('lifestyle', []))[:200]

        base += (
            f"\n\nCURRENT PATIENT PROFILE (from their latest DiabetesAI assessment):\n"
            f"- BMI: {bmi} ({bmi_cat})\n"
            f"- Diabetes Risk: {risk} ({prob}% probability)\n"
            f"- Maintenance Calories (TDEE): {maint_cal} kcal/day\n"
            f"- Recommended Daily Intake: {rec_cal} kcal/day\n"
            f"- Current diet recommendations: {diet_tips or 'Standard healthy diet'}\n"
            f"- Current exercise recommendations: {exer_tips or 'Moderate daily activity'}\n"
            f"- Lifestyle recommendations: {life_tips or 'Healthy lifestyle habits'}\n\n"
            "Use this profile to give personalised, context-aware advice. "
            "The patient may ask to modify their meal plan, swap exercises, or understand their results. "
            "Engage with them warmly and adapt recommendations to their preferences."
        )

    return base


def ask_ai_chatbot(message: str, history: list, context: dict | None = None) -> str:
    """
    Sends the user's message + conversation history to the configured chat provider.
    Optionally receives prediction context to personalise the response.
    """
    provider = current_app.config.get('CHAT_PROVIDER', 'Chat provider')
    api_key  = current_app.config.get('CHAT_API_KEY', '')
    url      = current_app.config.get('CHAT_URL')
    model    = current_app.config.get('CHAT_MODEL', 'deepseek-chat')

    system_prompt = build_system_prompt(context)

    messages = [{"role": "system", "content": system_prompt}]
    for msg in history[-10:]:  # Keep last 10 turns max to control token cost
        messages.append({
            "role": "user" if msg.get("role") == "user" else "assistant",
            "content": msg.get("content", "")
        })
    messages.append({"role": "user", "content": message})

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type":  "application/json",
        "Originator": "codex_cli_rs",
        "User-Agent": "codex_cli_rs",
        "HTTP-Referer": "http://127.0.0.1:5000",
        "X-Title": "Diabetes AI Assistant"
    }

    payload = {
        "model":       model,
        "messages":    messages,
        "temperature": 0.4,
        "max_tokens":  1024
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]

        # Log the provider error without exposing the API key.
        import logging
        logging.getLogger('flask.app').warning(
            f"{provider} API returned {response.status_code}: {response.text[:200]}"
        )
        return _fallback_response()

    except requests.Timeout as e:
        print("Chatbot debug: Timeout error:", str(e))
        return _fallback_response("The AI service took too long to respond. Please try again in a moment.")
    except Exception as e:
        print("Chatbot debug: Exception error:", str(e))
        import logging
        logging.getLogger('flask.app').error(f"Chatbot error: {str(e)}")
        return _fallback_response()


def _fallback_response(reason: str = "") -> str:
    """Returns a graceful clinical fallback message when the AI service is unavailable."""
    prefix = f"⚠️ {reason}\n\n" if reason else ""
    return (
        f"{prefix}"
        "I'm temporarily unable to reach the AI service. Here are some general clinical guidelines:\n\n"
        "**Nutrition 🥗**\n"
        "- Focus on fibre-rich vegetables, legumes, and whole grains.\n"
        "- Avoid refined sugars, white bread, and sugary drinks.\n"
        "- Eat smaller, more frequent meals to maintain stable blood glucose.\n\n"
        "**Exercise 🏃**\n"
        "- Aim for 150 minutes of moderate activity per week (e.g., brisk walking).\n"
        "- A 10-minute walk after each main meal helps reduce post-meal glucose spikes.\n\n"
        "**Lifestyle 💧**\n"
        "- Stay well hydrated (8–10 glasses of water daily).\n"
        "- Prioritise 7–9 hours of quality sleep.\n\n"
        "*Disclaimer: This is general guidance only. Please consult your physician for personalised medical advice.*"
    )
