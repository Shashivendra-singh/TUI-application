---
name: env-config-discipline
description: Enforces correct handling of environment variables, configuration, and environment-specific behavior — preventing hardcoded values, environment logic bleeding into business logic, and silent failures from missing config. Use this skill on every task that touches configuration, environment variables, feature flags, URLs, connection strings, timeouts, or any value that differs between development and production. Triggers on: any string that looks like a URL, any numeric constant that could be configurable, any if/else that branches on environment name, any os.environ access. Hardcoded config is the most common source of "works locally, broken in production" bugs.
---

# Environment and Config Discipline

The difference between development, staging, and production is configuration. When configuration is hardcoded, embedded in business logic, or accessed inconsistently, environments diverge silently — the code works locally and breaks in production in ways that are hard to reproduce.

---

## Rule 1: All config comes from one place

Pick one config pattern and use it everywhere. The options:

**Option A — Pydantic BaseSettings (Python, recommended)**
```python
# config.py — one file, all config
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    database_url: str
    db_pool_size: int = 10
    
    # Auth
    jwt_secret: str
    jwt_expiry_minutes: int = 60
    
    # External services
    stripe_secret_key: str
    stripe_webhook_secret: str
    
    # App behavior
    debug: bool = False
    allowed_origins: list[str] = ["http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()  # validates all required fields at startup
```

**Option B — Simple os.environ with validation**
```python
# config.py
import os

def require(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is not set. "
            f"See .env.example for required variables."
        )
    return value

DATABASE_URL = require("DATABASE_URL")
JWT_SECRET = require("JWT_SECRET")
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
```

**The rule:** config is imported from `config.py` (or equivalent). Business logic never calls `os.environ` directly. One import, one place.

```python
# bad — os.environ scattered through business logic
class PaymentService:
    def charge(self, amount):
        key = os.environ.get("STRIPE_KEY")  # direct env access in business logic
        stripe.api_key = key
```

```python
# good — import from config
from app.config import settings

class PaymentService:
    def charge(self, amount):
        stripe.api_key = settings.stripe_secret_key
```

---

## Rule 2: Never branch on environment name

If/else on `ENV == "production"` in business logic is a code smell that almost always indicates config that should be externalized.

```python
# bad — environment name in business logic
def send_notification(user, message):
    if os.environ.get("ENV") == "production":
        send_real_email(user.email, message)
    else:
        print(f"[DEV] Would send email to {user.email}: {message}")

# good — behavior controlled by config, not env name
def send_notification(user, message):
    if settings.email_enabled:
        send_real_email(user.email, message)
    else:
        logger.info(f"Email disabled — would send to {user.email}: {message}")
```

```
# .env (production)
EMAIL_ENABLED=true

# .env.local (development)  
EMAIL_ENABLED=false
```

Now the behavior is controlled by config, not by environment name. A staging environment can enable real emails for testing. A production hotfix can disable emails without code changes.

---

## Rule 3: Fail loudly at startup for missing required config

Missing config should crash the application at startup with a clear message — not fail silently at runtime when the feature is used.

```python
# bad — fails silently at runtime, potentially hours after startup
def charge_card(amount):
    key = os.environ.get("STRIPE_KEY")  # None if missing
    stripe.api_key = key  # no error yet
    stripe.PaymentIntent.create(amount=amount)  # fails here, cryptically

# good — fails immediately at startup
class Settings(BaseSettings):
    stripe_secret_key: str  # required, no default — startup fails if missing
    
# error at startup: 
# ValidationError: stripe_secret_key field required
```

A startup crash with a clear error message is far better than a mysterious failure at 3pm when a user tries to check out.

---

## Rule 4: Provide complete .env.example

Every environment variable the application needs must appear in `.env.example` with a comment explaining what it is.

```bash
# .env.example — committed to git, no real values

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/dbname

# Authentication
JWT_SECRET=generate-with-openssl-rand-hex-32
JWT_EXPIRY_MINUTES=60

# Stripe
STRIPE_SECRET_KEY=sk_test_...   # from stripe.com/dashboard
STRIPE_WEBHOOK_SECRET=whsec_... # from stripe webhook settings

# Email (set to false to disable in development)
EMAIL_ENABLED=false
SMTP_HOST=smtp.example.com
SMTP_PORT=587

# Feature flags
FEATURE_NEW_CHECKOUT=false
```

When a new developer clones the repo, they run `cp .env.example .env`, fill in the values, and the app works. No tribal knowledge required.

---

## Rule 5: Timeouts and limits are config, not constants

Values that control behavior in production should be configurable without a code deploy.

```python
# bad — hardcoded, requires deploy to change
PAYMENT_TIMEOUT = 30
MAX_RETRY_ATTEMPTS = 3
RATE_LIMIT_PER_MINUTE = 100

# good — configurable
class Settings(BaseSettings):
    payment_timeout_seconds: int = 30
    payment_max_retries: int = 3
    rate_limit_per_minute: int = 100
```

When production gets a traffic spike and you need to drop the rate limit from 100 to 20 — a config change + restart, not a code deploy + review + deploy cycle.

---

## Rule 6: Config validation at startup

```python
# validate config is sensible at startup, not when it causes problems
class Settings(BaseSettings):
    db_pool_size: int = 10
    db_pool_max_overflow: int = 20
    
    @validator("db_pool_max_overflow")
    def overflow_must_exceed_pool(cls, v, values):
        if "db_pool_size" in values and v < values["db_pool_size"]:
            raise ValueError(
                "db_pool_max_overflow must be >= db_pool_size"
            )
        return v
```

Nonsensical config combinations fail at startup with a clear error. Not silently during the first database connection spike.

---

## The config checklist

```
[ ] All config accessed through central config module — no scattered os.environ
[ ] No hardcoded URLs, connection strings, API keys, or secrets
[ ] No branching on ENV name ("production"/"staging"/"development")
[ ] Required config fails at startup, not at runtime
[ ] .env.example updated when new variables added
[ ] Timeouts, limits, and thresholds are configurable, not constants
[ ] Defaults are safe for production (not just for development convenience)
```

The last point deserves emphasis: defaults should be production-safe. `debug: bool = False` is a safe default. `debug: bool = True` is not — it could accidentally expose stack traces in production if the env variable is missing.
