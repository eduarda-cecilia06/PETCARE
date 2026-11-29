from datetime import date, datetime, time, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db
from ..deps import evento_do_usuario, get_usuario_atual, pet_do_usuario
from ..normalizacao import normalizar_tipo

router = APIRouter(prefix="/api", tags=["Eventos (UC11–UC14)"])


def _filtrar(query, tipo: Optional[str], inicio: Optional[date], fim: Optional[date]):
    """UC13 — filtros por tipo e período (aplicados no banco)."""
    if tipo:
        try:
            query = query.filter(models.Evento.tipo == normalizar_tipo(tipo))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    if inicio:
        query = query.filter(models.Evento.data >= datetime.combine(inicio, time.min))
    if fim:
        query = query.filter(models.Evento.data < datetime.combine(fim + timedelta(days=1), time.min))
    return query


def _sincronizar_notificacoes(db: Session, evento: models.Evento) -> None:
    """Se o lembrete foi desligado (ou a próxima dose removida), apaga as notificações do evento."""
    if not (evento.notificacao_ativa and evento.proxima_dose):
        db.query(models.Notificacao).filter(models.Notificacao.evento_id == evento.id).delete()


@router.get("/eventos", response_model=list[schemas.EventoResponse], summary="Todos os eventos do tutor (todos os pets)")
def listar_todos(
    pet_id: Optional[int] = None,
    tipo: Optional[str] = None,
    inicio: Optional[date] = None,
    fim: Optional[date] = None,
    limite: int = Query(500, ge=1, le=1000),
    deslocamento: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    q = (
        db.query(models.Evento)
        .join(models.Pet, models.Evento.pet_id == models.Pet.id)
        .options(joinedload(models.Evento.pet))
        .filter(models.Pet.usuario_id == usuario.id)
    )
    if pet_id:
        q = q.filter(models.Evento.pet_id == pet_id)
    q = _filtrar(q, tipo, inicio, fim)
    return q.order_by(models.Evento.data.desc(), models.Evento.id.desc()).offset(deslocamento).limit(limite).all()


@router.get("/pets/{pet_id}/eventos", response_model=list[schemas.EventoResponse], summary="UC12 — Histórico do pet (com filtros UC13)")
def listar_do_pet(
    pet_id: int,
    tipo: Optional[str] = None,
    inicio: Optional[date] = None,
    fim: Optional[date] = None,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet_do_usuario(db, pet_id, usuario)
    q = db.query(models.Evento).options(joinedload(models.Evento.pet)).filter(models.Evento.pet_id == pet_id)
    q = _filtrar(q, tipo, inicio, fim)
    return q.order_by(models.Evento.data.desc(), models.Evento.id.desc()).all()


@router.post("/pets/{pet_id}/eventos", response_model=schemas.EventoResponse, status_code=201, summary="UC11/UC14 — Adicionar evento (com gasto)")
def adicionar(
    pet_id: int,
    dados: schemas.EventoCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    pet_do_usuario(db, pet_id, usuario)
    evento = models.Evento(pet_id=pet_id, **dados.model_dump())
    db.add(evento)
    db.commit()
    db.refresh(evento)
    return evento


@router.get("/eventos/{evento_id}", response_model=schemas.EventoResponse, summary="Detalhar evento")
def obter(evento_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    return evento_do_usuario(db, evento_id, usuario)


@router.put("/eventos/{evento_id}", response_model=schemas.EventoResponse, summary="Editar evento")
def editar(
    evento_id: int,
    dados: schemas.EventoCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    evento = evento_do_usuario(db, evento_id, usuario)
    for campo, valor in dados.model_dump().items():
        setattr(evento, campo, valor)
    _sincronizar_notificacoes(db, evento)
    db.commit()
    db.refresh(evento)
    return evento


@router.delete("/eventos/{evento_id}", status_code=204, summary="Excluir evento")
def excluir(evento_id: int, db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.delete(evento_do_usuario(db, evento_id, usuario))
    db.commit()
    return Response(status_code=204)
