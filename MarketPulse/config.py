"""
config.py - All application settings live here.

The charge slabs below are ILLUSTRATIVE ONLY. They are NOT real bank tariffs.
Change them freely to experiment with the simulator.
"""
import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Render sets RENDER=true on its servers; treat that (or APP_ENV=production) as production.
IS_PRODUCTION = os.environ.get("RENDER") == "true" or os.environ.get("APP_ENV") == "production"


class Config:
    # Secret key signs the session cookie. In production it must come from the
    # environment: a random per-process key would break logins across gunicorn
    # workers and log everyone out on every deploy.
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        if IS_PRODUCTION:
            raise RuntimeError("SECRET_KEY environment variable must be set in production.")
        SECRET_KEY = secrets.token_hex(32)

    # SQLite database file. Override with DATABASE_PATH (e.g. a Render persistent
    # disk such as /var/data/marketpulse.db) so data survives redeploys.
    DATABASE = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "instance", "marketpulse.db")

    # Session cookie safety settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PRODUCTION  # Render serves over HTTPS

    # When the app runs inside an embedded preview (an iframe on another site),
    # browsers only send the cookie if SameSite=None and Secure are set.
    if os.environ.get("EMBEDDED_PREVIEW") == "1":
        SESSION_COOKIE_SAMESITE = "None"
        SESSION_COOKIE_SECURE = True


# ---------------------------------------------------------------------------
# Business rules (illustrative, configurable)
# ---------------------------------------------------------------------------

RTGS_MINIMUM_AMOUNT = 200000  # Rs 2,00,000
MAX_TRANSFER_AMOUNT = 100000000  # Rs 10 crore simulator cap per transfer
GST_RATE = 0.18               # Illustrative 18% GST on simulated charges

# SIP calculator input bounds
SIP_MIN_MONTHLY = 100
SIP_MAX_MONTHLY = 10000000    # Rs 1 crore per month
SIP_MIN_RATE = 0.1
SIP_MAX_RATE = 50.0           # % per year
SIP_MIN_YEARS = 1
SIP_MAX_YEARS = 50

# Each slab: (upper_limit_inclusive, charge_in_rupees). None = no upper limit.
RTGS_CHARGE_SLABS = [
    (500000, 25.00),   # Rs 2,00,000 to Rs 5,00,000
    (None, 50.00),     # Above Rs 5,00,000
]

NEFT_CHARGE_SLABS = [
    (10000, 2.50),     # Up to Rs 10,000
    (100000, 5.00),    # Rs 10,001 to Rs 1,00,000
    (200000, 15.00),   # Rs 1,00,001 to Rs 2,00,000
    (None, 25.00),     # Above Rs 2,00,000
]
