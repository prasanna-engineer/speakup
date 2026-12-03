"""
config.py — All app settings in one place.

Values come from environment variables or the .env file.
If a value is missing, the default written here is used.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # "development" on your Mac. "production" on the live server: it refuses unsafe settings.
    app_env: str = "development"

    # Each line is "name: type = default value".
    # Pydantic reads DATABASE_URL from .env into database_url (it ignores upper/lower case).
    database_url: str = "postgresql+psycopg://speakup:speakup@localhost:5433/speakup"
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"          # The math used to sign tokens
    access_token_minutes: int = 60 * 24  # 1 day
    cors_origins: str = "http://localhost:5173"  # Comma-separated list of allowed websites

    # AI sentence checker (see ai.py). Empty provider = AI turned off.
    ai_provider: str = ""                # "anthropic" or "bedrock"
    ai_model: str = "claude-opus-5-5"    # Which Claude model to use
    anthropic_api_key: str = ""          # Only for ai_provider=anthropic
    gemini_api_key: str = ""             # Only for ai_provider=gemini (free key from aistudio.google.com)
    gemini_model: str = "gemini-3.5-flash-lite"  # Which Gemini model to use
    aws_region: str = "us-east-1"        # Only for ai_provider=bedrock

    # Emails (password reset). "console" = print emails to the server log (for development).
    # Later, on AWS, this becomes "ses" (Amazon Simple Email Service).
    email_backend: str = "console"
    email_from: str = "SpeakUp <no-reply@speakup.local>"
    frontend_url: str = "http://localhost:5173"  # Used to build links in emails


    # Tells pydantic to also read the .env file
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# One shared settings object. Other files import this:  from app.config import settings
settings = Settings()

# Safety check: the live server must never run with the public development secret.
if settings.app_env == "production" and (
    settings.jwt_secret in ("", "dev-secret-change-me", "change-me-to-a-long-random-string") or len(settings.jwt_secret) < 32
):
    raise RuntimeError("JWT_SECRET must be a long random value (32+ characters) when APP_ENV=production.")
