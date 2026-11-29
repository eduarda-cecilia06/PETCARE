from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_usuario_atual, pet_do_usuario

router = APIRouter(prefix="/api/relatorios", tags=["Relatórios (UC18–UC19)"])


def _do_usuario(db: Session, relatorio_id: int, usuario: models.Usuario) -> models.Relatorio:
    rel = (
        db.query(models.Relatorio)
        .filter(models.Relatorio.id == relatorio_id, models.Relatorio.usuario_id == usuario.id)
        .first()
    )
    if not rel:
        raise HTTPException(status_code=404, detail="Relatório não encontrado")
    return rel


@router.post("", response_model=schemas.RelatorioResponse, status_code=201, summary="UC18 — Registrar relatório PDF gerado")
def registrar(
    dados: schemas.RelatorioCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet_do_usuario(db, dados.pet_id, usuario)
    rel = models.Relatorio(usuario_id=usuario.id, **dados.model_dump())
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel


@router.get("", response_model=list[schemas.RelatorioResponse], summary="Histórico de relatórios do tutor")
def listar(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    return (
        db.query(models.Relatorio)
        .filter(models.Relatorio.usuario_id == usuario.id)
        .order_by(models.Relatorio.data_geracao.desc(), models.Relatorio.id.desc())
        .all()
    )


@router.get("/{relatorio_id}", response_model=schemas.RelatorioResponse, summary="Detalhar relatório")
def obter(relatorio_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    return _do_usuario(db, relatorio_id, usuario)


@router.post("/{relatorio_id}/compartilhar", response_model=schemas.RelatorioResponse, summary="UC19 — Registrar compartilhamento com o veterinário")
def compartilhar(
    relatorio_id: int,
    dados: schemas.RelatorioCompartilhar,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    rel = _do_usuario(db, relatorio_id, usuario)
    rel.compartilhado_com = dados.destinatario
    db.commit()
    db.refresh(rel)
    return rel


@router.delete("/{relatorio_id}", status_code=204, summary="Excluir registro de relatório")
def excluir(relatorio_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.delete(_do_usuario(db, relatorio_id, usuario))
    db.commit()
    return Response(status_code=204)
