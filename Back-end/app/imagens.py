import base64
import io
import re
import uuid
from typing import Optional

from fastapi import HTTPException
from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from . import models

PREFIXO = "/api/imagens/"
LADO_MAX = 1280
QUALIDADE_JPEG = 82

_DATA_URI = re.compile(r"^data:image/[A-Za-z0-9.+-]+;base64,", re.IGNORECASE)


def eh_data_uri(valor) -> bool:
    return isinstance(valor, str) and bool(_DATA_URI.match(valor))


def token_do_caminho(caminho) -> Optional[str]:
    if isinstance(caminho, str) and caminho.startswith(PREFIXO):
        return caminho[len(PREFIXO):] or None
    return None


def _processar(data_uri: str) -> bytes:
    try:
        bruto = base64.b64decode(data_uri.split(",", 1)[1], validate=False)
        img = Image.open(io.BytesIO(bruto))
        img.load()
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            fundo = Image.new("RGB", img.size, (255, 255, 255))
            fundo.paste(img, mask=img.split()[-1])
            img = fundo
        else:
            img = img.convert("RGB")
        img.thumbnail((LADO_MAX, LADO_MAX), Image.LANCZOS)
        saida = io.BytesIO()
        img.save(saida, format="JPEG", quality=QUALIDADE_JPEG, optimize=True)
        return saida.getvalue()
    except Exception as exc: 
        raise ValueError("Imagem inválida ou corrompida") from exc


def salvar(db: Session, usuario_id: int, valor: Optional[str]) -> Optional[str]:
    if not valor:
        return None
    if eh_data_uri(valor):
        try:
            conteudo = _processar(valor)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        token = uuid.uuid4().hex
        db.add(models.Imagem(id=token, usuario_id=usuario_id, conteudo=conteudo, mime="image/jpeg"))
        db.flush()
        return PREFIXO + token
    token = token_do_caminho(valor)
    if token:
        existe = db.query(models.Imagem.id).filter(models.Imagem.id == token, models.Imagem.usuario_id == usuario_id).first()
        return valor if existe else None
    if valor.startswith(("http://", "https://")):
        return valor
    return None


def apagar(db: Session, usuario_id: int, *caminhos) -> None:
    tokens = [t for t in (token_do_caminho(c) for c in caminhos) if t]
    if tokens:
        db.query(models.Imagem).filter(models.Imagem.id.in_(tokens), models.Imagem.usuario_id == usuario_id).delete(
            synchronize_session=False
        )
