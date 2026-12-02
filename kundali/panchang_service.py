from datetime import datetime
import math

RASHIS = [
    "Mesha (Aries)", "Vrishabha (Taurus)", "Mithuna (Gemini)",
    "Karka (Cancer)", "Simha (Leo)", "Kanya (Virgo)",
    "Tula (Libra)", "Vrishchika (Scorpio)", "Dhanu (Sagittarius)",
    "Makara (Capricorn)", "Kumbha (Aquarius)", "Meena (Pisces)"
]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta",
    "Shatataraka", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

TITHIS = [
    "प्रतिपदा (Pratipada)", "द्वितीया (Dwitiya)", "तृतीया (Tritiya)",
    "चतुर्थी (Chaturthi)", "पञ्चमी (Panchami)", "षष्ठी (Shashthi)",
    "सप्तमी (Saptami)", "अष्टमी (Ashtami)", "नवमी (Navami)",
    "दशमी (Dashami)", "एकादशी (Ekadashi)", "द्वादशी (Dwadashi)",
    "त्रयोदशी (Trayodashi)", "चतुर्दशी (Chaturdashi)", "पौर्णिमा (Purnima)",
    "प्रतिपदा (Pratipada)", "द्वितीया (Dwitiya)", "तृतीया (Tritiya)",
    "चतुर्थी (Chaturthi)", "पञ्चमी (Panchami)", "षष्ठी (Shashthi)",
    "सप्तमी (Saptami)", "अष्टमी (Ashtami)", "नवमी (Navami)",
    "दशमी (Dashami)", "एकादशी (Ekadashi)", "द्वादशी (Dwadashi)",
    "त्रयोदशी (Trayodashi)", "चतुर्दशी (Chaturdashi)", "अमावस्या (Amavasya)"
]


def _get_julian_day(dt):
    year, month = dt.year, dt.month
    day = dt.day + (dt.hour + dt.minute / 60.0 + dt.second / 3600.0) / 24.0
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100)
    b = 2 - a + math.floor(a / 4)
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5


def get_today_panchang():
    """
    आजचे दैनिक पंचांग (तिथी, नक्षत्र, चंद्र राशी, आणि शुभ मुहूर्त) तयार करते.
    """
    now = datetime.now()
    jd = _get_julian_day(now)
    days_since_j2000 = jd - 2451545.0

    # Lahiri Ayanamsa approximation
    ayanamsa = 23.85 + (days_since_j2000 / 36525.0) * 1.396

    # Mean tropical longitudes of Sun & Moon
    sun_trop = (280.460 + 0.9856474 * days_since_j2000) % 360
    moon_trop = (218.316 + 13.176396 * days_since_j2000) % 360

    # Sidereal (Nirayana) longitudes
    sun_sid = (sun_trop - ayanamsa) % 360
    moon_sid = (moon_trop - ayanamsa) % 360

    # Tithi calculation (12 degrees per Tithi)
    diff = (moon_sid - sun_sid) % 360
    tithi_index = int(diff // 12) % 30
    paksha = "Shukla Paksha" if tithi_index < 15 else "Krishna Paksha"
    tithi_name = f"{paksha} - {TITHIS[tithi_index]}"

    # Nakshatra calculation (13°20' = 13.3333 degrees per Nakshatra)
    nakshatra_index = int(moon_sid // (360 / 27)) % 27
    nakshatra_name = NAKSHATRAS[nakshatra_index]

    # Moon Rashi calculation (30 degrees per Rashi)
    rashi_index = int(moon_sid // 30) % 12
    moon_rashi_name = RASHIS[rashi_index]

    return {
        "date": now.strftime("%d %b %Y"),
        "day": now.strftime("%A"),
        "tithi": tithi_name,
        "nakshatra": nakshatra_name,
        "moon_rashi": moon_rashi_name,
        "shubh_muhurat": "11:45 AM – 12:35 PM (Abhijit Muhurat)",
        "tithi_index": tithi_index,
    }


def get_daily_specials(user_profile=None):
    """
    आजचा वार आणि विशेष तिथी (एकादशी, संकष्टी चतुर्थी, प्रदोष, पौर्णिमा, अमावस्या)
    यानुसार 'आजचे विशेष (Daily Specials)' तयार करते.
    """
    now = datetime.now()
    weekday = now.strftime("%A")
    panchang = get_today_panchang()
    tithi_idx = panchang["tithi_index"]

    weekly_specials = {
        "Monday": {
            "title": "सोमवार विशेष — भगवान शिव उपासना",
            "deity": "महादेव (भगवान शिव)",
            "mantra": "ॐ नमः शिवाय (१०८ वेळा जप करा)",
            "lucky_color": "पांढरा / क्रीम",
            "special_tip": "आज मानसिक शांततेसाठी शिवलिंगावर जल किंवा दूध अर्पण करा. नवीन प्रवासासाठी दिवस उत्तम आहे.",
            "rahu_kaal": "सकाळी ०७:३० ते ०९:००",
        },
        "Tuesday": {
            "title": "मंगळवार विशेष — श्री गणेश व हनुमान उपासना",
            "deity": "श्री गणेश आणि बजरंगबली",
            "mantra": "ॐ गं गणपतये नमः / हनुमान चालीसा पठण",
            "lucky_color": "भगवा / लाल",
            "special_tip": "आज रखडलेली सरकारी किंवा तांत्रिक कामे मार्गी लावण्यासाठी प्रयत्न करा. रागावर नियंत्रण ठेवा.",
            "rahu_kaal": "दुपारी ०३:०० ते ०४:३०",
        },
        "Wednesday": {
            "title": "बुधवार विशेष — श्री विठ्ठल व बुध ग्रह शांती",
            "deity": "श्री गणेश व भगवान विष्णू",
            "mantra": "ॐ बुं बुधाय नमः",
            "lucky_color": "हिरवा",
            "special_tip": "अभ्यास, कोडिंग, नवीन कौशल्य शिकणे आणि आर्थिक नियोजनासाठी आजचा दिवस अत्यंत शुभ आहे.",
            "rahu_kaal": "दुपारी १२:०० ते ०१:३०",
        },
        "Thursday": {
            "title": "गुरुवार विशेष — श्री दत्तगुरु व स्वामी समर्थ सेवा",
            "deity": "श्री दत्तात्रेय व बृहस्पती (गुरु)",
            "mantra": "दिगंबरा दिगंबरा श्रीपाद वल्लभ दिगंबरा",
            "lucky_color": "पिवळा / सोनेरी",
            "special_tip": "गुरुजनांचा आणि वडीलधाऱ्यांचा आशीर्वाद घ्या. करिअरच्या मोठ्या निर्णयांसाठी दिवस अनुकूल आहे.",
            "rahu_kaal": "दुपारी ०१:३० ते ०३:००",
        },
        "Friday": {
            "title": "शुक्रवार विशेष — श्री महालक्ष्मी व कुलदेवी उपासना",
            "deity": "देवी महालक्ष्मी व संतोषी माता",
            "mantra": "ॐ श्रीं महालक्ष्म्यै नमः",
            "lucky_color": "गुलाबी / पांढरा",
            "special_tip": "घरात स्वच्छता व सुगंधी वातावरण ठेवा. कला, डिझाइन आणि कौटुंबिक आनंदासाठी उत्तम दिवस.",
            "rahu_kaal": "सकाळी १०:३० ते १२:००",
        },
        "Saturday": {
            "title": "शनिवार विशेष — शनिदेव व मारुती स्तोत्र पठण",
            "deity": "शनिदेव आणि श्री हनुमान",
            "mantra": "ॐ शं शनैश्चराय नमः",
            "lucky_color": "निळा / काळा",
            "special_tip": "गरजू व्यक्तींना मदत करा. शिस्तबद्ध पद्धतीने काम केल्यास कष्टाचे पूर्ण फळ मिळेल.",
            "rahu_kaal": "सकाळी ०९:०० ते १०:३०",
        },
        "Sunday": {
            "title": "रविवार विशेष — सूर्यदेव अर्घ्य व आरोग्य साधना",
            "deity": "भगवान सूर्य नारायण",
            "mantra": "ॐ घृणि सूर्याय नमः",
            "lucky_color": "नारिंगी / सोनेरी",
            "special_tip": "सकाळी सूर्याला तांब्याच्या कलशातून जल अर्पण करा; आत्मविश्वास आणि नेतृत्वगुण वाढतील.",
            "rahu_kaal": "सायंकाळी ०४:३० ते ०६:००",
        },
    }

    special = weekly_specials.get(weekday, weekly_specials["Monday"]).copy()

    # विशेष तिथी ओळखून शीर्षक अपडेट करणे
    if tithi_idx in (10, 25):
        special["title"] = f"आज विशेष एकादशी व्रत • {special['title']}"
    elif tithi_idx == 18:
        special["title"] = f"आज संकष्टी चतुर्थी विशेष • {special['title']}"
    elif tithi_idx in (12, 27):
        special["title"] = f"आज प्रदोष व्रत विशेष • {special['title']}"
    elif tithi_idx == 14:
        special["title"] = f"आज पौर्णिमा विशेष • {special['title']}"
    elif tithi_idx == 29:
        special["title"] = f"आज अमावस्या विशेष • {special['title']}"

    return special