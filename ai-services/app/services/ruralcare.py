import math
import re
from collections import Counter
from typing import Dict, List
from app.schemas import CitationOut, RuralCareRequest, RuralCareResponse

# Curated bilingual (English + Tamil) verified knowledge base snippets for RAG MVP.
# In production, load these chunks + dense embeddings from PostgreSQL pgvector (kb_chunks).
KB_CHUNKS: List[Dict[str, str]] = [
    {
        "lang": "en",
        "topic": "Type 2 Diabetes Follow-up",
        "content": "HbA1c is typically monitored every 3 months when blood glucose targets are not yet met, and every 6 months when stable. Regular foot care, eye screening, and kidney function checks (creatinine/eGFR) help detect complications early.",
        "source_name": "WHO / MoHFW Diabetes Patient Guidance",
    },
    {
        "lang": "ta",
        "topic": "நீரிழிவு நோய் (Type 2 Diabetes)",
        "content": "சர்க்கரை அளவு கட்டுப்பாட்டில் இல்லாதபோது HbA1c பரிசோதனை பொதுவாக 3 மாதங்களுக்கு ஒருமுறை செய்யப்படுகிறது. பாத பராமரிப்பு, கண் பரிசோதனை மற்றும் சிறுநீரக செயல்பாட்டு பரிசோதனைகள் (Creatinine/eGFR) சிக்கல்களை முன்கூட்டியே கண்டறிய உதவும்.",
        "source_name": "WHO / MoHFW தமிழ் நோயாளி வழிகாட்டி",
    },
    {
        "lang": "en",
        "topic": "Hypertension Monitoring",
        "content": "High blood pressure often causes no symptoms. Monitoring blood pressure at rest, reducing excess dietary salt, staying physically active, and attending scheduled clinician visits support safe long-term control.",
        "source_name": "WHO Hypertension Fact Sheet",
    },
    {
        "lang": "ta",
        "topic": "உயர் இரத்த அழுத்தம் (Hypertension)",
        "content": "உயர் இரத்த அழுத்தம் பெரும்பாலும் அறிகுறிகள் இன்றி இருக்கலாம். ஓய்வு நிலையில் இரத்த அழுத்தத்தை கண்காணிப்பது, உணவில் உப்பை குறைப்பது மற்றும் மருத்துவரை தவறாமல் சந்திப்பது பாதுகாப்பான கட்டுப்பாட்டிற்கு உதவும்.",
        "source_name": "WHO உயர் இரத்த அழுத்த வழிகாட்டி",
    },
    {
        "lang": "en",
        "topic": "Medication Safety",
        "content": "Always share your complete list of current medicines, herbal supplements, and allergies with your doctor or pharmacist. Never stop or change prescribed medicine doses without consulting a qualified healthcare professional.",
        "source_name": "HealthOS Verified Medication Safety Leaflet",
    },
    {
        "lang": "ta",
        "topic": "மருந்து பாதுகாப்பு (Medication Safety)",
        "content": "தற்போது எடுத்துக்கொள்ளும் அனைத்து மருந்துகள் மற்றும் ஒவ்வாமை (allergy) விவரங்களை மருத்துவரிடம் தவறாமல் தெரிவிக்கவும். மருத்துவரின் ஆலோசனை இன்றி மருந்தின் அளவை மாற்றவோ நிறுத்தவோ கூடாது.",
        "source_name": "HealthOS மருந்து பாதுகாப்பு வழிகாட்டி",
    },
    {
        "lang": "en",
        "topic": "Warning Signs & Urgent Care",
        "content": "Severe chest pain, sudden shortness of breath, fainting, facial drooping, slurred speech, or sudden weakness require immediate emergency medical evaluation at the nearest hospital.",
        "source_name": "National Emergency Triage Awareness Guide",
    },
    {
        "lang": "ta",
        "topic": "அவசர எச்சரிக்கை அறிகுறிகள்",
        "content": "கடுமையான நெஞ்சு வலி, மூச்சுத் திணறல், மயக்கம், முகம் வளைதல், பேச்சு குழறுதல் அல்லது திடீர் பலவீனம் ஏற்பட்டால் உடனடியாக அருகிலுள்ள மருத்துவமனையின் அவசர சிகிச்சைப் பிரிவை அணுகவும்.",
        "source_name": "தேசிய அவசர சிகிச்சை விழிப்புணர்வு வழிகாட்டி",
    },
]

RED_FLAG_TERMS = [
    "chest pain", "shortness of breath", "difficulty breathing", "fainting",
    "unconscious", "stroke", "slurred speech", "severe bleeding",
    "நெஞ்சு வலி", "மூச்சுத் திணறல்", "மயக்கம்", "இரத்தப்போக்கு",
]

DISCLAIMER_EN = (
    "This information is educational support only and is NOT a medical diagnosis or prescription. "
    "Always consult a qualified doctor for evaluation and treatment decisions."
)
DISCLAIMER_TA = (
    "இந்த தகவல் விழிப்புணர்விற்காக மட்டுமே; இது மருத்துவ நோயறிதலோ மருந்துப் பரிந்துரையோ அல்ல. "
    "சிகிச்சை முடிவுகளுக்கு தகுதியான மருத்துவரை அணுகவும்."
)


def detect_language(text: str, preferred: str = "auto") -> str:
    if preferred in ("en", "ta"):
        return preferred
    # Tamil Unicode block: U+0B80..U+0BFF
    tamil_chars = sum(1 for ch in text if "\u0b80" <= ch <= "\u0bff")
    return "ta" if tamil_chars >= 2 else "en"


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[\w\u0b80-\u0bff]+", text.lower())


def _cosine_overlap(q_tokens: List[str], d_tokens: List[str]) -> float:
    if not q_tokens or not d_tokens:
        return 0.0
    cq, cd = Counter(q_tokens), Counter(d_tokens)
    common = set(cq) & set(cd)
    num = sum(cq[t] * cd[t] for t in common)
    den = math.sqrt(sum(v * v for v in cq.values())) * math.sqrt(sum(v * v for v in cd.values()))
    return num / den if den else 0.0


def answer_ruralcare_query(req: RuralCareRequest) -> RuralCareResponse:
    lang = detect_language(req.query, req.preferred_lang)
    low_q = req.query.lower()
    red_flag = any(term in low_q for term in RED_FLAG_TERMS)

    q_tokens = _tokenize(req.query)
    scored: List[CitationOut] = []
    for chunk in KB_CHUNKS:
        # Prefer same-language chunks, with small boost
        base = _cosine_overlap(q_tokens, _tokenize(chunk["topic"] + " " + chunk["content"]))
        if chunk["lang"] == lang:
            base += 0.15
        scored.append(
            CitationOut(
                source_name=chunk["source_name"],
                topic=chunk["topic"],
                excerpt=chunk["content"],
                score=round(min(base, 0.99), 3),
            )
        )
    scored.sort(key=lambda c: c.score, reverse=True)
    top_k = scored[:1] if req.low_bandwidth else scored[:2]

    if red_flag:
        if lang == "ta":
            answer = (
                "நீங்கள் குறிப்பிட்ட அறிகுறிகள் அவசர மருத்துவ கவனம் தேவைப்படுபவையாக இருக்கலாம். "
                f"உடனடியாக {req.district} பகுதியில் உள்ள அருகிலுள்ள 24x7 அவசர சிகிச்சை மருத்துவமனையை அணுகவும் அல்லது 108 ஆம்புலன்ஸை அழைக்கவும்."
            )
        else:
            answer = (
                "The symptoms you described may require urgent medical attention. "
                f"Please visit the nearest 24x7 emergency hospital in {req.district} immediately or call 108."
            )
    elif top_k and top_k[0].score > 0.16:
        answer = top_k[0].excerpt
    else:
        answer = (
            "தொடர்புடைய சரிபார்க்கப்பட்ட வழிகாட்டி முழுமையாகக் கிடைக்கவில்லை. "
            "பாதுகாப்பான ஆலோசனைக்காக அருகிலுள்ள ஆரம்ப சுகாதார நிலையம் (PHC) அல்லது மருத்துவரை அணுகவும்."
            if lang == "ta"
            else "I could not find a sufficiently close verified guidance note for this exact question. "
            "Please consult a nearby Primary Health Centre (PHC) or qualified doctor."
        )

    referral = (
        f"Referral Summary | District: {req.district} | Lang: {lang.upper()} | "
        f"Priority: {'URGENT' if red_flag else 'ROUTINE'} | "
        f"Recommended Facility: {'24x7 Tertiary / District Emergency Hospital' if red_flag else 'Primary Health Centre (PHC) / General Physician'}"
    )

    return RuralCareResponse(
        detected_lang=lang,
        answer=answer,
        citations=top_k,
        red_flag_alert=red_flag,
        safety_disclaimer=DISCLAIMER_TA if lang == "ta" else DISCLAIMER_EN,
        referral_summary=referral,
    )
