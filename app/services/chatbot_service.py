from __future__ import annotations


def ask_agriculture_assistant(
    message: str,
    lang: str = "en",
    gemini_api_key: str = "",
    openai_api_key: str = "",
) -> dict:
    question = (message or "").strip().lower()
    tamil = lang == "ta"

    if not question:
        return {
            "reply": "தயவுசெய்து உங்கள் கேள்வியை உள்ளிடுங்கள்." if tamil
            else "Please enter your agriculture question.",
            "mode_label": "FAQ Mode",
        }

    answers = [
        (
            ["soil", "ph", "npk", "nitrogen", "phosphorus", "potassium", "மண்", "நைட்ரஜன்"],
            "மண்ணின் pH பொதுவாக 6.0 முதல் 7.5 வரை இருப்பது பல பயிர்களுக்கு ஏற்றது. NPK அளவை மண் பரிசோதனை அடிப்படையில் தீர்மானிக்க வேண்டும்."
            if tamil else
            "A soil pH of around 6.0–7.5 suits many crops. Determine nitrogen, phosphorus and potassium requirements using a soil test."
        ),
        (
            ["water", "irrigation", "drip", "நீர்", "பாசனம்"],
            "சொட்டு நீர்ப்பாசனம் நீரைச் சேமிக்க உதவும். மண்ணின் ஈரப்பதம் மற்றும் பயிரின் தேவைக்கேற்ப நீர் பாய்ச்சுங்கள்."
            if tamil else
            "Drip irrigation can reduce water waste. Schedule irrigation according to soil moisture, crop stage and local weather."
        ),
        (
            ["disease", "leaf", "spot", "blight", "நோய்", "இலை"],
            "பாதிக்கப்பட்ட இலைகளை கவனித்து, பரவலைக் குறைக்கவும். சரியான நோயறிதலுக்கு தெளிவான இலைப் புகைப்படம் மற்றும் வேளாண் நிபுணரின் ஆலோசனை பெறுங்கள்."
            if tamil else
            "Inspect affected leaves and limit the spread. For accurate diagnosis, use a clear leaf image and consult an agricultural expert."
        ),
        (
            ["fertilizer", "manure", "உரம்"],
            "மண் பரிசோதனை முடிவுகளின் அடிப்படையில் உரம் பயன்படுத்துங்கள். தேவைக்கு அதிகமாக உரமிடுவதைத் தவிர்க்கவும்."
            if tamil else
            "Choose fertilizer based on soil test results and crop requirements. Avoid excessive fertilizer application."
        ),
        (
            ["crop", "கிராப்", "பயிர்"],
            "மண் வகை, NPK, pH, மழை மற்றும் வெப்பநிலையைப் பொறுத்து பயிரைத் தேர்வு செய்யுங்கள்."
            if tamil else
            "Select crops based on soil type, NPK, pH, rainfall and temperature. Use the crop recommendation module for a data-based suggestion."
        ),
        (
            ["market", "price", "விலை", "சந்தை"],
            "சந்தை விலைகள் தினமும் மாறலாம். விற்பனைக்கு முன் அருகிலுள்ள சந்தையின் சமீபத்திய விலையைச் சரிபார்க்கவும்."
            if tamil else
            "Market prices can change frequently. Check the latest prices at your nearby regulated market before selling."
        ),
    ]

    for keywords, answer in answers:
        if any(word in question for word in keywords):
            return {
                "reply": answer,
                "mode_label": "Bilingual Agriculture FAQ",
            }

    return {
        "reply": (
            "மன்னிக்கவும், இந்தக் கேள்விக்கான பதில் தற்போது இல்லை. உங்கள் மண், பயிர் அல்லது உரம் தொடர்பான கேள்வியை முயற்சிக்கவும்."
            if tamil else
            "I couldn't find a matching answer. Please ask about soil, crop recommendations, fertilizers, irrigation, plant diseases or market prices."
        ),
        "mode_label": "Bilingual Agriculture FAQ",
    }
