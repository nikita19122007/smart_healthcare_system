"""Rule-based Python symptom-to-specialty navigation helper (non-diagnostic)."""

import re
from dataclasses import dataclass, field
from typing import List


EMERGENCY_RED_FLAGS = [
    # English emergency keywords
    "chest pain",
    "tightness in chest",
    "heart attack",
    "difficulty breathing",
    "shortness of breath",
    "cannot breathe",
    "trouble breathing",
    "unconscious",
    "fainted",
    "passed out",
    "severe bleeding",
    "heavy bleeding",
    "stroke",
    "paralysis",
    "face drooping",
    "slurred speech",
    "seizure",
    "fits",
    "convulsion",
    "poisoning",
    "snake bite",
    "dog bite",
    "severe burn",
    "head injury",
    "road accident",
    "trauma",
    "choking",
    "suicidal",
    "self harm",
    "anaphylaxis",
    "severe allergic",
    # Tamil emergency keywords
    "நெஞ்சு வலி",
    "மார்பு வலி",
    "மூச்சுத் திணறல்",
    "மூச்சு விட முடியவில்லை",
    "மயக்கம்",
    "சுயநினைவு இழப்பு",
    "அதிக இரத்தப்போக்கு",
    "பக்கவாதம்",
    "வலிப்பு",
    "விஷம்",
    "பாம்பு கடி",
    "தீக்காயம்",
    "விபத்து",
]

SPECIALTY_RULES = [
    {
        "specialty": "Emergency & Trauma Care",
        "keywords": [
            "accident", "trauma", "fracture emergency", "severe bleeding", "burn",
            "poison", "snake bite", "unconscious", "head injury", "shock", "choking",
            "விபத்து", "அவசர", "தீக்காயம்", "பாம்பு கடி", "இரத்தப்போக்கு",
        ],
        "reason_en": "Urgent or acute injury / life-threatening symptom keywords detected.",
        "reason_ta": "அவசர அல்லது கடுமையான காயம் / உடனடி கவனிப்பு தேவைப்படும் அறிகுறிகள் கண்டறியப்பட்டன.",
    },
    {
        "specialty": "Cardiology",
        "keywords": [
            "chest pain", "palpitations", "fast heartbeat", "irregular heartbeat",
            "heart", "bp", "high blood pressure", "hypertension", "angina",
            "swollen legs", "cardiac", "tightness in chest",
            "நெஞ்சு வலி", "மார்பு வலி", "இதய", "இரத்த அழுத்தம்", "படபடப்பு",
        ],
        "reason_en": "Keywords relate to heart rhythm, blood pressure, or chest discomfort.",
        "reason_ta": "இதயத் துடிப்பு, இரத்த அழுத்தம் அல்லது மார்பு அசௌகரியம் தொடர்பான சொற்கள்.",
    },
    {
        "specialty": "Pulmonology",
        "keywords": [
            "wheezing", "asthma", "shortness of breath", "difficulty breathing",
            "chronic cough", "phlegm", "lung", "chest congestion", "bronchitis",
            "breathlessness", "snoring", "sleep apnea",
            "மூச்சுத் திணறல்", "ஆஸ்துமா", "நுரையீரல்", "இருமல்", "சளி",
        ],
        "reason_en": "Keywords relate to breathing, lungs, asthma, or persistent cough.",
        "reason_ta": "சுவாசம், நுரையீரல், ஆஸ்துமா அல்லது தொடர் இருமல் தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "General Medicine",
        "keywords": [
            "fever", "high fever", "cold", "cough", "body ache", "weakness",
            "fatigue", "viral", "dengue", "typhoid", "chills", "headache",
            "vomiting", "dehydration", "general checkup", "infection", "tiredness",
            "காய்ச்சல்", "சளி", "உடல் வலி", "சோர்வு", "தலைவலி", "வாந்தி",
        ],
        "reason_en": "Common systemic symptoms often evaluated first by General Medicine.",
        "reason_ta": "பொதுவான காய்ச்சல், உடல் வலி மற்றும் தொற்று அறிகுறிகள் முதலில் பொது மருத்துவத்தில் பார்க்கப்படுகின்றன.",
    },
    {
        "specialty": "Pediatrics",
        "keywords": [
            "child", "baby", "infant", "toddler", "newborn", "kid", "pediatric",
            "vaccination", "child fever", "baby cough", "growth",
            "குழந்தை", "பச்சிளம் குழந்தை", "தடுப்பூசி", "குழந்தை காய்ச்சல்",
        ],
        "reason_en": "Symptoms or care needs mention an infant, baby, or child.",
        "reason_ta": "குழந்தைகள் அல்லது பச்சிளம் குழந்தைகளுக்கான மருத்துவ அறிகுறிகள்.",
    },
    {
        "specialty": "Orthopedics",
        "keywords": [
            "bone", "joint pain", "knee pain", "back pain", "neck pain",
            "shoulder pain", "fracture", "sprain", "swelling joint", "arthritis",
            "spine", "slip disc", "muscle tear", "ankle pain",
            "எலும்பு", "மூட்டு வலி", "முதுகு வலி", "கழுத்து வலி", "எலும்பு முறிவு",
        ],
        "reason_en": "Keywords point to bones, joints, spine, sprains, or musculoskeletal pain.",
        "reason_ta": "எலும்பு, மூட்டு, முதுகுத்தண்டு அல்லது சுளுக்கு தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Dermatology",
        "keywords": [
            "skin", "rash", "itching", "itchy", "allergy", "hives", "eczema",
            "psoriasis", "acne", "pimples", "hair fall", "dandruff", "fungal",
            "ringworm", "nail", "pigmentation", "blister",
            "தோல்", "அரிப்பு", "தடிப்பு", "முகப்பரு", "முடி உதிர்தல்", "பூஞ்சை",
        ],
        "reason_en": "Keywords relate to skin rashes, itching, hair, or nail conditions.",
        "reason_ta": "தோல் தடிப்பு, அரிப்பு, முடி அல்லது நகம் தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Obstetrics & Gynecology",
        "keywords": [
            "pregnancy", "pregnant", "prenatal", "antenatal", "period", "menstrual",
            "irregular periods", "pcos", "pcod", "pelvic pain", "maternity", "delivery",
            "vaginal", "menopause", "women health",
            "கர்ப்பம்", "மகப்பேறு", "மாதவிடாய்", "பெண்கள் நலம்",
        ],
        "reason_en": "Keywords relate to pregnancy, maternity, or women's reproductive health.",
        "reason_ta": "கர்ப்பம், மகப்பேறு அல்லது பெண்கள் நலம் தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "ENT (Ear, Nose & Throat)",
        "keywords": [
            "ear pain", "earache", "hearing loss", "tinnitus", "sinus", "sinusitis",
            "blocked nose", "runny nose", "sore throat", "throat pain", "tonsils",
            "voice hoarse", "nosebleed", "vertigo", "ear discharge",
            "காது வலி", "தொண்டை வலி", "சைனஸ்", "மூக்கடைப்பு", "காது கேளாமை",
        ],
        "reason_en": "Keywords relate to ear, nose, sinus, throat, or tonsil issues.",
        "reason_ta": "காது, மூக்கு, சைனஸ் அல்லது தொண்டை தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Ophthalmology",
        "keywords": [
            "eye", "eyes", "blurred vision", "red eye", "eye pain", "watering eyes",
            "cataract", "glaucoma", "vision loss", "double vision", "spectacles",
            "கண்", "கண் வலி", "மங்கலான பார்வை", "கண் சிவப்பு", "கண்புரை",
        ],
        "reason_en": "Keywords involve eyes, vision clarity, or eye discomfort.",
        "reason_ta": "கண் பார்வை, கண் வலி அல்லது கண் சிவப்பு தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Neurology",
        "keywords": [
            "migraine", "severe headache", "dizziness", "numbness", "tingling",
            "seizure", "fits", "stroke", "paralysis", "tremor", "memory loss",
            "nerve pain", "epilepsy", "slurred speech", "weakness in arm",
            "ஒற்றைத் தலைவலி", "மரத்துப்போதல்", "நரம்பு", "வலிப்பு", "தலைசுற்றல்",
        ],
        "reason_en": "Keywords relate to nerves, migraines, dizziness, seizures, or numbness.",
        "reason_ta": "நரம்பு, ஒற்றைத் தலைவலி, தலைசுற்றல் அல்லது மரத்துப்போதல் தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Gastroenterology",
        "keywords": [
            "stomach pain", "abdominal pain", "acidity", "gas", "bloating",
            "heartburn", "indigestion", "diarrhea", "loose motion", "constipation",
            "jaundice", "liver", "ulcer", "nausea", "gastric", "blood in stool",
            "வயிற்று வலி", "அஜீரணம்", "வயிற்றுப்போக்கு", "மஞ்சள் காமாலை", "நெஞ்செரிச்சல்",
        ],
        "reason_en": "Keywords point to stomach, digestion, acidity, or liver symptoms.",
        "reason_ta": "வயிறு, செரிமானம், நெஞ்செரிச்சல் அல்லது கல்லீரல் தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Psychiatry",
        "keywords": [
            "anxiety", "depression", "stress", "panic", "insomnia", "sleep problem",
            "cannot sleep", "mood", "mental health", "suicidal", "sadness", "ocd",
            "மன அழுத்தம்", "பதட்டம்", "தூக்கமின்மை", "மனநலம்",
        ],
        "reason_en": "Keywords relate to mental well-being, stress, anxiety, or sleep.",
        "reason_ta": "மன அழுத்தம், பதட்டம், தூக்கமின்மை அல்லது மனநலம் தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Dentistry",
        "keywords": [
            "tooth", "toothache", "dental", "gum bleeding", "swollen gum",
            "cavity", "wisdom tooth", "jaw pain", "mouth ulcer",
            "பல் வலி", "ஈறு இரத்தப்போக்கு", "பல்", "வாய் புண்",
        ],
        "reason_en": "Keywords involve teeth, gums, or jaw pain.",
        "reason_ta": "பல், ஈறுகள் அல்லது தாடை வலி தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Urology & Nephrology",
        "keywords": [
            "kidney", "kidney stone", "urine", "burning urination", "uti",
            "frequent urination", "blood in urine", "dialysis", "prostate",
            "சிறுநீரக", "சிறுநீர் எரிச்சல்", "சிறுநீரக கல்",
        ],
        "reason_en": "Keywords relate to kidneys or urinary tract symptoms.",
        "reason_ta": "சிறுநீரகம் அல்லது சிறுநீர் பாதை தொடர்பான அறிகுறிகள்.",
    },
    {
        "specialty": "Endocrinology",
        "keywords": [
            "diabetes", "sugar", "blood sugar", "thyroid", "hormone",
            "weight gain", "weight loss", "insulin", "pcos thyroid",
            "சர்க்கரை நோய்", "தைராய்டு", "நீரிழிவு",
        ],
        "reason_en": "Keywords relate to diabetes, blood sugar, or thyroid conditions.",
        "reason_ta": "நீரிழிவு, இரத்த சர்க்கரை அல்லது தைராய்டு தொடர்பான அறிகுறிகள்.",
    },
]

COMMON_SYMPTOM_CHIPS = [
    {"en": "Fever & body ache", "ta": "காய்ச்சல் & உடல் வலி", "query": "fever body ache"},
    {"en": "Chest pain", "ta": "நெஞ்சு வலி", "query": "chest pain"},
    {"en": "Skin rash / itching", "ta": "தோல் தடிப்பு / அரிப்பு", "query": "skin rash itching"},
    {"en": "Knee or joint pain", "ta": "மூட்டு வலி", "query": "joint pain knee pain"},
    {"en": "Stomach pain & acidity", "ta": "வயிற்று வலி & அஜீரணம்", "query": "stomach pain acidity"},
    {"en": "Blurred vision / red eye", "ta": "மங்கலான பார்வை", "query": "blurred vision red eye"},
    {"en": "Child fever / cough", "ta": "குழந்தை காய்ச்சல்", "query": "child fever cough"},
    {"en": "Toothache", "ta": "பல் வலி", "query": "toothache"},
    {"en": "Difficulty breathing", "ta": "மூச்சுத் திணறல்", "query": "difficulty breathing"},
    {"en": "Headache & dizziness", "ta": "தலைவலி & தலைசுற்றல்", "query": "migraine dizziness"},
]


@dataclass
class SymptomMatchResult:
    """Structured non-diagnostic symptom matching output."""

    query: str
    is_emergency: bool = False
    matched_red_flags: List[str] = field(default_factory=list)
    suggestions: List[dict] = field(default_factory=list)
    suggested_specialties: List[str] = field(default_factory=list)


def _contains_keyword(text: str, keyword: str) -> bool:
    """Match whole words for ASCII terms and substring for Tamil Unicode terms."""
    kw = keyword.lower().strip()
    if not kw:
        return False
    if kw.isascii():
        pattern = r"(?<!\w)" + re.escape(kw) + r"(?!\w)"
        return re.search(pattern, text) is not None
    return kw in text


def match_symptoms(symptom_text: str) -> SymptomMatchResult:
    """Match free-text symptoms to relevant medical specialties using transparent rules."""
    cleaned = (symptom_text or "").strip()
    result = SymptomMatchResult(query=cleaned)
    if not cleaned:
        return result

    lowered = cleaned.lower()

    # 1. Detect potential emergency red-flag symptoms
    for flag in EMERGENCY_RED_FLAGS:
        if _contains_keyword(lowered, flag):
            result.matched_red_flags.append(flag)
    result.is_emergency = len(result.matched_red_flags) > 0

    # 2. Score specialties based on matched keywords
    scored = []
    for rule in SPECIALTY_RULES:
        hits = [kw for kw in rule["keywords"] if _contains_keyword(lowered, kw)]
        if hits:
            scored.append(
                {
                    "specialty": rule["specialty"],
                    "matched_keywords": hits,
                    "score": len(hits) + (2 if rule["specialty"] == "Emergency & Trauma Care" and result.is_emergency else 0),
                    "reason_en": rule["reason_en"],
                    "reason_ta": rule["reason_ta"],
                }
            )

    # Sort highest score first; keep Emergency & Trauma Care near top when red flags present
    scored.sort(key=lambda item: item["score"], reverse=True)

    # If red flag triggered but Emergency & Trauma Care wasn't explicitly added, prepend it
    if result.is_emergency and not any(s["specialty"] == "Emergency & Trauma Care" for s in scored):
        scored.insert(
            0,
            {
                "specialty": "Emergency & Trauma Care",
                "matched_keywords": result.matched_red_flags[:3],
                "score": 99,
                "reason_en": "Red-flag symptom detected. Seek immediate 24x7 emergency evaluation.",
                "reason_ta": "அவசர அறிகுறி கண்டறியப்பட்டது. உடனடியாக 24x7 அவசர சிகிச்சைப் பிரிவை அணுகவும்.",
            },
        )

    # Fallback suggestion if user entered words not covered by rules
    if not scored:
        scored.append(
            {
                "specialty": "General Medicine",
                "matched_keywords": [],
                "score": 1,
                "reason_en": "No specific keyword rule matched; General Medicine is suggested as a starting point for initial evaluation.",
                "reason_ta": "குறிப்பிட்ட சொல் பொருந்தவில்லை; ஆரம்ப ஆலோசனைக்கு பொது மருத்துவம் பரிந்துரைக்கப்படுகிறது.",
            }
        )

    result.suggestions = scored[:4]
    result.suggested_specialties = [item["specialty"] for item in result.suggestions]
    return result
