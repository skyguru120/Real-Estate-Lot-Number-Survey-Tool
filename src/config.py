from pathlib import Path

from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
CLIENT_GOOGLE_MAPS_URL = os.getenv("CLIENT_GOOGLE_MAPS_URL", "")

ZENRIN_API_KEY = os.getenv("ZENRIN_API_KEY", "")
ZENRIN_CLIENT_ID = os.getenv("ZENRIN_CLIENT_ID", "")
ZENRIN_CLIENT_SECRET = os.getenv("ZENRIN_CLIENT_SECRET", "")
ZENRIN_API_BASE = os.getenv("ZENRIN_API_BASE", "https://test-web.zmaps-api.com")
ZENRIN_AUTH_BASE = os.getenv("ZENRIN_AUTH_BASE", "https://test-auth.zmaps-api.com")
ZENRIN_SEARCH_RADIUS_M = int(os.getenv("ZENRIN_SEARCH_RADIUS_M", "50"))
ZENRIN_SALES_SUPPORT_URL = os.getenv("ZENRIN_SALES_SUPPORT_URL", "")
ZENRIN_SALES_SUPPORT_USER = os.getenv("ZENRIN_SALES_SUPPORT_USER", "")
ZENRIN_SALES_SUPPORT_PASSWORD = os.getenv("ZENRIN_SALES_SUPPORT_PASSWORD", "")

OUTPUT_DIR = BASE_DIR / os.getenv("OUTPUT_DIR", "output")
DATA_DIR = BASE_DIR / "data"
TEMPLATE_PATH = BASE_DIR / "templates" / "chiban_report.docx"
DB_PATH = DATA_DIR / "history.db"

ZENRIN_MOCK_MODE = not bool(ZENRIN_API_KEY and ZENRIN_CLIENT_ID and ZENRIN_CLIENT_SECRET)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
