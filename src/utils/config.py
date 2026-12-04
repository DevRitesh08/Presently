import os

from dotenv import load_dotenv

# Missing .env is fine at import time; load_dotenv() is a no-op then.
load_dotenv()

SUPABASE_URL: str = (os.getenv("SUPABASE_URL") or "").strip()
SUPABASE_KEY: str = (os.getenv("SUPABASE_KEY") or "").strip()
APP_TZ: str = (os.getenv("APP_TZ") or "Asia/Kolkata").strip()
APP_DOMAIN: str = (os.getenv("APP_DOMAIN") or "http://localhost:8501").strip().rstrip("/")
ENCODER_BACKEND: str = (os.getenv("ENCODER_BACKEND") or "insightface").strip().lower()
