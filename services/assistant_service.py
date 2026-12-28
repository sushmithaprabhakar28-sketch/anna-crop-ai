"""
Ask ANNA — Bilingual (English & Kannada) Agricultural Assistant
Queries the real SQLite crop & disease catalog to ground answers accurately.
"""

from database.db import get_db

SUGGESTED_QUESTIONS = {
    "en": [
        "How do I identify Early Blight on tomato leaves?",
        "What causes Rice Blast and how can I prevent it?",
        "When should I water crops to prevent fungal disease?",
        "How to manage Tomato Leaf Curl Virus?",
        "Tips for taking clear leaf photos for ANNA Scanner",
    ],
    "kn": [
        "ಟೊಮ್ಯಾಟೊ ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗವನ್ನು ಗುರುತಿಸುವುದು ಹೇಗೆ?",
        "ಭತ್ತದ ಬೆಂಕಿ ರೋಗದ ಕಾರಣಗಳು ಮತ್ತು ತಡೆಗಟ್ಟುವಿಕೆ?",
        "ಶಿಲೀಂಧ್ರ ರೋಗ ತಡೆಗಟ್ಟಲು ನೀರು ಹಾಯಿಸುವ ಸರಿಯಾದ ಸಮಯ?",
        "ಟೊಮ್ಯಾಟೊ ಎಲೆ ಮುದುರು ರೋಗ ನಿಯಂತ್ರಣ ಹೇಗೆ?",
        "ಸ್ಪಷ್ಟ ಎಲೆ ಫೋಟೋ ತೆಗೆಯುವ ಸಲಹೆಗಳು",
    ],
}

GENERAL_RESPONSES = [
    {
        "keywords": ["water", "irrigat", "morning", "ನೀರು", "ನೀರಾವರಿ", "ಬೆಳಿಗ್ಗೆ"],
        "en": (
            "Best Irrigation Practice for Disease Prevention:\n"
            "• Water between 6:00 AM and 9:00 AM so leaves dry quickly under morning sun.\n"
            "• Prefer drip or furrow irrigation over overhead sprinklers to minimize wet foliage.\n"
            "• Prolonged leaf wetness (>8 hours) rapidly triggers Early Blight, Late Blight, and Rice Blast."
        ),
        "kn": (
            "ರೋಗ ತಡೆಗಟ್ಟಲು ಉತ್ತಮ ನೀರಾವರಿ ಕ್ರಮಗಳು:\n"
            "• ಬೆಳಿಗ್ಗೆ 6:00 ರಿಂದ 9:00 ಗಂಟೆಯೊಳಗೆ ನೀರು ಹಾಯಿಸಿ, ಇದರಿಂದ ಎಲೆಗಳು ಬೇಗನೆ ಒಣಗುತ್ತವೆ.\n"
            "• ಮೇಲಿನಿಂದ ಸಿಂಪಡಿಸುವ ಬದಲು ಹನಿ ನೀರಾವರಿ (drip irrigation) ಬಳಸಿ.\n"
            "• ಎಲೆಗಳು ಹೆಚ್ಚು ಸಮಯ ಒದ್ದೆಯಾಗಿದ್ದರೆ ಅಂಗಮಾರಿ ಮತ್ತು ಬೆಂಕಿ ರೋಗಗಳು ಬೇಗ ಹರಡುತ್ತವೆ."
        ),
    },
    {
        "keywords": ["photo", "image", "camera", "scan", "blur", "ಫೋಟೋ", "ಕ್ಯಾಮೆರಾ", "ಸ್ಕ್ಯಾನ್", "ಚಿತ್ರ"],
        "en": (
            "How to Capture a Diagnostic-Grade Leaf Photo:\n"
            "• Photograph a single symptomatic leaf in soft daylight (avoid harsh midday shadows).\n"
            "• Place the leaf against a plain background so it fills 60–80% of the frame.\n"
            "• Hold steady and tap to focus directly on lesion edges before uploading to ANNA Scanner."
        ),
        "kn": (
            "ಸ್ಪಷ್ಟವಾದ ಎಲೆ ಫೋಟೋ ತೆಗೆಯುವ ವಿಧಾನ:\n"
            "• ಮೃದು ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಒಂದು ರೋಗಗ್ರಸ್ತ ಎಲೆಯ ಫೋಟೋ ತೆಗೆಯಿರಿ.\n"
            "• ಸರಳ ಹಿನ್ನೆಲೆಯಲ್ಲಿ ಎಲೆ ಫ್ರೇಮ್‌ನ 60–80% ಭಾಗವನ್ನು ಆವರಿಸುವಂತೆ ಇರಿಸಿ.\n"
            "• ಕ್ಯಾಮೆರಾ ಅಲುಗಾಡದಂತೆ ಹಿಡಿದು ಚುಕ್ಕೆಗಳ ಮೇಲೆ ಫೋಕಸ್ ಮಾಡಿ."
        ),
    },
    {
        "keywords": ["hello", "hi", "namaskara", "help", "who are you", "ನಮಸ್ಕಾರ", "ಸಹಾಯ", "ಹಲೋ"],
        "en": (
            "Namaskara! I am ANNA, your agricultural crop health assistant. Ask me about "
            "crop diseases (Tomato, Rice, Potato, Maize, Chilli, Coffee), symptoms, causes, "
            "irrigation habits, prevention, or how to take clearer leaf photos."
        ),
        "kn": (
            "ನಮಸ್ಕಾರ! ನಾನು ANNA, ನಿಮ್ಮ ಕೃಷಿ ಬೆಳೆ ಆರೋಗ್ಯ ಸಹಾಯಕ. ಟೊಮ್ಯಾಟೊ, ಭತ್ತ, ಆಲೂಗಡ್ಡೆ, "
            "ಮೆಕ್ಕೆಜೋಳ, ಮೆಣಸಿನಕಾಯಿ ಮತ್ತು ಕಾಫಿ ಬೆಳೆಗಳ ರೋಗಗಳು, ಲಕ್ಷಣಗಳು, ತಡೆಗಟ್ಟುವಿಕೆ "
            "ಮತ್ತು ನೀರಾವರಿ ಕುರಿತು ನೀವು ನನ್ನನ್ನು ಕೇಳಬಹುದು."
        ),
    },
    {
        "keywords": ["weather", "rain", "humidity", "ಹವಾಮಾನ", "ಮಳೆ", "ತೇವಾಂಶ"],
        "en": (
            "How Weather Shapes Crop Disease Risk:\n"
            "• Humidity above 80% + cool nights favors Late Blight and Rice Blast.\n"
            "• Warm dry weather (32°C+) increases whitefly activity and viral Leaf Curl spread.\n"
            "• Open the Smart Weather tab in ANNA to see live local forecasts and automatic alerts."
        ),
        "kn": (
            "ಹವಾಮಾನ ಮತ್ತು ಬೆಳೆ ರೋಗಗಳ ಸಂಬಂಧ:\n"
            "• 80% ಕ್ಕಿಂತ ಹೆಚ್ಚು ತೇವಾಂಶ ಮತ್ತು ತಂಪಾದ ರಾತ್ರಿಗಳು ಅಂಗಮಾರಿ ಮತ್ತು ಬೆಂಕಿ ರೋಗಗಳಿಗೆ ಕಾರಣವಾಗುತ್ತವೆ.\n"
            "• ಬಿಸಿ ಮತ್ತು ಒಣ ಹವಾಮಾನ (32°C+) ಬಿಳಿ ನೊಣಗಳು ಮತ್ತು ಎಲೆ ಮುದುರು ವೈರಸ್ ಹರಡಲು ಸಹಾಯಕ.\n"
            "• ನಿಮ್ಮ ಪ್ರದೇಶದ ಮುನ್ಸೂಚನೆಗಾಗಿ Smart Weather ವಿಭಾಗವನ್ನು ತೆರೆಯಿರಿ."
        ),
    },
    {
        "keywords": ["soil", "mulch", "fertilizer", "nitrogen", "urea", "ಮಣ್ಣು", "ಗೊಬ್ಬರ", "ಯೂರಿಯಾ"],
        "en": (
            "Balanced Nutrition & Soil Protection:\n"
            "• Apply 5 cm of organic straw mulch around tomatoes and chillies to block splash spores.\n"
            "• Avoid heavy urea top-dressing during humid spells—excess nitrogen weakens leaf defenses.\n"
            "• Pair nitrogen with potassium and calcium for stronger cell walls."
        ),
        "kn": (
            "ಸಮತೋಲಿತ ಪೋಷಣೆ ಮತ್ತು ಮಣ್ಣಿನ ರಕ್ಷಣೆ:\n"
            "• ಟೊಮ್ಯಾಟೊ ಮತ್ತು ಮೆಣಸಿನಕಾಯಿ ಸುತ್ತ 5 ಸೆಂ.ಮೀ ಸಾವಯವ ಹೊದಿಕೆ (mulch) ಹಾಕಿ.\n"
            "• ತೇವಾಂಶ ಹೆಚ್ಚಿರುವಾಗ ಹೆಚ್ಚುವರಿ ಯೂರಿಯಾ ಬಳಕೆಯನ್ನು ತಪ್ಪಿಸಿ.\n"
            "• ಸಸ್ಯಗಳ ರೋಗನಿರೋಧಕ ಶಕ್ತಿ ಹೆಚ್ಚಿಸಲು ಪೊಟ್ಯಾಶಿಯಂ ಮತ್ತು ಕ್ಯಾಲ್ಸಿಯಂ ಸಮತೋಲನ ಕಾಪಾಡಿ."
        ),
    },
]


def answer_question(message: str, lang: str = "en") -> dict:
    lang = "kn" if lang == "kn" else "en"
    q = (message or "").strip()
    q_lower = q.lower()
    if not q:
        return {
            "reply": "Please type or speak a question about your crop." if lang == "en" else "ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆಯ ಬಗ್ಗೆ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ.",
            "source": "ANNA Assistant",
            "matched_disease": None,
        }

    # 1. Check real disease catalog in SQLite
    db = get_db()
    rows = db.execute(
        """SELECT d.*, c.name AS crop_name, c.name_kn AS crop_name_kn
           FROM diseases d
           JOIN crop_catalog c ON c.id = d.crop_id
           ORDER BY d.is_healthy ASC"""
    ).fetchall()

    best_match = None
    best_score = 0
    for row in rows:
        score = 0
        terms = [
            row["name"].lower(),
            (row["name_kn"] or "").lower(),
            row["crop_name"].lower(),
            (row["crop_name_kn"] or "").lower(),
            (row["pathogen_type"] or "").lower(),
        ]
        # Token hits
        for word in row["name"].lower().split():
            if len(word) > 3 and word in q_lower:
                score += 3
        if row["name"].lower() in q_lower:
            score += 8
        if row["name_kn"] and row["name_kn"] in q:
            score += 10
        if row["crop_name"].lower().split()[0] in q_lower:
            score += 4
        if row["crop_name_kn"] and row["crop_name_kn"] in q:
            score += 6
        if "healthy" in q_lower and row["is_healthy"]:
            score += 2
        # Extra Kannada keyword links
        if ("ಅಂಗಮಾರಿ" in q or "blight" in q_lower) and "blight" in row["name"].lower():
            score += 5
        if ("ಬೆಂಕಿ" in q or "blast" in q_lower) and "blast" in row["name"].lower():
            score += 6
        if ("ಮುದುರು" in q or "curl" in q_lower) and "curl" in row["name"].lower():
            score += 6
        if ("ತುಕ್ಕು" in q or "rust" in q_lower) and "rust" in row["name"].lower():
            score += 5
        if ("ಕಪ್ಪು ಚುಕ್ಕೆ" in q or "anthracnose" in q_lower) and "anthracnose" in row["name"].lower():
            score += 6

        if score > best_score and score >= 5:
            best_score = score
            best_match = dict(row)

    if best_match:
        if lang == "kn":
            reply = (
                f"{best_match['crop_name_kn'] or best_match['crop_name']} — "
                f"{best_match['name_kn'] or best_match['name']} ({best_match['name']})\n\n"
                f"ಸಾರಾಂಶ: {best_match['summary']}\n\n"
                f"ಲಕ್ಷಣಗಳು: {best_match['symptoms']}\n\n"
                f"ಕಾರಣಗಳು: {best_match['causes']}\n\n"
                f"ನಿರ್ವಹಣೆ: {best_match['management']}\n\n"
                f"ತಡೆಗಟ್ಟುವಿಕೆ: {best_match['prevention']}"
            )
        else:
            reply = (
                f"{best_match['crop_name']} — {best_match['name']} ({best_match['pathogen_type']})\n"
                f"Severity: {best_match['severity']}\n\n"
                f"Symptoms:\n{best_match['symptoms']}\n\n"
                f"Possible Causes:\n{best_match['causes']}\n\n"
                f"Management:\n{best_match['management']}\n\n"
                f"Prevention:\n{best_match['prevention']}"
            )
        return {
            "reply": reply,
            "source": "ANNA Disease Library (SQLite)",
            "matched_disease": {
                "id": best_match["id"],
                "name": best_match["name"],
                "crop_name": best_match["crop_name"],
            },
        }

    # 2. Check agronomic general FAQ rules
    for item in GENERAL_RESPONSES:
        if any(kw in q_lower or kw in q for kw in item["keywords"]):
            return {
                "reply": item[lang],
                "source": "ANNA Agronomy Guide",
                "matched_disease": None,
            }

    # 3. Helpful grounded fallback
    if lang == "kn":
        reply = (
            "ನಿಮ್ಮ ಪ್ರಶ್ನೆಗೆ ಧನ್ಯವಾದಗಳು. ನಾನು Tomato (ಟೊಮ್ಯಾಟೊ), Rice (ಭತ್ತ), Potato (ಆಲೂಗಡ್ಡೆ), "
            "Maize (ಮೆಕ್ಕೆಜೋಳ), Chilli (ಮೆಣಸಿನಕಾಯಿ) ಮತ್ತು Coffee (ಕಾಫಿ) ರೋಗಗಳ ಬಗ್ಗೆ ನಿಖರ ಮಾಹಿತಿ ನೀಡಬಲ್ಲೆ.\n\n"
            "ದಯವಿಟ್ಟು ಬೆಳೆಯ ಹೆಸರು ಅಥವಾ ರೋಗದ ಲಕ್ಷಣವನ್ನು ಬರೆಯಿರಿ (ಉದಾ: 'ಭತ್ತದ ಬೆಂಕಿ ರೋಗ' ಅಥವಾ 'ಟೊಮ್ಯಾಟೊ ಎಲೆ ಮುದುರು'). "
            "ಅಥವಾ ಎಲೆ ಫೋಟೋ ಪರೀಕ್ಷಿಸಲು ANNA Scanner ಬಳಸಿ."
        )
    else:
        reply = (
            "I can give detailed guidance from ANNA's verified crop pathology library for "
            "Tomato, Rice (Paddy), Potato, Maize, Chilli, and Coffee.\n\n"
            "Try asking about a specific disease (e.g. 'Early Blight on tomato', 'Rice Blast', "
            "'Coffee Leaf Rust'), irrigation timing, weather risk, or upload a leaf photo in ANNA Scanner."
        )
    return {
        "reply": reply,
        "source": "ANNA Assistant",
        "matched_disease": None,
    }
