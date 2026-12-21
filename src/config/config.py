"""All Pamo settings in one place. Values are read from environment variables (pamo.env locally,
Render's Environment tab when deployed) at the moment get_config() is called."""
import os
import ssl
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode


class ConfigError(RuntimeError):
    """Raised when required settings are missing or unsafe."""


# ---------------------------------------------------------------- helpers
def _int(env, name, default):
    try:
        return int(env.get(name) or default)
    except ValueError:
        raise ConfigError(f"{name} must be a whole number")


def _decimal(env, name, default):
    try:
        return Decimal(str(env.get(name) or default))
    except InvalidOperation:
        raise ConfigError(f"{name} must be a decimal number like 0.05")


def _bool(env, name, default=False):
    raw = env.get(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


# ------------------------------------------------------- database helpers
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", ""}
VALID_SSL_MODES = {"disable", "require", "verify-full"}


def normalize_database_url(url, sslmode=""):
    """Return (sqlalchemy_url, ssl_mode).
    postgres:// and postgresql:// become postgresql+pg8000://, ?sslmode= is removed
    (pg8000 rejects it) and used as the ssl mode. Remote hosts default to 'require'."""
    if not url:
        return "", "disable"
    parts = urlsplit(url)
    scheme = parts.scheme
    if scheme in ("postgres", "postgresql", "postgresql+psycopg2"):
        scheme = "postgresql+pg8000"
    query = dict(parse_qsl(parts.query))
    mode = (sslmode or query.pop("sslmode", "") or "").strip().lower()
    query.pop("sslmode", None)
    if mode in ("verify-ca", "verify-full"):
        mode = "verify-full"
    elif mode in ("allow", "prefer", "require"):
        mode = "require"
    if not mode:
        mode = "disable" if (parts.hostname or "") in LOCAL_HOSTS else "require"
    if mode not in VALID_SSL_MODES:
        raise ValueError(f"Unsupported DB_SSLMODE '{mode}'. Use one of {sorted(VALID_SSL_MODES)}.")
    clean = urlunsplit((scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))
    return clean, mode


def engine_options(mode):
    opts = {"pool_pre_ping": True, "pool_recycle": 280, "pool_size": 5, "max_overflow": 5}
    if mode != "disable":
        ctx = ssl.create_default_context()
        if mode == "require":              # encrypted, certificate not verified (like libpq 'require')
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        opts["connect_args"] = {"ssl_context": ctx}
    return opts


# ----------------------------------------------------------------- configs
class BaseConfig:
    ENV_NAME = "base"

    def __init__(self, env=None):
        e = os.environ if env is None else env
        self.DEBUG = False
        self.TESTING = False

        # core
        self.SECRET_KEY = e.get("SECRET_KEY", "")
        self.FIELD_ENCRYPTION_KEY = e.get("FIELD_ENCRYPTION_KEY", "")
        self.LOG_LEVEL = (e.get("LOG_LEVEL") or "INFO").upper()

        # database
        self.DATABASE_URL_RAW = e.get("DATABASE_URL", "")
        self.SQLALCHEMY_DATABASE_URI, self.DB_SSLMODE = normalize_database_url(
            self.DATABASE_URL_RAW, e.get("DB_SSLMODE", ""))
        self.SQLALCHEMY_ENGINE_OPTIONS = engine_options(self.DB_SSLMODE)
        self.SQLALCHEMY_TRACK_MODIFICATIONS = False

        # money and locale
        self.CURRENCY = "ZMW"
        self.CURRENCY_SYMBOL = "K"
        self.TIMEZONE = "Africa/Lusaka"

        # business rules (the platform_settings table can override these at runtime)
        self.PLATFORM_FEE_PCT = _decimal(e, "PLATFORM_FEE_PCT", "0.05")
        self.APPROVAL_EXPIRY_HOURS = _int(e, "APPROVAL_EXPIRY_HOURS", 72)
        self.PAYOUT_ACCOUNT_WAIT_HOURS = _int(e, "PAYOUT_ACCOUNT_WAIT_HOURS", 24)

        # security
        self.OTP_LENGTH = 6
        self.OTP_TTL_SECONDS = _int(e, "OTP_TTL_SECONDS", 300)
        self.OTP_MAX_ATTEMPTS = _int(e, "OTP_MAX_ATTEMPTS", 5)
        self.SESSION_COOKIE_HTTPONLY = True
        self.SESSION_COOKIE_SAMESITE = "Lax"
        self.SESSION_COOKIE_SECURE = False
        self.PERMANENT_SESSION_LIFETIME = _int(e, "SESSION_LIFETIME_MINUTES", 60) * 60
        self.WTF_CSRF_ENABLED = True
        self.RATELIMIT_STORAGE_URI = e.get("RATELIMIT_STORAGE_URI", "memory://")

        # payments
        self.PAYMENT_PROVIDER = (e.get("PAYMENT_PROVIDER") or "stub").lower()
        self.PAYMENT_API_KEY = e.get("PAYMENT_API_KEY", "")
        self.PAYMENT_WEBHOOK_SECRET = e.get("PAYMENT_WEBHOOK_SECRET", "")

        # notifications and background jobs
        self.SMS_PROVIDER = (e.get("SMS_PROVIDER") or "console").lower()
        self.SMS_API_KEY = e.get("SMS_API_KEY", "")
        self.SCHEDULER_ENABLED = _bool(e, "SCHEDULER_ENABLED", False)

    def problems(self):
        issues = []
        if not self.SQLALCHEMY_DATABASE_URI:
            issues.append("DATABASE_URL is not set")
        if not (0 <= self.PLATFORM_FEE_PCT <= Decimal("0.5")):
            issues.append("PLATFORM_FEE_PCT must be between 0 and 0.5 (0.05 = 5%)")
        if self.APPROVAL_EXPIRY_HOURS <= 0:
            issues.append("APPROVAL_EXPIRY_HOURS must be positive")
        return issues

    def validate(self):
        issues = self.problems()
        if issues:
            raise ConfigError(f"Invalid {self.ENV_NAME} configuration: " + "; ".join(issues))
        return self


class DevelopmentConfig(BaseConfig):
    """Local work and Postman testing. CSRF is off so Postman can POST without a token."""
    ENV_NAME = "development"

    def __init__(self, env=None):
        super().__init__(env)
        e = os.environ if env is None else env
        self.DEBUG = True
        self.WTF_CSRF_ENABLED = _bool(e, "CSRF_ENABLED", False)
        if not self.SECRET_KEY:
            self.SECRET_KEY = "dev-only-secret-not-for-production"


class TestingConfig(BaseConfig):
    """Automated tests (pytest). Uses its own database and must never touch the live one."""
    ENV_NAME = "testing"

    def __init__(self, env=None):
        super().__init__(env)
        e = os.environ if env is None else env
        self.TESTING = True
        self.SECRET_KEY = self.SECRET_KEY or "test-secret"
        self.WTF_CSRF_ENABLED = False
        self.SCHEDULER_ENABLED = False
        self.JOBS_API_KEY = e.get("JOBS_API_KEY", "")
        self.PAYMENT_PROVIDER = "stub"
        self.SMS_PROVIDER = "console"
        self.TEST_DATABASE_URL_RAW = e.get("TEST_DATABASE_URL", "")
        self.SQLALCHEMY_DATABASE_URI, self.DB_SSLMODE = normalize_database_url(
            self.TEST_DATABASE_URL_RAW, e.get("DB_SSLMODE", ""))
        self.SQLALCHEMY_ENGINE_OPTIONS = engine_options(self.DB_SSLMODE)

    def problems(self):
        issues = []
        if not self.SQLALCHEMY_DATABASE_URI:
            issues.append("TEST_DATABASE_URL is not set")
        elif self.TEST_DATABASE_URL_RAW == self.DATABASE_URL_RAW:
            issues.append("TEST_DATABASE_URL must be a different database from DATABASE_URL")
        return issues


class ProductionConfig(BaseConfig):
    """Deployed on Render. Refuses to start with weak or missing settings."""
    ENV_NAME = "production"

    def __init__(self, env=None):
        super().__init__(env)
        self.DEBUG = False
        self.SESSION_COOKIE_SECURE = True
        self.PREFERRED_URL_SCHEME = "https"

    def problems(self):
        issues = super().problems()
        if len(self.SECRET_KEY) < 32:
            issues.append("SECRET_KEY must be at least 32 characters")
        if not self.FIELD_ENCRYPTION_KEY:
            issues.append("FIELD_ENCRYPTION_KEY is not set")
        if self.PAYMENT_PROVIDER == "stub":
            issues.append("PAYMENT_PROVIDER cannot be 'stub' in production")
        else:
            if not self.PAYMENT_API_KEY:
                issues.append("PAYMENT_API_KEY is not set")
            if not self.PAYMENT_WEBHOOK_SECRET:
                issues.append("PAYMENT_WEBHOOK_SECRET is not set")
        if self.SMS_PROVIDER == "console":
            issues.append("SMS_PROVIDER cannot be 'console' in production")
        return issues