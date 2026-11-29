from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models, security
from .database import get_db

bearer = HTTPBearer(auto_error=False)


def get_usuario_atual(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: Session = Depends(get_db),
) -> models.Usuario:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Não autenticado")
    payload = security.verificar_token(credentials.credentials)
    if payload is None or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    sub = str(payload["sub"])
    if sub.isdigit():
        usuario = db.get(models.Usuario, int(sub))
    else:  # tokens antigos (Entrega 2) tinham o e-mail no "sub"
        usuario = db.query(models.Usuario).filter(func.lower(models.Usuario.email) == sub.lower()).first()
    if usuario is None:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    return usuario


def exigir_papel(*papeis: str):
    """RBAC: dependência que só deixa passar usuários com um dos papéis informados (ex.: exigir_papel("ADMIN"))."""

    def verificar(usuario: models.Usuario = Depends(get_usuario_atual)) -> models.Usuario:
        if usuario.papel not in papeis:
            raise HTTPException(status_code=403, detail="Você não tem permissão para esta ação")
        return usuario

    return verificar


# ---- helpers de posse: um tutor só enxerga/altera o que é dele ----
def pet_do_usuario(db: Session, pet_id: int, usuario: models.Usuario) -> models.Pet:
    pet = db.query(models.Pet).filter(models.Pet.id == pet_id, models.Pet.usuario_id == usuario.id).first()
    if not pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet


def evento_do_usuario(db: Session, evento_id: int, usuario: models.Usuario) -> models.Evento:
    evento = (
        db.query(models.Evento)
        .join(models.Pet, models.Evento.pet_id == models.Pet.id)
        .filter(models.Evento.id == evento_id, models.Pet.usuario_id == usuario.id)
        .first()
    )
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return evento
