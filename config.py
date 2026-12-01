import os
from pathlib import Path

from dotenv import load_dotenv


# Project configuration
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from project root
load_dotenv(BASE_DIR / ".env")


# Gemini API configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

PRIMARY_MODEL = os.getenv("GEMINI_MODEL")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL")


# Validate configuration
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

if not PRIMARY_MODEL:
    raise ValueError("GEMINI_MODEL is missing from .env")

if not FALLBACK_MODEL:
    raise ValueError("GEMINI_FALLBACK_MODEL is missing from .env")