import os

# As variáveis precisam existir ANTES de importar a aplicação.
os.environ["DATABASE_URL"] = "sqlite:///./test_petcare.db"
os.environ["SECRET_KEY"] = "chave-de-teste"
os.environ["DEV_EXPOSE_RESET_CODE"] = "true"
os.environ["ADMIN_EMAILS"] = "admin@teste.com"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session", autouse=True)
def _limpar_arquivo_do_banco():
    yield
    engine.dispose()
    if os.path.exists("test_petcare.db"):
        os.remove("test_petcare.db")


def autenticar(client, email="tutor@teste.com", nome="Tutor", senha="123456"):
    """Cadastra + faz login e devolve os headers de autorização."""
    r = client.post("/api/usuarios", json={"nome": nome, "email": email, "senha": senha})
    assert r.status_code == 201, r.text
    r = client.post("/api/usuarios/login", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def criar_pet(client, headers, **extra):
    corpo = {"nome": "Rex", "especie": "Cão", "genero": "Macho", "peso": 10.5}
    corpo.update(extra)
    r = client.post("/api/pets", json=corpo, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()
