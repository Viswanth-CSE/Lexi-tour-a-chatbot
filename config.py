import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "tourism.db")


OPENWEATHER_API_KEY = "552b399832480b3ce6fa7f0c0d0c68f5"

GEOAPIFY_API_KEY = "af9fc8b853374f1fbe543d6c4e13ea86"




USER_AGENT = "multilingual-tourism-bot/1.0 (contact: student@example.com)"
DEFAULT_CITY = "Chennai"
