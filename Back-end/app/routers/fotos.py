from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .. import imagens, models, schemas
from ..config import settings
from ..database import get_db
from ..deps import get_usuario_atual, pet_do_usuario

router = APIRouter(prefix="/api", tags=["Galeria de fotos"])


def _foto_do_usuario(db: Session, foto_id: int, usuario: models.Usuario) -> models.FotoPet:
    foto = (
        db.query(models.FotoPet)
        .join(models.Pet, models.FotoPet.pet_id == models.Pet.id)
        .filter(models.FotoPet.id == foto_id, models.Pet.usuario_id == usuario.id)
        .first()
    )
    if not foto:
        raise HTTPException(status_code=404, detail="Foto não encontrada")
    return foto


@router.get("/pets/{pet_id}/fotos", response_model=list[schemas.FotoResponse], summary="Galeria do pet")
def listar(pet_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    pet_do_usuario(db, pet_id, usuario)
    return (
        db.query(models.FotoPet)
        .filter(models.FotoPet.pet_id == pet_id)
        .order_by(models.FotoPet.data_upload.desc(), models.FotoPet.id.desc())
        .all()
    )


@router.post("/pets/{pet_id}/fotos", response_model=schemas.FotoResponse, status_code=201, summary="Adicionar foto")
def adicionar(
    pet_id: int,
    dados: schemas.FotoCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet_do_usuario(db, pet_id, usuario)
    total = db.query(models.FotoPet).filter(models.FotoPet.pet_id == pet_id).count()
    if total >= settings.MAX_FOTOS_POR_PET:
        raise HTTPException(status_code=400, detail=f"Limite de {settings.MAX_FOTOS_POR_PET} fotos por pet atingido")
    campos = dados.model_dump()
    campos["url_imagem"] = imagens.salvar(db, usuario.id, campos["url_imagem"])
    foto = models.FotoPet(pet_id=pet_id, **campos)
    db.add(foto)
    db.commit()
    db.refresh(foto)
    return foto


@router.patch("/fotos/{foto_id}", response_model=schemas.FotoResponse, summary="Editar legenda da foto")
def editar_legenda(
    foto_id: int,
    dados: schemas.FotoUpdate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    foto = _foto_do_usuario(db, foto_id, usuario)
    foto.descricao = dados.descricao
    db.commit()
    db.refresh(foto)
    return foto


@router.delete("/fotos/{foto_id}", status_code=204, summary="Remover foto")
def remover(foto_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    foto = _foto_do_usuario(db, foto_id, usuario)
    imagens.apagar(db, usuario.id, foto.url_imagem)
    db.delete(foto)
    db.commit()
    return Response(status_code=204)
