import re

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db

router = APIRouter(prefix="/api/imagens", tags=["Imagens"])

_TOKEN = re.compile(r"^[0-9a-f]{32}$")


@router.get("/{token}", summary="Baixar uma imagem")
def obter(token: str, db: Session = Depends(get_db)):
    if not _TOKEN.match(token):
        raise HTTPException(status_code=404, detail="Imagem não encontrada")
    img = db.get(models.Imagem, token)
    if not img:
        raise HTTPException(status_code=404, detail="Imagem não encontrada")
    return Response(
        content=img.conteudo,
        media_type=img.mime or "image/jpeg",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
