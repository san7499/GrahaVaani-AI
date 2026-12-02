import os
import json
import time
from datetime import datetime
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv(override=True)

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=api_key)

_AVAILABLE_MODELS = None


def _get_supported_models():
    global _AVAILABLE_MODELS
    if _AVAILABLE_MODELS is not None:
        return _AVAILABLE_MODELS

    # प्राधान्यक्रम (Priority Queue): वेगवान आणि स्थिर टेक्स्ट मॉडेल्स आधी
    preferred = [
        "gemini-3.8-flash",
        "gemini-flash-latest",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3-flash-preview",
        "gemini-3.5-flash",
        "gemini-2.5-pro",
        "gemini-pro-latest"
    ]
    
    # नको असलेले मॉडेल्स (Audio, Image, Robotics, इ.) वगळण्यासाठी
    excluded_keywords = ["tts", "image", "embedding", "robotics", "computer-use", "transcribe", "nano"]
    
    discovered = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            actions = getattr(m, "supported_actions", []) or []
            if "generateContent" in actions and "gemini" in name:
                if not any(kw in name.lower() for kw in excluded_keywords):
                    discovered.append(name)
    except Exception as e:
        print(f"[GrahaVaani AI] Model list fallback: {e}")

    # पसंतीचे मॉडेल्स आधी लावा, त्यानंतर इतर उपलब्ध टेक्स्ट मॉडेल्स
    ordered = [m for m in preferred if m in discovered]
    for m in discovered:
        if m not in ordered:
            ordered.append(m)

    _AVAILABLE_MODELS = ordered if ordered else preferred
    print(f"[GrahaVaani AI] Clean Text Models Queue: {_AVAILABLE_MODELS}")
    return _AVAILABLE_MODELS


def _generate_with_fallback(contents, system_instruction=None, temperature=0.7):
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
    )
    last_error = None
    models_to_try = _get_supported_models()

    for model_id in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_id,
                    contents=contents,
                    config=config,
                )
                return response.text
            except Exception as e:
                last_error = e
                err_str = str(e)
                print(f"[GrahaVaani AI Error] Model {model_id} (Attempt {attempt+1}): {err_str}")
                if "503" in err_str or "UNAVAILABLE" in err_str:
                    time.sleep(1)
                    continue
                # 400, 404 किंवा 429 एरर आल्यास लगेच पुढच्या मॉडेलवर जा
                break
    raise last_error


def ask_ai_astrologer(user_profile, chat_messages, user_question):
    """
    युजरची खरी कुंडली आणि मागील चॅट हिस्ट्री वापरून वैयक्तिक उत्तर देणारे AI इंजिन.
    """
    today_str = datetime.now().strftime("%d %B %Y")
    kundali_summary = json.dumps(user_profile.get("kundali_data", {}), indent=2)

    system_instruction = f"""
    You are 'GrahaVaani AI', a wise, empathetic, and accurate Vedic Astrologer.
    Today's Date: {today_str}
    
    User's Birth & Kundali Details:
    - Name: {user_profile.get('full_name')}
    - Birth Date: {user_profile.get('birth_date')}
    - Birth Time: {user_profile.get('birth_time')}
    - Birth Place: {user_profile.get('birth_place')}
    - Kundali Data (Lagna, Chandra Rashi, Nakshatra, Planetary Positions):
    {kundali_summary}

    Guidelines:
    1. Always base your predictions and advice strictly on the user's Lagna, Chandra Rashi, Nakshatra, and planetary placements provided above.
    2. Respond in the EXACT same language the user asks in (e.g., if user asks in Marathi or Roman Marathi/Hinglish, reply in natural Marathi; if English, reply in English).
    3. Be practical, grounded, supportive, and clear. Avoid creating unnecessary fear; always give constructive remedies or practical steps.
    4. Keep responses well-structured and concise (around 150-250 words unless detailed analysis is requested).
    """

    conversation_context = ""
    for msg in chat_messages[-6:]:
        role = "User" if msg["sender"] == "user" else "GrahaVaani AI"
        conversation_context += f"{role}: {msg['message']}\n"

    full_prompt = f"{conversation_context}\nUser: {user_question}\nGrahaVaani AI:"

    try:
        return _generate_with_fallback(
            contents=full_prompt,
            system_instruction=system_instruction,
            temperature=0.7,
        )
    except Exception:
        return "सध्या सर्व्हरवर खूप गर्दी (High Traffic) असल्यामुळे उत्तर मिळण्यास विलंब होत आहे. कृपया १० सेकंदांनी पुन्हा प्रयत्न करा."


def generate_daily_horoscope_text(user_profile):
    """
    दररोजचे वैयक्तिक राशिभविष्य तयार करण्यासाठी.
    """
    today_str = datetime.now().strftime("%d %B %Y")
    kundali = user_profile.get("kundali_data", {})

    prompt = f"""
    Generate a concise, personalized Daily Rashibhavishya (Horoscope) for {today_str} in Marathi (with English terms in brackets where helpful).
    User: {user_profile.get('full_name')}
    Lagna: {kundali.get('lagna')}
    Chandra Rashi: {kundali.get('chandra_rashi')}
    Nakshatra: {kundali.get('nakshatra')}

    Include strictly in 4 short bullet points:
    1. आजचा दिवस आणि करिअर/अभ्यास (Day & Career)
    2. आर्थिक व कौटुंबिक स्थिती (Finance & Family)
    3. आरोग्य व मानसिक स्थिती (Health & Mind)
    4. आजचा शुभ रंग आणि शुभ अंक (Lucky Color & Number)
    """

    try:
        return _generate_with_fallback(contents=prompt, temperature=0.6)
    except Exception:
        return "आजचा दिवस सकारात्मक राहील. महत्त्वाची कामे नियोजनबद्ध पद्धतीने पूर्ण करा. शुभ रंग: पांढरा | शुभ अंक: १"


def generate_compatibility_analysis(person1_profile, partner_name, partner_kundali, match_result):
    """
    गुण मिलन निकालानुसार सकारात्मक बाजू, संभाव्य दोष (नाडी, भकूट, गण, मंगळ) आणि उपाय यांचे सखोल विश्लेषण.
    """
    p1_kundali = person1_profile.get("kundali_data", {})
    prompt = f"""
    You are 'GrahaVaani AI', an expert Vedic Astrologer specializing in Kundali Matching (Ashtakoota Gun Milan).
    Analyze the marriage compatibility between the two individuals below and provide a clear, balanced, and practical report in **Marathi** (with key Vedic terms in brackets):

    Person 1: {person1_profile.get('full_name')}
    - Chandra Rashi: {p1_kundali.get('chandra_rashi')}
    - Nakshatra: {p1_kundali.get('nakshatra')}
    - Lagna: {p1_kundali.get('lagna')}
    - Manglik: {p1_kundali.get('is_manglik')}

    Person 2: {partner_name}
    - Chandra Rashi: {partner_kundali.get('chandra_rashi')}
    - Nakshatra: {partner_kundali.get('nakshatra')}
    - Lagna: {partner_kundali.get('lagna')}
    - Manglik: {partner_kundali.get('is_manglik')}

    Ashtakoota Score: {match_result.get('score')} / {match_result.get('max_score')} ({match_result.get('status')})

    Please structure the response strictly into these 4 clear sections using Markdown headings:
    ### १. सकारात्मक बाजू (Positive Strengths & Harmony)
    - Explain what works well between their Rashis, Nakshatras, mental compatibility, and family harmony if they marry.

    ### २. संभाव्य आव्हाने व नकारात्मक बाजू (Challenges & Risks if Compatibility is Low)
    - Clearly explain what difficulties could arise in married life (e.g., communication gaps, ego clashes, health/finance stress, or emotional differences) based on their score and planetary match.

    ### ३. कुंडलीतील प्रमुख दोष तपासणी (Dosha Check: नाडी, भकूट, गण व मंगळ दोष)
    - Check and explain whether Nadi Dosha (नाडी दोष), Bhakoot Dosha (भकूट दोष), Gana Dosha (गण दोष), or Manglik Dosha (मंगळ दोष) is present or cancelled (परिहार), and what its real impact is.

    ### ४. वैदिक उपाय आणि सल्ला (Practical & Vedic Remedies)
    - Give constructive, reassuring Vedic remedies (mantras, charity, mutual understanding tips) so they can build a happy marriage even if the score is moderate or low.
    """

    try:
        return _generate_with_fallback(contents=prompt, temperature=0.6)
    except Exception:
        return (
            "### १. सकारात्मक बाजू\nदोघांच्या राशी आणि नक्षत्रांच्या आधारे परस्पर समजूतदारपणा आणि संवादातून नाते दृढ होऊ शकते.\n\n"
            "### २. संभाव्य आव्हाने\nकमी गुण असल्यास वैचारिक मतभेद किंवा रागावर नियंत्रण न राहिल्यास तणाव निर्माण होऊ शकतो.\n\n"
            "### ३. दोष तपासणी\nनाडी, भकूट आणि मंगळ दोषाची सखोल तपासणी तज्ज्ञांकडून करून घेणे हिताचे ठरेल.\n\n"
            "### ४. वैदिक उपाय\nविवाहापूर्वी श्री गणेश व कुलदैवताची उपासना करावी आणि एकमेकांशी स्पष्ट संवाद ठेवावा."
        )