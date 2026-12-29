
import os

from dotenv import load_dotenv
from supabase import create_client, Client


# Load environment variables from Backend/.env
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")


def get_supabase_client() -> Client:
    if not SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL is missing from .env")

    if not SUPABASE_SECRET_KEY:
        raise RuntimeError("SUPABASE_SECRET_KEY is missing from .env")

    return create_client(
        SUPABASE_URL,
        SUPABASE_SECRET_KEY
    )


supabase = get_supabase_client()
