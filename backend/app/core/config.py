import os


def _split(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


class Settings:
    """Runtime settings, read from the environment (.env is loaded in main.py)."""

    @property
    def NEWS_API_KEY(self) -> str | None:
        return os.getenv("NEWS_API_KEY")

    @property
    def OPENAI_API_KEY(self) -> str | None:
        return os.getenv("OPENAI_API_KEY")

    @property
    def OPENAI_MODEL(self) -> str:
        return os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    @property
    def CORS_ORIGINS(self) -> list[str]:
        return _split(os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"))

    @property
    def FEATURED_TICKERS(self) -> list[str]:
        return _split(os.getenv("FEATURED_TICKERS", "AAPL,NVDA,TSLA,MSFT"))


settings = Settings()
