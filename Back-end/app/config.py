import os

from dotenv import load_dotenv

load_dotenv()


def _bool(nome: str, padrao: bool = False) -> bool:
    return os.getenv(nome, str(padrao)).strip().lower() in ("1", "true", "yes", "sim")


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7))

    CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

    RESET_CODE_EXPIRE_MINUTES: int = int(os.getenv("RESET_CODE_EXPIRE_MINUTES", 15))
    RESET_CODE_MAX_ATTEMPTS: int = 5
    DEV_EXPOSE_RESET_CODE: bool = _bool("DEV_EXPOSE_RESET_CODE", False)

    BREVO_API_KEY: str = os.getenv("BREVO_API_KEY", "")
    
    MAX_IMAGEM_CHARS: int = 14_000_000 
    MAX_FOTOS_POR_PET: int = 50


settings = Settings()

if not settings.DATABASE_URL:
    raise RuntimeError("Definida em DATABASE_URL no .env.")
if not settings.SECRET_KEY:
    raise RuntimeError("Definida em SECRET_KEY no .env.")
