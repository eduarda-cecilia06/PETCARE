from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import evento_do_usuario, get_usuario_atual

router = APIRouter(prefix="/api/notificacoes", tags=["Notificações (UC15)"])


def _da_pessoa(db: Session, notificacao_id: int, usuario: models.Usuario) -> models.Notificacao:
    n = (
        db.query(models.Notificacao)
        .filter(models.Notificacao.id == notificacao_id, models.Notificacao.usuario_id == usuario.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notificação não encontrada")
    return n


@router.post("", response_model=schemas.NotificacaoResponse, status_code=201, summary="Agendar notificação de um evento")
def criar(
    dados: schemas.NotificacaoCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    if dados.evento_id is not None:
        evento_do_usuario(db, dados.evento_id, usuario)
        # 1 lembrete por evento: reenviar atualiza em vez de duplicar
        existente = (
            db.query(models.Notificacao)
            .filter(models.Notificacao.evento_id == dados.evento_id, models.Notificacao.usuario_id == usuario.id)
            .first()
        )
        if existente:
            existente.mensagem = dados.mensagem
            existente.data_agendada = dados.data_agendada
            existente.lida = False
            db.commit()
            db.refresh(existente)
            return existente
    nova = models.Notificacao(usuario_id=usuario.id, **dados.model_dump())
    db.add(nova)
    db.commit()
    db.refresh(nova)
    return nova


@router.get("", response_model=list[schemas.NotificacaoResponse], summary="Listar notificações")
def listar(
    lida: Optional[bool] = None,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    q = db.query(models.Notificacao).filter(models.Notificacao.usuario_id == usuario.id)
    if lida is not None:
        q = q.filter(models.Notificacao.lida == lida)
    return q.order_by(models.Notificacao.data_agendada).all()


@router.post("/marcar-todas-lidas", response_model=schemas.Mensagem, summary="Marcar todas como lidas")
def marcar_todas(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.query(models.Notificacao).filter(models.Notificacao.usuario_id == usuario.id).update({"lida": True})
    db.commit()
    return {"detail": "Notificações marcadas como lidas"}


@router.patch("/{notificacao_id}/lida", response_model=schemas.NotificacaoResponse, summary="Marcar como lida")
def marcar_lida(
    notificacao_id: int,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    n = _da_pessoa(db, notificacao_id, usuario)
    n.lida = True
    db.commit()
    db.refresh(n)
    return n


@router.delete("/{notificacao_id}", status_code=204, summary="Remover notificação")
def remover(notificacao_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.delete(_da_pessoa(db, notificacao_id, usuario))
    db.commit()
    return Response(status_code=204)
