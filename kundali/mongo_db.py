import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["grahavaani_db"]

# Collections
users_collection = db["users"]
kundali_profiles = db["kundali_profiles"]
chat_history = db["chat_history"]
daily_horoscopes = db["daily_horoscopes"]

# Clean up legacy user_id indexes if they exist (prevents DuplicateKeyError when inserting username-based records)
for col, idx_name in [
    (kundali_profiles, "user_id_1"),
    (daily_horoscopes, "user_id_1_date_1"),
]:
    if idx_name in col.index_information():
        col.drop_index(idx_name)

# Indexes aligned with username-based queries
users_collection.create_index("username_key", unique=True)
kundali_profiles.create_index("username", unique=True, sparse=True)
chat_history.create_index("username")
daily_horoscopes.create_index([("username", 1), ("date", 1)], unique=True, sparse=True)