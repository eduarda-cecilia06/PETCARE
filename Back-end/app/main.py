import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from . import migrations, models  # noqa: F401  (models precisa ser importado para registrar as tabelas)
from .config import settings
from .database import Base, engine
from .routers import admin, dashboard, eventos, fotos, notificacoes, pets, relatorios, usuarios

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("petcare")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)  # cria tabelas que ainda não existem
    migrations.executar(engine)  # colunas/índices novos e padronização de dados antigos (PostgreSQL)
    yield


app = FastAPI(
    title="PetCare API",
    version="3.0.0",
    description="API REST do PetCare — gestão de saúde e cuidados dos pets. Autenticação via JWT (Bearer).",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1000)  # fotos em base64 comprimem bem
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (usuarios.router, pets.router, fotos.router, eventos.router, notificacoes.router, relatorios.router, dashboard.router, admin.router):
    app.include_router(r)


# ------------------------------------------------------------------ erros em português
def _traduzir(err: dict) -> str:
    tipo, msg, ctx = err.get("type", ""), err.get("msg", ""), err.get("ctx") or {}
    if tipo == "missing":
        return "campo obrigatório"
    if "email address" in msg:
        return "e-mail inválido"
    if tipo == "string_too_short":
        minimo = ctx.get("min_length")
        return "não pode ficar vazio" if minimo == 1 else f"deve ter pelo menos {minimo} caracteres"
    if tipo == "string_too_long":
        return f"deve ter no máximo {ctx.get('max_length')} caracteres"
    if tipo == "string_pattern_mismatch":
        return "formato inválido"
    if tipo in ("greater_than", "greater_than_equal"):
        return "valor muito baixo"
    if tipo in ("less_than", "less_than_equal"):
        return "valor muito alto"
    if "date" in tipo or "time" in tipo:
        return "data inválida"
    if tipo.startswith("value_error"):
        return msg.removeprefix("Value error, ")
    return msg


@app.exception_handler(RequestValidationError)
async def erro_validacao(_: Request, exc: RequestValidationError):
    linhas = []
    for err in exc.errors():
        campo = ".".join(str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path"))
        texto = _traduzir(err)
        linhas.append(f"{campo}: {texto}" if campo else texto)
    return JSONResponse(status_code=422, content={"detail": "\n".join(linhas) or "Dados inválidos"})


@app.exception_handler(Exception)
async def erro_interno(request: Request, exc: Exception):
    log.exception("Erro não tratado em %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Erro interno do servidor. Tente novamente."})


# ------------------------------------------------------------------ saúde
@app.get("/", tags=["Sistema"], include_in_schema=False)
def raiz():
    return {"api": "PetCare", "versao": app.version, "docs": "/docs"}


@app.get("/health", tags=["Sistema"], summary="Verifica API e conexão com o banco")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "banco": "ok"}
    except Exception:
        log.exception("Falha ao consultar o banco no /health")
        return JSONResponse(status_code=503, content={"status": "erro", "banco": "indisponivel"})
