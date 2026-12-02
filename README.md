# 🪐 GrahaVaani AI — Vedic Astrology & Kundali Intelligence Platform

**GrahaVaani AI** is a full-stack Vedic astrology web application built with **Django**, **Swiss Ephemeris (`pyswisseph`)**, **MongoDB Atlas**, and **Google Gemini AI**. It computes authentic sidereal birth charts (Lahiri Ayanamsa), generates dual North & South Indian Kundali charts, performs 36-point Ashtakoota Gun Milan with AI dosha diagnostics, and provides a context-aware AI Vedic Astrologer chat assistant in Marathi and English.

🔗 **Live Demo:** [https://grahavaani-ai.onrender.com](https://grahavaani-ai.onrender.com)  
👨‍💻 **Developer:** Sanket Babasaheb Khapake ([GitHub](https://github.com/san7499) | [LinkedIn](https://www.linkedin.com/in/sanket-khapake/))

---

## ✨ Key Features

- **Authentic Vedic Kundali Engine (`pyswisseph`):**
  - Calculates exact planetary longitudes, Lagna (Ascendant), Chandra Rashi (Moon Sign), Janma Nakshatra (with Pada), and Manglik Dosha status using Sidereal Lahiri Ayanamsa and geocoded birth coordinates (`geopy`).
- **Dual Visual Birth Charts & Print/PDF Export:**
  - Renders dynamic **North Indian (Diamond)** and **South Indian (Rashi Grid)** Kundali charts directly in the dashboard with clean A4 print/PDF stylesheet support.
- **Ashtakoota Gun Milan (36-Point Compatibility) + AI Dosha Report:**
  - Evaluates all 8 Kootas (*Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi*) and generates a structured AI report covering relationship strengths, potential challenges, dosha checks (*Nadi, Bhakoot, Gana, Manglik*), and Vedic remedies.
- **Context-Aware AI Astrologer Chat:**
  - Real-time conversational AI powered by Google Gemini with automatic multi-model fallback, grounded strictly in the user's natal chart and chat history.
- **Daily Panchang, Specials & Personalized Rashibhavishya:**
  - Displays live Tithi, Nakshatra, Abhijit Muhurat, Rahu Kaal, daily deity/mantra recommendations, and cached daily horoscopes.
- **Bilingual UI (Marathi & English) & Persistent Cloud Auth:**
  - Instant Marathi/English interface toggle and MongoDB Atlas user credential syncing so accounts persist seamlessly across stateless cloud deployments.

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, Django, Gunicorn, WhiteNoise |
| **Astrology Engine** | `pyswisseph` (Swiss Ephemeris), `geopy` (Nominatim Geocoding) |
| **AI & LLM** | Google GenAI SDK (`google-genai`), Gemini Flash / Pro Models |
| **Database** | MongoDB Atlas (`pymongo`) + Django Auth |
| **Frontend** | HTML5, CSS3, Bootstrap 5, Bootstrap Icons, SVG Charts, Marked.js |
| **Deployment** | Render Cloud |

---

## 📂 Project Structure

```text
GrahaVaani/
├── grahavaani/              # Django project settings, URLs, WSGI
├── kundali/                 # Core astrology & AI application
│   ├── astro_engine.py      # Swiss Ephemeris Kundali, Panchang & 8-Koota Gun Milan
│   ├── ai_service.py        # Gemini AI Astrologer, Daily Horoscope & Compatibility Analysis
│   ├── panchang_service.py  # Daily Specials, Deity, Mantra & Rahu Kaal logic
│   ├── mongo_db.py          # MongoDB Atlas connection, collections & index setup
│   ├── views.py             # Auth sync, Onboarding, Dashboard, Chat API & Gun Milan views
│   └── urls.py              # App route definitions
├── templates/               # Bilingual HTML templates (base, dashboard, compatibility, chat, etc.)
├── manage.py
├── requirements.txt
└── README.md