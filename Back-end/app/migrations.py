"""
Migração leve e idempotente, executada na inicialização (só em PostgreSQL).

Por quê: `Base.metadata.create_all()` cria tabelas novas, mas NÃO altera tabelas que já existem
(o banco do Neon já tinha usuarios/pets/eventos da Entrega 2). Aqui adicionamos as colunas
novas, criamos índices e padronizamos os dados antigos. Pode rodar quantas vezes quiser.
"""
import logging

from sqlalchemy import text

from .config import settings

log = logging.getLogger("petcare.migrations")

_SEM_ACENTO = "translate({c}, 'ÃÁÀÂÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇãáàâäéèêëíìîïóòôõöúùûüç', 'AAAAAEEEEIIIIOOOOOUUUUCaaaaaeeeeiiiiooooouuuuc')"
_TIPO = f"UPPER(TRIM({_SEM_ACENTO.format(c='tipo')}))"
_ESP = f"UPPER(TRIM({_SEM_ACENTO.format(c='especie')}))"

STATEMENTS = [
    # ---- colunas novas (entrega 3) ----
    "ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS papel VARCHAR(20) NOT NULL DEFAULT 'TUTOR'",
    "ALTER TABLE eventos ADD COLUMN IF NOT EXISTS proxima_dose TIMESTAMP",
    "ALTER TABLE eventos ADD COLUMN IF NOT EXISTS notificacao_ativa BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE eventos ADD COLUMN IF NOT EXISTS anexo_url TEXT",
    # ---- índices ----
    "CREATE INDEX IF NOT EXISTS ix_pets_usuario_id ON pets (usuario_id)",
    "CREATE INDEX IF NOT EXISTS ix_eventos_pet_id ON eventos (pet_id)",
    "CREATE INDEX IF NOT EXISTS ix_eventos_data ON eventos (data)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_usuarios_email_lower ON usuarios (LOWER(email))",
    # ---- padronização dos dados antigos ----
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
    # fotos que apontavam para arquivos locais do celular (inúteis para o servidor)
    "UPDATE pets SET foto = NULL WHERE foto IS NOT NULL AND (foto = '' OR foto = 'EMPTY_STRING' OR foto LIKE 'file:%' OR foto LIKE 'content:%')",
    # datas de nascimento no futuro são erro de digitação
    "UPDATE pets SET data_nascimento = NULL WHERE data_nascimento > CURRENT_DATE",
]


def executar(engine) -> None:
    if engine.dialect.name != "postgresql":
        return
    for sql in STATEMENTS:
        try:
            with engine.begin() as conn:
                conn.execute(text(sql))
        except Exception as exc:  # um passo falhar não deve derrubar a API
            log.warning("Migração ignorada (%s): %s", sql.split("\n")[0][:70], exc)
    for email in settings.ADMIN_EMAILS:  # RBAC: quem está em ADMIN_EMAILS vira administrador
        try:
            with engine.begin() as conn:
                conn.execute(text("UPDATE usuarios SET papel = 'ADMIN' WHERE LOWER(email) = :e"), {"e": email})
        except Exception as exc:
            log.warning("Não foi possível promover %s a ADMIN: %s", email, exc)
    log.info("Migrações verificadas.")
