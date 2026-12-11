from functools import lru_cache

from src.utils import config


@lru_cache(maxsize=1)
def get_supabase():
    """Return one shared Supabase client for the current process."""
    url = config.SUPABASE_URL or config.get_setting("SUPABASE_URL")
    key = config.SUPABASE_KEY or config.get_setting("SUPABASE_KEY")
    if not url:
        raise RuntimeError(
            "Missing SUPABASE_URL. Add it to .env locally or Streamlit Cloud App Secrets."
        )
    if not key:
        raise RuntimeError(
            "Missing SUPABASE_KEY. Add it to .env locally or Streamlit Cloud App Secrets."
        )
    from supabase import create_client

    return create_client(url, key)
