from functools import lru_cache

from src.utils import config


@lru_cache(maxsize=1)
def get_supabase():
    """Return one shared Supabase client for the current process."""
    if not config.SUPABASE_URL:
        raise RuntimeError("Missing required environment variable: SUPABASE_URL")
    if not config.SUPABASE_KEY:
        raise RuntimeError("Missing required environment variable: SUPABASE_KEY")
    from supabase import create_client

    return create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
