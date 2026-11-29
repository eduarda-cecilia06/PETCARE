from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas, security
from ..database import get_db
from ..deps import get_usuario_atual

router = APIRouter(prefix="/api", tags=["Dashboard e gastos (UC14, UC16)"])


def _eventos_do_usuario(db: Session, usuario: models.Usuario):
    return (
        db.query(models.Evento)
        .join(models.Pet, models.Evento.pet_id == models.Pet.id)
        .options(joinedload(models.Evento.pet))
        .filter(models.Pet.usuario_id == usuario.id)
    )


@router.get("/dashboard", summary="UC16 — Resumo para o painel inicial")
def dashboard(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    agora = security.agora()
    inicio_mes = datetime(agora.year, agora.month, 1)
    eventos = _eventos_do_usuario(db, usuario).all()

    total_pets = db.query(models.Pet).filter(models.Pet.usuario_id == usuario.id).count()
    total_gastos = sum(float(e.custo or 0) for e in eventos)
    gastos_mes = sum(float(e.custo or 0) for e in eventos if e.data >= inicio_mes)

    # próximo compromisso de cada evento: a própria data (se futura) ou a próxima dose
    futuros = []
    for e in eventos:
        quando = e.data if e.data >= agora else (e.proxima_dose if e.proxima_dose and e.proxima_dose >= agora else None)
        if quando:
            futuros.append((quando, e))
    futuros.sort(key=lambda t: t[0])

    return {
        "total_pets": total_pets,
        "total_eventos": len(eventos),
        "total_gastos": round(total_gastos, 2),
        "gastos_mes_atual": round(gastos_mes, 2),
        "proximos_eventos": [
            {**schemas.EventoResponse.model_validate(e).model_dump(mode="json"), "quando": q.isoformat()}
            for q, e in futuros[:5]
        ],
    }


@router.get("/gastos/resumo", summary="UC14 — Resumo de gastos por tipo, pet e mês")
def resumo_gastos(
    inicio: Optional[date] = None,
    fim: Optional[date] = None,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    q = _eventos_do_usuario(db, usuario).filter(models.Evento.custo.isnot(None))
    if inicio:
        q = q.filter(models.Evento.data >= datetime.combine(inicio, time.min))
    if fim:
        q = q.filter(models.Evento.data < datetime.combine(fim + timedelta(days=1), time.min))

    total = 0.0
    por_tipo: dict[str, float] = defaultdict(float)
    por_pet: dict[int, dict] = {}
    por_mes: dict[str, float] = defaultdict(float)
    for e in q.all():
        valor = float(e.custo or 0)
        total += valor
        por_tipo[e.tipo] += valor
        por_mes[e.data.strftime("%Y-%m")] += valor
        item = por_pet.setdefault(e.pet_id, {"pet_id": e.pet_id, "pet_nome": e.pet_nome, "total": 0.0})
        item["total"] += valor

    return {
        "total": round(total, 2),
        "por_tipo": [{"tipo": t, "total": round(v, 2)} for t, v in sorted(por_tipo.items(), key=lambda kv: -kv[1])],
        "por_pet": [{**p, "total": round(p["total"], 2)} for p in sorted(por_pet.values(), key=lambda p: -p["total"])],
        "por_mes": [{"mes": m, "total": round(v, 2)} for m, v in sorted(por_mes.items())],
    }
