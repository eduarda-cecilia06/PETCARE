from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import exigir_papel

# RBAC: tudo aqui exige o papel ADMIN (um TUTOR recebe 403).
router = APIRouter(prefix="/api/admin", tags=["Administração (RBAC)"])


@router.get("/usuarios", response_model=list[schemas.AdminUsuarioResponse], summary="ADMIN — Listar tutores")
def listar_usuarios(db: Session = Depends(get_db), _: models.Usuario = Depends(exigir_papel("ADMIN"))):
    contagem = dict(db.query(models.Pet.usuario_id, func.count(models.Pet.id)).group_by(models.Pet.usuario_id).all())
    usuarios = db.query(models.Usuario).order_by(models.Usuario.id).all()
    return [
        schemas.AdminUsuarioResponse(
            id=u.id, nome=u.nome, email=u.email, papel=u.papel, data_cadastro=u.data_cadastro, total_pets=contagem.get(u.id, 0)
        )
        for u in usuarios
    ]


@router.put("/usuarios/{usuario_id}/papel", response_model=schemas.AdminUsuarioResponse, summary="ADMIN — Alterar papel do usuário")
def alterar_papel(
    usuario_id: int,
    dados: schemas.AlterarPapel,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(exigir_papel("ADMIN")),
):
    alvo = db.get(models.Usuario, usuario_id)
    if not alvo:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    if alvo.id == admin.id:
        raise HTTPException(status_code=400, detail="Você não pode alterar o seu próprio papel")
    alvo.papel = dados.papel
    db.commit()
    db.refresh(alvo)
    total = db.query(models.Pet).filter(models.Pet.usuario_id == alvo.id).count()
    return schemas.AdminUsuarioResponse(
        id=alvo.id, nome=alvo.nome, email=alvo.email, papel=alvo.papel, data_cadastro=alvo.data_cadastro, total_pets=total
    )


@router.delete("/usuarios/{usuario_id}", status_code=204, summary="ADMIN — Excluir um tutor e seus dados")
def excluir_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    admin: models.Usuario = Depends(exigir_papel("ADMIN")),
):
    alvo = db.get(models.Usuario, usuario_id)
    if not alvo:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    if alvo.id == admin.id:
        raise HTTPException(status_code=400, detail="Para excluir a sua própria conta use o perfil do app")
    db.delete(alvo)
    db.commit()
    return Response(status_code=204)
