import json
from datetime import datetime
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from .mongo_db import kundali_profiles, chat_history, daily_horoscopes
from .astro_engine import generate_kundali_data, get_today_panchang, calculate_compatibility
from .panchang_service import get_daily_specials
from .ai_service import ask_ai_astrologer, generate_daily_horoscope_text


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username').strip()
        email = request.POST.get('email').strip()
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            return render(request, 'register.html', {'error': 'हे युजरनेम आधीच वापरले आहे.'})

        user = User.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        return redirect('onboarding')
    return render(request, 'register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username').strip()
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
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
            "updated_at": datetime.utcnow()
        }

        kundali_profiles.update_one(
            {"username": username},
            {"$set": profile_doc},
            upsert=True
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
            "prediction": prediction_text
        }
        daily_horoscopes.insert_one(horoscope_doc)

    return render(request, 'dashboard.html', {
        'profile': profile,
        'panchang': panchang,
        'daily_specials': daily_specials,
        'horoscope': horoscope_doc['prediction']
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
        'messages': messages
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
        "timestamp": datetime.utcnow()
    })

    # मागील संभाषण मिळवा
    recent_msgs = list(chat_history.find({"username": username}).sort("timestamp", 1))
    ai_reply = ask_ai_astrologer(profile, recent_msgs, user_msg)

    # AI चे उत्तर MongoDB मध्ये सेव्ह करा
    chat_history.insert_one({
        "username": username,
        "sender": "ai",
        "message": ai_reply,
        "timestamp": datetime.utcnow()
    })

    return JsonResponse({'reply': ai_reply})


@login_required
def compatibility_view(request):
    """गुण मिलन (Compatibility Checker)"""
    username = request.user.username
    profile = kundali_profiles.find_one({"username": username})
    if not profile:
        return redirect('onboarding')

    result = None
    partner_name = ""
    if request.method == 'POST':
        partner_name = request.POST.get('partner_name')
        p_date = request.POST.get('partner_date')
        p_time = request.POST.get('partner_time')
        p_place = request.POST.get('partner_place')

        partner_kundali = generate_kundali_data(p_date, p_time, p_place)
        result = calculate_compatibility(profile['kundali_data'], partner_kundali)

    return render(request, 'compatibility.html', {
        'profile': profile,
        'result': result,
        'partner_name': partner_name
    })