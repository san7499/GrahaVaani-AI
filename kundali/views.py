import json
from datetime import datetime
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.http import require_POST

from .mongo_db import kundali_profiles, chat_history, daily_horoscopes, users_collection
from .astro_engine import generate_kundali_data, get_today_panchang, calculate_compatibility
from .panchang_service import get_daily_specials
from .ai_service import (
    ask_ai_astrologer,
    generate_daily_horoscope_text,
    generate_compatibility_analysis,
)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        raw_username = request.POST.get('username', '').strip()
        username_key = raw_username.lower()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        if (
            users_collection.find_one({"username_key": username_key})
            or User.objects.filter(username__iexact=raw_username).exists()
        ):
            return render(request, 'register.html', {'error': 'हे युजरनेम आधीच वापरले आहे.'})

        # Save user permanently in MongoDB Atlas so Render redeploys never wipe logins
        users_collection.insert_one({
            "username": raw_username,
            "username_key": username_key,
            "email": email,
            "password_hash": make_password(password),
            "created_at": datetime.utcnow(),
        })

        user = User.objects.create_user(username=raw_username, email=email, password=password)
        login(request, user)
        return redirect('onboarding')
    return render(request, 'register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        raw_username = request.POST.get('username', '').strip()
        username_key = raw_username.lower()
        password = request.POST.get('password', '')

        user = authenticate(request, username=raw_username, password=password)

        # If SQLite was wiped after a Render restart, restore user from MongoDB Atlas
        if not user:
            mongo_user = users_collection.find_one({"username_key": username_key})
            if mongo_user and check_password(password, mongo_user["password_hash"]):
                user, _ = User.objects.get_or_create(
                    username=mongo_user["username"],
                    defaults={"email": mongo_user.get("email", "")},
                )
                user.set_password(password)
                user.save()

        if user:
            login(request, user)
            return redirect('dashboard')

        return render(request, 'login.html', {'error': 'चुकीचे युजरनेम किंवा पासवर्ड.'})
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def onboarding_view(request):
    """जन्मतारीख, वेळ आणि ठिकाण घेऊन कुंडली तयार करणारे पेज"""
    username = request.user.username
    existing = kundali_profiles.find_one({"username": username})
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        birth_date = request.POST.get('birth_date')  # YYYY-MM-DD
        birth_time = request.POST.get('birth_time')  # HH:MM
        birth_place = request.POST.get('birth_place')
        daily_notif = request.POST.get('daily_notifications') == 'on'

        kundali_data = generate_kundali_data(birth_date, birth_time, birth_place)

        profile_doc = {
            "username": username,
            "user_id": request.user.id,
            "email": request.user.email,
            "full_name": full_name,
            "birth_date": birth_date,
            "birth_time": birth_time,
            "birth_place": birth_place,
            "kundali_data": kundali_data,
            "daily_notifications": daily_notif,
            "updated_at": datetime.utcnow(),
        }

        kundali_profiles.update_one(
            {"username": username},
            {"$set": profile_doc},
            upsert=True,
        )
        # जन्म तपशील बदलल्यास आजचे जुने राशिभविष्य रीसेट करा
        today_str = datetime.now().strftime("%Y-%m-%d")
        daily_horoscopes.delete_one({"username": username, "date": today_str})
        return redirect('dashboard')

    return render(request, 'onboarding.html', {'profile': existing})


@login_required
def dashboard_view(request):
    username = request.user.username
    profile = kundali_profiles.find_one({"username": username})
    if not profile:
        return redirect('onboarding')

    panchang = get_today_panchang()
    daily_specials = get_daily_specials(profile)
    today_str = datetime.now().strftime("%Y-%m-%d")

    # आजचे राशिभविष्य MongoDB मध्ये तपासा; नसल्यास तयार करा
    horoscope_doc = daily_horoscopes.find_one({"username": username, "date": today_str})
    if not horoscope_doc:
        prediction_text = generate_daily_horoscope_text(profile)
        horoscope_doc = {
            "username": username,
            "date": today_str,
            "prediction": prediction_text,
        }
        daily_horoscopes.insert_one(horoscope_doc)

    return render(request, 'dashboard.html', {
        'profile': profile,
        'panchang': panchang,
        'daily_specials': daily_specials,
        'horoscope': horoscope_doc['prediction'],
    })


@login_required
def chat_view(request):
    username = request.user.username
    profile = kundali_profiles.find_one({"username": username})
    if not profile:
        return redirect('onboarding')

    messages = list(chat_history.find({"username": username}).sort("timestamp", 1))
    return render(request, 'chat.html', {
        'profile': profile,
        'messages': messages,
    })


@login_required
@require_POST
def chat_api(request):
    """AJAX API for real-time Chat with Kundali"""
    username = request.user.username
    profile = kundali_profiles.find_one({"username": username})
    if not profile:
        return JsonResponse({'error': 'Profile not found'}, status=404)

    data = json.loads(request.body)
    user_msg = data.get('message', '').strip()
    if not user_msg:
        return JsonResponse({'error': 'Empty message'}, status=400)

    # युजरचा मेसेज MongoDB मध्ये सेव्ह करा
    chat_history.insert_one({
        "username": username,
        "sender": "user",
        "message": user_msg,
        "timestamp": datetime.utcnow(),
    })

    # मागील संभाषण मिळवा
    recent_msgs = list(chat_history.find({"username": username}).sort("timestamp", 1))
    ai_reply = ask_ai_astrologer(profile, recent_msgs, user_msg)

    # AI चे उत्तर MongoDB मध्ये सेव्ह करा
    chat_history.insert_one({
        "username": username,
        "sender": "ai",
        "message": ai_reply,
        "timestamp": datetime.utcnow(),
    })

    return JsonResponse({'reply': ai_reply})


@login_required
def compatibility_view(request):
    """गुण मिलन (Compatibility Checker + Detailed Positive/Negative/Dosha Analysis)"""
    username = request.user.username
    profile = kundali_profiles.find_one({"username": username})
    if not profile:
        return redirect('onboarding')

    result = None
    ai_analysis = None
    partner_name = ""
    partner_date = ""
    partner_time = ""
    partner_place = ""

    if request.method == 'POST':
        partner_name = request.POST.get('partner_name', '').strip()
        partner_date = request.POST.get('partner_date', '')
        partner_time = request.POST.get('partner_time', '')
        partner_place = request.POST.get('partner_place', '').strip()

        partner_kundali = generate_kundali_data(partner_date, partner_time, partner_place)
        result = calculate_compatibility(profile['kundali_data'], partner_kundali)
        result['partner_is_manglik'] = partner_kundali.get('is_manglik', False)
        ai_analysis = generate_compatibility_analysis(profile, partner_name, partner_kundali, result)

    return render(request, 'compatibility.html', {
        'profile': profile,
        'result': result,
        'ai_analysis': ai_analysis,
        'partner_name': partner_name,
        'partner_date': partner_date,
        'partner_time': partner_time,
        'partner_place': partner_place,
    })