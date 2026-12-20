import os


class Settings:
    APP_NAME: str = "HealthOS AI Services"
    VERSION: str = "1.0.0"
    INTERNAL_AI_TOKEN: str = os.getenv(
        "INTERNAL_AI_TOKEN", "healthos-dev-internal-service-token-change-me"
    )
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "small")


settings = Settings()
