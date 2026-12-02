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
    """Authentic Vedic Ashtakoota Gun Milan (36 Points across all 8 Kootas)"""
    n1 = person1_data["nakshatra_index"]  # 0 to 26
    n2 = person2_data["nakshatra_index"]  # 0 to 26
    r1 = person1_data["rashi_index"]      # 0 to 11
    r2 = person2_data["rashi_index"]      # 0 to 11

    # 1. Varna Koota (Max 1) - 0:Brahmin, 1:Kshatriya, 2:Vaishya, 3:Shudra
    rashi_varna = [1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0]
    varna_score = 1 if rashi_varna[r1] <= rashi_varna[r2] else 0

    # 2. Vashya Koota (Max 2)
    rashi_vashya = [0, 0, 1, 2, 3, 1, 1, 4, 0, 2, 1, 2]
    if rashi_vashya[r1] == rashi_vashya[r2]:
        vashya_score = 2
    elif {rashi_vashya[r1], rashi_vashya[r2]} in [{0, 1}, {1, 2}]:
        vashya_score = 1
    else:
        vashya_score = 0.5

    # 3. Tara Koota (Max 3)
    tara1 = ((n2 - n1) % 27) % 9
    tara2 = ((n1 - n2) % 27) % 9
    bad_taras = {2, 4, 6}
    if tara1 not in bad_taras and tara2 not in bad_taras:
        tara_score = 3
    elif tara1 not in bad_taras or tara2 not in bad_taras:
        tara_score = 1.5
    else:
        tara_score = 0

    # 4. Yoni Koota (Max 4)
    nak_yoni = [0, 1, 2, 3, 3, 4, 5, 2, 5, 6, 6, 7, 8, 9, 8, 9, 10, 10, 4, 11, 12, 11, 13, 0, 13, 7, 1]
    enemy_yonis = [{0, 8}, {1, 13}, {2, 11}, {3, 12}, {4, 10}, {5, 6}, {7, 9}]
    y1, y2 = nak_yoni[n1], nak_yoni[n2]
    if y1 == y2:
        yoni_score = 4
    elif {y1, y2} in enemy_yonis:
        yoni_score = 0
    else:
        yoni_score = 2

    # 5. Graha Maitri (Max 5)
    rashi_lord = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
    friends = {
        "Sun": {"Moon", "Mars", "Jupiter"},
        "Moon": {"Sun", "Mercury"},
        "Mars": {"Sun", "Moon", "Jupiter"},
        "Mercury": {"Sun", "Venus"},
        "Jupiter": {"Sun", "Moon", "Mars"},
        "Venus": {"Mercury", "Saturn"},
        "Saturn": {"Mercury", "Venus"},
    }
    l1, l2 = rashi_lord[r1], rashi_lord[r2]
    if l1 == l2:
        maitri_score = 5
    elif l2 in friends[l1] and l1 in friends[l2]:
        maitri_score = 5
    elif l2 in friends[l1] or l1 in friends[l2]:
        maitri_score = 4
    else:
        maitri_score = 1

    # 6. Gana Koota (Max 6)
    nak_gana = [0, 1, 2, 1, 0, 1, 0, 0, 2, 2, 1, 1, 0, 2, 0, 2, 0, 2, 2, 1, 1, 0, 2, 2, 1, 1, 0]
    g1, g2 = nak_gana[n1], nak_gana[n2]
    if g1 == g2:
        gana_score = 6
    elif {g1, g2} == {0, 1}:
        gana_score = 5
    elif {g1, g2} == {1, 2}:
        gana_score = 1
    else:
        gana_score = 0

    # 7. Bhakoot Koota (Max 7)
    r_diff = ((r2 - r1) % 12) + 1
    if r_diff in [2, 12, 5, 9, 6, 8]:
        bhakoot_score = 0
    else:
        bhakoot_score = 7

    # 8. Nadi Koota (Max 8)
    nak_nadi = [0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2]
    nadi_score = 0 if nak_nadi[n1] == nak_nadi[n2] else 8

    total_score = round(
        varna_score + vashya_score + tara_score + yoni_score
        + maitri_score + gana_score + bhakoot_score + nadi_score,
        1
    )

    if total_score >= 25:
        status = "Uttam Milan (Highly Compatible)"
    elif total_score >= 18:
        status = "Madhyam Milan (Good Compatibility)"
    else:
        status = "Needs Careful Consideration (Low Gunas)"

    return {
        "score": total_score,
        "max_score": 36,
        "status": status,
        "person1_rashi": person1_data["chandra_rashi"],
        "person2_rashi": person2_data["chandra_rashi"],
        "person1_nakshatra": person1_data["nakshatra"],
        "person2_nakshatra": person2_data["nakshatra"],
        "breakdown": {
            "Varna": varna_score,
            "Vashya": vashya_score,
            "Tara": tara_score,
            "Yoni": yoni_score,
            "Graha Maitri": maitri_score,
            "Gana": gana_score,
            "Bhakoot": bhakoot_score,
            "Nadi": nadi_score,
        }
    }