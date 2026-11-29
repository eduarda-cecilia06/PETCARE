import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def agora() -> datetime:
    """Data/hora atual em UTC, sem fuso (mesmo formato guardado no banco)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def verificar_senha(senha_plana: str, senha_hash: str) -> bool:
    try:
        return pwd_context.verify(senha_plana, senha_hash)
    except ValueError:
        return False


def gerar_hash_senha(senha: str) -> str:
    return pwd_context.hash(senha)


def criar_token_acesso(usuario_id: int, papel: str = "TUTOR") -> str:
    agora_utc = datetime.now(timezone.utc)
    payload = {
        "sub": str(usuario_id),
        "papel": papel,  # informativo; a autorização confere o papel no banco (deps.exigir_papel)
        "iat": agora_utc,
        "exp": agora_utc + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verificar_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        return None


# ---- código de recuperação de senha ----
def gerar_codigo() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_codigo(codigo: str, usuario_id: int) -> str:
    return hashlib.sha256(f"{codigo}:{usuario_id}:{settings.SECRET_KEY}".encode()).hexdigest()


def codigo_confere(codigo: str, usuario_id: int, hash_guardado: str) -> bool:
    return hmac.compare_digest(hash_codigo(codigo, usuario_id), hash_guardado)
