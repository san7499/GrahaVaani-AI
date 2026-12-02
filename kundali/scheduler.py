from datetime import datetime
from django.core.mail import send_mail
from django.conf import settings
from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore

from .mongo_db import kundali_profiles, daily_horoscopes
from .ai_service import generate_daily_horoscope_text


def send_daily_rashibhavishya_emails():
    """दररोज सकाळी ७:०० वाजता सर्व पात्र युजर्सना राशिभविष्य ईमेल करणारे फंक्शन"""
    today_str = datetime.now().strftime("%Y-%m-%d")
    display_date = datetime.now().strftime("%d %B %Y")

    users = kundali_profiles.find({"daily_notifications": True})

    for profile in users:
        user_id = profile.get("user_id")
        email = profile.get("email")
        name = profile.get("full_name", "User")

        if not email:
            continue

        # आजचे राशिभविष्य आधीच तयार आहे का तपासा
        horoscope_doc = daily_horoscopes.find_one({"user_id": user_id, "date": today_str})
        if not horoscope_doc:
            prediction_text = generate_daily_horoscope_text(profile)
            horoscope_doc = {
                "user_id": user_id,
                "date": today_str,
                "prediction": prediction_text
            }
            daily_horoscopes.insert_one(horoscope_doc)
        else:
            prediction_text = horoscope_doc["prediction"]

        subject = f"✨ GrahaVaani AI – आजचे राशिभविष्य ({display_date})"
        body = (
            f"नमस्कार {name},\n\n"
            f"तुमच्या चंद्र राशी ({profile.get('kundali_data', {}).get('chandra_rashi', '')}) नुसार आजचे वैयक्तिक राशिभविष्य खालीलप्रमाणे आहे:\n\n"
            f"{prediction_text}\n\n"
            f"तुमच्या कुंडलीबद्दल अधिक प्रश्न विचारण्यासाठी GrahaVaani AI ला भेट द्या.\n"
            f"शुभ दिवस!\n"
            f"— टीम GrahaVaani AI"
        )

        try:
            send_mail(
                subject,
                body,
                settings.EMAIL_HOST_USER,
                [email],
                fail_silently=False,
            )
            print(f"[GrahaVaani Scheduler] Email sent to {email}")
        except Exception as e:
            print(f"[GrahaVaani Scheduler] Failed to send email to {email}: {e}")


def start_scheduler():
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    scheduler.add_jobstore(DjangoJobStore(), "default")

    # दररोज सकाळी ७:०० वाजता रन होईल
    scheduler.add_job(
        send_daily_rashibhavishya_emails,
        trigger="cron",
        hour=7,
        minute=0,
        id="daily_rashibhavishya_job",
        max_instances=1,
        replace_existing=True,
    )
    scheduler.start()
    print("GrahaVaani Daily Rashibhavishya Scheduler Started...")