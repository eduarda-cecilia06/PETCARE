import logging

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import imagens, models

log = logging.getLogger("petcare.migrations")

_SEM_ACENTO = "translate({c}, 'ÃÁÀÂÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇãáàâäéèêëíìîïóòôõöúùûüç', 'AAAAAEEEEIIIIOOOOOUUUUCaaaaaeeeeiiiiooooouuuuc')"
_TIPO = f"UPPER(TRIM({_SEM_ACENTO.format(c='tipo')}))"
_ESP = f"UPPER(TRIM({_SEM_ACENTO.format(c='especie')}))"

STATEMENTS = [
    "ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS foto TEXT",
    "ALTER TABLE eventos ADD COLUMN IF NOT EXISTS proxima_dose TIMESTAMP",
    "ALTER TABLE eventos ADD COLUMN IF NOT EXISTS notificacao_ativa BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE eventos ADD COLUMN IF NOT EXISTS anexo_url TEXT",
    "ALTER TABLE usuarios DROP COLUMN IF EXISTS papel",
    "CREATE INDEX IF NOT EXISTS ix_pets_usuario_id ON pets (usuario_id)",
    "CREATE INDEX IF NOT EXISTS ix_eventos_pet_id ON eventos (pet_id)",
    "CREATE INDEX IF NOT EXISTS ix_eventos_data ON eventos (data)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_usuarios_email_lower ON usuarios (LOWER(email))",
    f"UPDATE eventos SET tipo = {_TIPO} WHERE tipo <> {_TIPO}",
    f"""UPDATE pets SET especie = CASE
            WHEN {_ESP} IN ('CAO', 'CACHORRO', 'DOG') THEN 'CACHORRO'
            WHEN {_ESP} = 'GATO' THEN 'GATO'
            WHEN {_ESP} IN ('PASSARO', 'PASSARINHO', 'AVE') THEN 'PASSARO'
            WHEN {_ESP} = 'PEIXE' THEN 'PEIXE'
            WHEN {_ESP} IN ('ROEDOR', 'COELHO', 'HAMSTER') THEN 'ROEDOR'
            WHEN {_ESP} = 'REPTIL' THEN 'REPTIL'
            ELSE 'OUTRO' END
        WHERE especie NOT IN ('CACHORRO', 'GATO', 'PASSARO', 'PEIXE', 'ROEDOR', 'REPTIL', 'OUTRO')""",
    "UPDATE pets SET foto = NULL WHERE foto IS NOT NULL AND (foto = '' OR foto = 'EMPTY_STRING' OR foto LIKE 'file:%' OR foto LIKE 'content:%')",
    "UPDATE pets SET data_nascimento = NULL WHERE data_nascimento > CURRENT_DATE",
]


def _fotos_antigas_para_tabela_imagens(engine) -> None:
    with Session(engine) as db:
        convertidas = 0
        for pet in db.query(models.Pet).filter(models.Pet.foto.like("data:image/%")).all():
            try:
                pet.foto = imagens.salvar(db, pet.usuario_id, pet.foto)
                convertidas += 1
            except Exception as exc:
                log.warning("Foto do pet %s não pôde ser convertida: %s", pet.id, exc)
        for foto in db.query(models.FotoPet).filter(models.FotoPet.url_imagem.like("data:image/%")).all():
            try:
                dono = db.get(models.Pet, foto.pet_id)
                foto.url_imagem = imagens.salvar(db, dono.usuario_id, foto.url_imagem)
                convertidas += 1
            except Exception as exc:
                log.warning("Foto %s da galeria não pôde ser convertida: %s", foto.id, exc)
        db.commit()
        if convertidas:
            log.info("%s foto(s) antigas movidas para a tabela de imagens.", convertidas)


def _limpar_imagens_orfas(engine) -> None:
    with Session(engine) as db:
        usadas = set()
        for (v,) in db.query(models.Pet.foto).filter(models.Pet.foto.isnot(None)).all():
            usadas.add(imagens.token_do_caminho(v))
        for (v,) in db.query(models.Usuario.foto).filter(models.Usuario.foto.isnot(None)).all():
            usadas.add(imagens.token_do_caminho(v))
        for (v,) in db.query(models.FotoPet.url_imagem).all():
            usadas.add(imagens.token_do_caminho(v))
        orfas = [i for (i,) in db.query(models.Imagem.id).all() if i not in usadas]
        if orfas:
            db.query(models.Imagem).filter(models.Imagem.id.in_(orfas)).delete(synchronize_session=False)
            db.commit()
            log.info("%s imagem(ns) órfã(s) removida(s).", len(orfas))


def executar(engine) -> None:
    if engine.dialect.name == "postgresql":
        for sql in STATEMENTS:
            try:
                with engine.begin() as conn:
                    conn.execute(text(sql))
            except Exception as exc:  
                log.warning("Migração ignorada (%s): %s", sql.split("\n")[0][:70], exc)
    for passo in (_fotos_antigas_para_tabela_imagens, _limpar_imagens_orfas):
        try:
            passo(engine)
        except Exception:
            log.exception("Passo de migração falhou: %s", passo.__name__)
    log.info("Migrações verificadas.")
