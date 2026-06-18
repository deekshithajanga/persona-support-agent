import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
CHROMA_DB_DIR = "./chroma_db"
DATA_DIR = "./data"
TOP_K_RESULTS = 3
CONFIDENCE_THRESHOLD = 0.40

# Model name - gemini-2.0-flash-lite has more free quota than gemini-2.0-flash
GEMINI_MODEL = "gemini-2.0-flash-lite"

ESCALATION_KEYWORDS = [
    "refund", "lawsuit", "legal", "fraud", "chargeback",
    "billing dispute", "cancel account", "attorney", "court", "duplicate charge"
]
