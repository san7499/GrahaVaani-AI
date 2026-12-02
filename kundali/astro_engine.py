import swisseph as swe
from geopy.geocoders import Nominatim
from datetime import datetime, timedelta

RASHIS = [
    "Mesha (Aries)", "Vrishabha (Taurus)", "Mithuna (Gemini)", "Karka (Cancer)",
    "Simha (Leo)", "Kanya (Virgo)", "Tula (Libra)", "Vrishchika (Scorpio)",
    "Dhanu (Sagittarius)", "Makara (Capricorn)", "Kumbha (Aquarius)", "Meena (Pisces)"
]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatataraka",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

TITHIS = [
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima / Amavasya"
]

PLANETS = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS,
    "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE
}


def get_coordinates(place_name):
    try:
        geolocator = Nominatim(user_agent="grahavaani_app_v1")
        location = geolocator.geocode(place_name, timeout=5)
        if location:
            return round(location.latitude, 4), round(location.longitude, 4)
    except Exception:
        pass
    return 18.5204, 73.8567  # Default: Pune


def generate_kundali_data(birth_date_str, birth_time_str, place_name):
    lat, lon = get_coordinates(place_name)
    dt_ist = datetime.strptime(f"{birth_date_str} {birth_time_str}", "%Y-%m-%d %H:%M")
    dt_utc = dt_ist - timedelta(hours=5, minutes=30)

    decimal_hour = dt_utc.hour + (dt_utc.minute / 60.0)
    jd = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, decimal_hour)

    swe.set_sid_mode(swe.SIDM_LAHIRI)
    ayanamsa = swe.get_ayanamsa(jd)

    # १. लग्न (Ascendant)
    cusps, ascmc = swe.houses(jd, lat, lon, b'P')
    lagna_deg = (ascmc[0] - ayanamsa) % 360
    lagna_num = int(lagna_deg // 30)
    lagna_rashi = RASHIS[lagna_num]

    # २. ग्रह स्थिती (राशी, अंश आणि भाव / House क्रमांकासह)
    planetary_positions = {}
    moon_deg = 0
    for name, planet_id in PLANETS.items():
        pos, _ = swe.calc_ut(jd, planet_id, swe.FLG_SIDEREAL)
        deg = pos[0] % 360
        if name == "Moon":
            moon_deg = deg
        rashi_idx = int(deg // 30)
        house_num = ((rashi_idx - lagna_num) % 12) + 1
        planetary_positions[name] = {
            "rashi": RASHIS[rashi_idx],
            "rashi_num": rashi_idx + 1,
            "house": house_num,
            "degree": round(deg % 30, 2)
        }

    rahu_deg = (swe.calc_ut(jd, swe.MEAN_NODE, swe.FLG_SIDEREAL)[0][0]) % 360
    ketu_deg = (rahu_deg + 180) % 360
    ketu_rashi_idx = int(ketu_deg // 30)
    planetary_positions["Ketu"] = {
        "rashi": RASHIS[ketu_rashi_idx],
        "rashi_num": ketu_rashi_idx + 1,
        "house": ((ketu_rashi_idx - lagna_num) % 12) + 1,
        "degree": round(ketu_deg % 30, 2)
    }

    # ३. चंद्र राशी आणि नक्षत्र
    chandra_rashi = RASHIS[int(moon_deg // 30)]
    nakshatra_idx = int(moon_deg // (360 / 27))
    nakshatra = NAKSHATRAS[nakshatra_idx]
    pada = int((moon_deg % (360 / 27)) // (360 / 108)) + 1

    # मंगळिक तपासणी (लग्न, ४, ७, ८, १२ व्या घरात मंगळ असल्यास)
    mars_house = planetary_positions["Mars"]["house"]
    is_manglik = mars_house in [1, 4, 7, 8, 12]

    return {
        "place": place_name,
        "coordinates": {"lat": lat, "lon": lon},
        "lagna": lagna_rashi,
        "lagna_num": lagna_num + 1,
        "chandra_rashi": chandra_rashi,
        "nakshatra": f"{nakshatra} (Pada {pada})",
        "nakshatra_index": nakshatra_idx,
        "rashi_index": int(moon_deg // 30),
        "is_manglik": is_manglik,
        "planets": planetary_positions
    }


def get_today_panchang():
    """डॅशबोर्डवर आजचा पंचांग दाखवण्यासाठी"""
    now_ist = datetime.utcnow() + timedelta(hours=5, minutes=30)
    dt_utc = now_ist - timedelta(hours=5, minutes=30)
    jd = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour + dt_utc.minute / 60.0)
    swe.set_sid_mode(swe.SIDM_LAHIRI)

    sun_deg = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360
    moon_deg = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)[0][0] % 360

    diff = (moon_deg - sun_deg) % 360
    paksha = "Shukla Paksha" if diff < 180 else "Krishna Paksha"
    tithi_idx = int((diff % 180) // 12)
    tithi = f"{paksha} - {TITHIS[tithi_idx]}"

    nakshatra = NAKSHATRAS[int(moon_deg // (360 / 27))]
    moon_rashi = RASHIS[int(moon_deg // 30)]

    return {
        "date": now_ist.strftime("%d %B %Y"),
        "day": now_ist.strftime("%A"),
        "tithi": tithi,
        "nakshatra": nakshatra,
        "moon_rashi": moon_rashi,
        "shubh_muhurat": "11:45 AM – 12:35 PM (Abhijit Muhurat)"
    }


def calculate_compatibility(person1_data, person2_data):
    """गुण मिलन (Ashtakoota Basic Score out of 36)"""
    n1 = person1_data["nakshatra_index"]
    n2 = person2_data["nakshatra_index"]
    r1 = person1_data["rashi_index"]
    r2 = person2_data["rashi_index"]

    # Tara & Maitri आधारित गणना (36 पैकी गुण)
    tara_diff = (n2 - n1) % 9
    rashi_diff = abs(r1 - r2)

    base_score = 18
    if tara_diff in [1, 3, 5, 7]:
        base_score += 8
    elif tara_diff == 0:
        base_score += 5

    if rashi_diff in [0, 2, 4, 6, 8, 10]:
        base_score += 7
    else:
        base_score += 2

    total_score = min(base_score, 35)
    status = "Uttam Milan (Highly Compatible)" if total_score >= 25 else (
        "Madhyam Milan (Good Compatibility)" if total_score >= 18 else "Needs Careful Consideration"
    )

    return {
        "score": total_score,
        "max_score": 36,
        "status": status,
        "person1_rashi": person1_data["chandra_rashi"],
        "person2_rashi": person2_data["chandra_rashi"],
        "person1_nakshatra": person1_data["nakshatra"],
        "person2_nakshatra": person2_data["nakshatra"]
    }