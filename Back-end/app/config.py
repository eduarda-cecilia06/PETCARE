"""Configurações da aplicação, lidas de variáveis de ambiente (.env em desenvolvimento)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _bool(nome: str, padrao: bool = False) -> bool:
    return os.getenv(nome, str(padrao)).strip().lower() in ("1", "true", "yes", "sim")


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    # Sessão longa porque o app mobile mantém o login ao reabrir (padrão: 7 dias)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7))

    CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

    # RBAC: e-mails (separados por vírgula) que viram ADMIN ao cadastrar / ao iniciar a API
    ADMIN_EMAILS: list[str] = [e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()]

    # Recuperação de senha
    RESET_CODE_EXPIRE_MINUTES: int = int(os.getenv("RESET_CODE_EXPIRE_MINUTES", 15))
    RESET_CODE_MAX_ATTEMPTS: int = 5
    # Só para demonstração/testes sem e-mail configurado: devolve o código na resposta da API.
    # NUNCA ligue em produção real.
    DEV_EXPOSE_RESET_CODE: bool = _bool("DEV_EXPOSE_RESET_CODE", False)

    # E-mail (SMTP). Se SMTP_HOST estiver vazio, o código é apenas registrado no log do servidor.
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", 587))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "") or os.getenv("SMTP_USER", "")

    # Limites
    MAX_IMAGEM_CHARS: int = 8_000_000  # ~6 MB em base64
    MAX_FOTOS_POR_PET: int = 50


settings = Settings()

if not settings.DATABASE_URL:
    raise RuntimeError("Defina DATABASE_URL no .env / nas variáveis de ambiente.")
if not settings.SECRET_KEY:
    raise RuntimeError("Defina SECRET_KEY no .env / nas variáveis de ambiente.")
