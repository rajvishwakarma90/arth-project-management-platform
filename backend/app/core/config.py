"""
Application settings.

All configuration comes from ENVIRONMENT VARIABLES (or a local .env file).
This means:
  * no passwords or secrets are written inside the code
  * the same code can run on a laptop, in Docker, or in production -
    only the environment variables change.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Tell pydantic to also read values from a ".env" file if it exists.
    # extra="ignore" -> unknown variables in .env do not cause errors.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # The values below are DEFAULTS, used only if the variable is not set.
    APP_NAME: str = "ARTH Project Management Platform"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "sqlite:///./dev.db"

    SECRET_KEY: str = "dev-only-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    # bcrypt cost: higher = slower = harder to brute-force. 12 is a safe default.
    # Tests set it to 4 (the minimum) only to run faster.
    BCRYPT_ROUNDS: int = 12

    # Comma separated list, e.g. "http://localhost:5173,http://localhost:3000"
    CORS_ALLOWED_ORIGINS: str = "http://localhost:5173"

    LOG_LEVEL: str = "INFO"

    # ---- Access rules (PBAC) ----
    # Path to the JSON file with the access rules.
    # Empty -> use the built-in app/authorization/policies.json
    POLICY_FILE: str = ""

    # ---- Email notifications (SMTP) ----
    # EMAIL_ENABLED=false -> emails are NOT sent, only saved in the
    # notifications table with status "skipped" (handy for local dev).
    # In Docker we point this at Mailpit, a fake inbox on http://localhost:8025
    EMAIL_ENABLED: bool = False
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USERNAME: str = ""       # empty -> no login (Mailpit doesn't need one)
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = False    # true for real servers like Gmail (port 587)
    SMTP_FROM: str = "ARTH PM <no-reply@arth-pm.local>"
    SMTP_TIMEOUT_SECONDS: int = 10

    # ---- "Deadline approaching" reminders ----
    # A background job inside the backend checks every N minutes for tasks
    # that are due soon and emails the assignee + creator (once per due date).
    DEADLINE_REMINDERS_ENABLED: bool = True
    DEADLINE_REMINDER_DAYS: int = 1               # 1 -> tasks due today or tomorrow
    DEADLINE_CHECK_INTERVAL_MINUTES: int = 60

    @property
    def cors_origins(self) -> list[str]:
        """Turn the comma separated string into a Python list."""
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """
    Create the Settings object only ONCE and reuse it everywhere.
    (lru_cache remembers the result of the first call.)
    """
    return Settings()


settings = get_settings()
