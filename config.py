import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "marketpulse-development-key"
    )

    DATABASE_NAME = "marketpulse.db"
    DEBUG = True