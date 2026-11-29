from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from .. import imagens, models, schemas
from ..database import get_db
from ..deps import get_usuario_atual, pet_do_usuario

router = APIRouter(prefix="/api/pets", tags=["Pets"])


@router.post("", response_model=schemas.PetResponse, status_code=201, summary="Cadastrar pet")
def cadastrar(
    dados: schemas.PetCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    campos = dados.model_dump()
    campos["foto"] = imagens.salvar(db, usuario.id, campos["foto"]) 
    pet = models.Pet(usuario_id=usuario.id, **campos)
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


@router.put("/{pet_id}", response_model=schemas.PetResponse, summary="Editar perfil do pet")
def editar(
    pet_id: int,
    dados: schemas.PetCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet = pet_do_usuario(db, pet_id, usuario)
    antiga = pet.foto
    campos = dados.model_dump()
    campos["foto"] = imagens.salvar(db, usuario.id, campos["foto"])
    for campo, valor in campos.items():
        setattr(pet, campo, valor)
    if antiga and antiga != pet.foto:
        imagens.apagar(db, usuario.id, antiga) 
    db.commit()
    db.refresh(pet)
    return pet


@router.delete("/{pet_id}", status_code=204, summary="Excluir pet")
def excluir(pet_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    pet = pet_do_usuario(db, pet_id, usuario)
    imagens.apagar(db, usuario.id, pet.foto, *[f.url_imagem for f in pet.fotos])
    db.delete(pet)
    db.commit()
    return Response(status_code=204)
