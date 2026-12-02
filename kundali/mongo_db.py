import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["grahavaani_db"]

# Collections
kundali_profiles = db["kundali_profiles"]
chat_history = db["chat_history"]
daily_horoscopes = db["daily_horoscopes"]

# Indexes
kundali_profiles.create_index("user_id", unique=True)
chat_history.create_index("user_id")
daily_horoscopes.create_index([("user_id", 1), ("date", 1)], unique=True)