from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_usuario_atual, pet_do_usuario

router = APIRouter(prefix="/api/pets", tags=["Pets (UC6–UC8)"])


@router.post("", response_model=schemas.PetResponse, status_code=201, summary="UC6 — Cadastrar pet")
def cadastrar(
    dados: schemas.PetCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet = models.Pet(usuario_id=usuario.id, **dados.model_dump())
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


@router.get("", response_model=list[schemas.PetResponse], summary="Listar pets do tutor")
def listar(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    return db.query(models.Pet).filter(models.Pet.usuario_id == usuario.id).order_by(models.Pet.id).all()


@router.get("/{pet_id}", response_model=schemas.PetResponse, summary="Detalhar pet")
def obter(pet_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    return pet_do_usuario(db, pet_id, usuario)


@router.put("/{pet_id}", response_model=schemas.PetResponse, summary="UC7 — Editar perfil do pet")
def editar(
    pet_id: int,
    dados: schemas.PetCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet = pet_do_usuario(db, pet_id, usuario)
    for campo, valor in dados.model_dump().items():
        setattr(pet, campo, valor)
    db.commit()
    db.refresh(pet)
    return pet


@router.delete("/{pet_id}", status_code=204, summary="UC8 — Excluir pet (com eventos e fotos)")
def excluir(pet_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.delete(pet_do_usuario(db, pet_id, usuario))
    db.commit()
    return Response(status_code=204)
