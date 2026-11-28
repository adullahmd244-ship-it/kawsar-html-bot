import os

# ================= TELEGRAM CONFIG =================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9068567586:AAGOXBKBDESKm2US1wBuiI41edq5B65DQ94")
CHANNEL_USERNAME = os.getenv("CHANNEL_USERNAME", "@TC_COMMIUNITY")
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/TC_COMMIUNITY")

# ================= EDGEONE CONFIG =================
EDGEONE_SECRET_ID = os.getenv("EDGEONE_SECRET_ID", "IKID8D71iDVfns5FE0b0B9vUvMhx4zjHbhcL
SecretKey:c0B8uUr34wc6QXedtyqjQgu6HPchnlZC")
EDGEONE_SECRET_KEY = os.getenv("EDGEONE_SECRET_KEY", "IKID8D71iDVfns5FE0b0B9vUvMhx4zjHbhcL
SecretKey:c0B8uUr34wc6QXedtyqjQgu6HPchnlZC")

# আপনার EdgeOne ডিপ্লয়মেন্ট/API এন্ডপয়েন্ট এবং বেস ডোমেইন
EDGEONE_API_URL = os.getenv("EDGEONE_API_URL", "https://api.edgeone.example.com/v1/deploy")
EDGEONE_BASE_DOMAIN = os.getenv("EDGEONE_BASE_DOMAIN", "edgeone.app")
EDGEONE_PROJECT_PREFIX = os.getenv("EDGEONE_PROJECT_PREFIX", "kaw")
