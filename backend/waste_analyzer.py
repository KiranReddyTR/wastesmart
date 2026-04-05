"""
Waste Analyzer — Gemini Vision API integration with mock fallback.
"""
import os
import json
import random
from pathlib import Path

try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False

DATA_DIR = Path(__file__).parent / "data"

with open(DATA_DIR / "waste_categories.json", "r", encoding="utf-8") as f:
    WASTE_CATEGORIES = json.load(f)["categories"]

with open(DATA_DIR / "districts.json", "r", encoding="utf-8") as f:
    DISTRICTS = json.load(f)

DISTRICT_MAP = {d["id"]: d for d in DISTRICTS}

GEMINI_PROMPT = """You are a waste classification expert for Karnataka, India.
Analyze the uploaded image and identify the waste item(s).

Return ONLY valid JSON (no markdown, no code fences) with this exact structure:
{
  "waste_type": "Main category (e.g., Plastic, Metal, Glass, Organic, E-Waste, Cloth, Paper, Rubber, Medical, Sanitary)",
  "waste_subtype": "Specific subtype (e.g., PET Bottle, Aluminum Can, Food Waste)",
  "confidence": 0.85,
  "bin": "dry|wet|hazardous",
  "decomposition_time": "e.g., 450 years",
  "recyclability": 4,
  "compostable": false,
  "reuse_potential": 3,
  "can_sell": true,
  "sell_suggestion": {
    "en": "Sell to local kabadiwala for ₹5-10/kg",
    "kn": "ಸ್ಥಳೀಯ ಕಬಾಡಿವಾಲಾಗೆ ₹5-10/ಕೆಜಿಗೆ ಮಾರಿ",
    "hi": "स्थानीय कबाड़ीवाले को ₹5-10/किलो में बेचें"
  },
  "description": {
    "en": "A natural, detailed English sentence describing the waste and how to dispose it.",
    "kn": "ಕನ್ನಡದಲ್ಲಿ ನೈಸರ್ಗಿಕ ವಿವರಣೆ",
    "hi": "हिंदी में प्राकृतिक विवरण"
  },
  "disposal_method": {
    "en": "Clear disposal instructions in English",
    "kn": "ಕನ್ನಡದಲ್ಲಿ ವಿಲೇವಾರಿ ಸೂಚನೆ",
    "hi": "हिंदी में निपटान निर्देश"
  },
  "bin_label": {
    "en": "Dry Waste",
    "kn": "ಒಣ ತ್ಯಾಜ್ಯ",
    "hi": "सूखा कचरा"
  },
  "eco_tips": {
    "en": ["Tip 1 in English", "Tip 2 in English"],
    "kn": ["ಸಲಹೆ 1 ಕನ್ನಡದಲ್ಲಿ", "ಸಲಹೆ 2"],
    "hi": ["सुझाव 1 हिंदी में", "सुझाव 2"]
  }
}

Important:
- recyclability is 0-5 (5=highly recyclable)
- reuse_potential is 0-5
- Generate natural, fluent sentences in all three languages (not literal translations)
- eco_tips should be 2-3 practical tips relevant to the waste type
"""


def _get_mock_result():
    """Return a realistic mock result for demo mode."""
    item = random.choice(WASTE_CATEGORIES)
    bin_labels = {
        "wet": {"en": "Wet Waste", "kn": "ಹಸಿ ತ್ಯಾಜ್ಯ", "hi": "गीला कचरा"},
        "dry": {"en": "Dry Waste", "kn": "ಒಣ ತ್ಯಾಜ್ಯ", "hi": "सूखा कचरा"},
        "hazardous": {"en": "Hazardous Waste", "kn": "ಅಪಾಯಕಾರಿ ತ್ಯಾಜ್ಯ", "hi": "खतरनाक कचरा"},
    }
    disposal = {
        "wet": {
            "en": "Compost at home or put in green bin for collection.",
            "kn": "ಮನೆಯಲ್ಲಿ ಕಾಂಪೋಸ್ಟ್ ಮಾಡಿ ಅಥವಾ ಹಸಿರು ಬಿನ್‌ನಲ್ಲಿ ಹಾಕಿ.",
            "hi": "घर पर कंपोस्ट करें या हरे बिन में डालें।",
        },
        "dry": {
            "en": "Clean, dry, and place in blue bin. Give to kabadiwala if sellable.",
            "kn": "ಸ್ವಚ್ಛ ಮಾಡಿ, ಒಣಗಿಸಿ, ನೀಲಿ ಬಿನ್‌ನಲ್ಲಿ ಹಾಕಿ. ಮಾರಾಟ ಮಾಡಬಹುದಾದರೆ ಕಬಾಡಿವಾಲಾಗೆ ಕೊಡಿ.",
            "hi": "साफ करें, सुखाएं, नीले बिन में डालें। बेचने योग्य हो तो कबाड़ीवाले को दें।",
        },
        "hazardous": {
            "en": "Wrap carefully and hand over separately during hazardous waste collection.",
            "kn": "ಎಚ್ಚರಿಕೆಯಿಂದ ಸುತ್ತಿ, ಅಪಾಯಕಾರಿ ತ್ಯಾಜ್ಯ ಸಂಗ್ರಹದ ಸಮಯದಲ್ಲಿ ಪ್ರತ್ಯೇಕವಾಗಿ ಒಪ್ಪಿಸಿ.",
            "hi": "सावधानी से लपेटें और खतरनाक कचरा संग्रह के दौरान अलग से दें।",
        },
    }
    tips = {
        "en": ["Reduce single-use items", "Carry a reusable bag when shopping", "Separate waste at source"],
        "kn": ["ಒಂದು ಬಾರಿ ಬಳಕೆ ವಸ್ತುಗಳನ್ನು ಕಡಿಮೆ ಮಾಡಿ", "ಶಾಪಿಂಗ್‌ಗೆ ಮರುಬಳಕೆ ಚೀಲ ಒಯ್ಯಿರಿ", "ಮೂಲದಲ್ಲೇ ತ್ಯಾಜ್ಯ ಬೇರ್ಪಡಿಸಿ"],
        "hi": ["एकल उपयोग वस्तुओं को कम करें", "खरीदारी के लिए पुन: प्रयोज्य बैग ले जाएं", "स्रोत पर कचरा अलग करें"],
    }
    desc = {
        "en": f"This appears to be {item['subtype']} ({item['type']}). It takes approximately {item['decomposition']} to decompose.",
        "kn": f"ಇದು {item['subtype']} ({item['type']}) ಆಗಿ ಕಾಣುತ್ತದೆ. ಇದು ಕೊಳೆಯಲು ಸುಮಾರು {item['decomposition']} ಸಮಯ ತೆಗೆದುಕೊಳ್ಳುತ್ತದೆ.",
        "hi": f"यह {item['subtype']} ({item['type']}) प्रतीत होता है। इसे विघटित होने में लगभग {item['decomposition']} लगते हैं।",
    }
    sell_sug = {
        "en": f"Yes! Sell to local kabadiwala for {item['sell_price']}" if item["can_sell"] else "Not sellable — dispose properly.",
        "kn": f"ಹೌದು! ಕಬಾಡಿವಾಲಾಗೆ {item['sell_price']}ಗೆ ಮಾರಿ" if item["can_sell"] else "ಮಾರಾಟ ಸಾಧ್ಯವಿಲ್ಲ — ಸರಿಯಾಗಿ ವಿಲೇವಾರಿ ಮಾಡಿ.",
        "hi": f"हाँ! कबाड़ीवाले को {item['sell_price']} में बेचें" if item["can_sell"] else "बेचने योग्य नहीं — सही ढंग से निपटान करें।",
    }

    return {
        "waste_type": item["type"],
        "waste_subtype": item["subtype"],
        "confidence": round(random.uniform(0.78, 0.97), 2),
        "bin": item["bin"],
        "bin_label": bin_labels[item["bin"]],
        "decomposition_time": item["decomposition"],
        "recyclability": item["recyclability"],
        "compostable": item["compostable"],
        "reuse_potential": item["reuse"],
        "can_sell": item["can_sell"],
        "sell_suggestion": sell_sug,
        "description": desc,
        "disposal_method": disposal[item["bin"]],
        "eco_tips": tips,
        "icon": item["icon"],
    }


def _compute_score(result: dict) -> int:
    """Compute sustainability score 0-100."""
    r = result.get("recyclability", 0) * 10
    c = 20 if result.get("compostable") else 0
    u = result.get("reuse_potential", 0) * 8
    s = 10 if result.get("can_sell") else 0
    return min(100, r + c + u + s)


async def analyze_waste(image_bytes: bytes, mime_type: str, district_id: str, language: str = "en") -> dict:
    """Analyze waste image using Gemini Vision API or mock fallback."""
    api_key = os.getenv("GEMINI_API_KEY", "")
    use_ai = GENAI_AVAILABLE and api_key and api_key != "your_api_key_here"

    if use_ai:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    GEMINI_PROMPT,
                ],
            )
            text = response.text.strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            result = json.loads(text)
        except Exception as e:
            print(f"Gemini API error: {e}. Falling back to mock.")
            result = _get_mock_result()
    else:
        result = _get_mock_result()

    # Attach sustainability score
    result["sustainability_score"] = _compute_score(result)

    # Attach district info
    district = DISTRICT_MAP.get(district_id)
    if district:
        result["district_info"] = {
            "name": district["name"],
            "schedule": district["schedule"],
            "dropoff": district["dropoff"],
            "bins": district["bins"],
        }
    else:
        result["district_info"] = None

    # Points for gamification
    result["points_earned"] = 10

    # Demo mode flag
    result["demo_mode"] = not use_ai

    return result
