from app.database import SessionLocal
from app import models

from .conftest import autenticar, criar_pet

FOTO = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ=="


# ------------------------------------------------------------------ conta (UC1–UC5)
def test_cadastro_login_e_me(client):
    h = autenticar(client)
    r = client.get("/api/usuarios/me", headers=h)
    assert r.status_code == 200
    assert r.json()["email"] == "tutor@teste.com"
    assert "senha" not in r.json() and "senha_hash" not in r.json()


def test_email_duplicado_ignora_maiusculas(client):
    autenticar(client, email="ana@teste.com")
    r = client.post("/api/usuarios", json={"nome": "Outra", "email": "ANA@teste.com", "senha": "123456"})
    assert r.status_code == 400


def test_login_senha_errada_e_rota_sem_token(client):
    autenticar(client)
    r = client.post("/api/usuarios/login", json={"email": "tutor@teste.com", "senha": "errada!"})
    assert r.status_code == 401
    assert client.get("/api/pets").status_code == 401


def test_senha_curta_retorna_mensagem_em_portugues(client):
    r = client.post("/api/usuarios", json={"nome": "A", "email": "a@a.com", "senha": "123"})
    assert r.status_code == 422
    assert "senha" in r.json()["detail"]


def test_editar_perfil_mantem_token_valido(client):
    h = autenticar(client)
    r = client.put("/api/usuarios/me", json={"nome": "Novo Nome", "email": "novo@teste.com"}, headers=h)
    assert r.status_code == 200 and r.json()["email"] == "novo@teste.com"
    assert client.get("/api/usuarios/me", headers=h).json()["nome"] == "Novo Nome"


def test_recuperar_senha_com_codigo(client):
    autenticar(client, email="rec@teste.com")
    r = client.post("/api/usuarios/recuperar-senha/solicitar", json={"email": "rec@teste.com"})
    assert r.status_code == 200
    codigo = r.json()["codigo_dev"]

    # segundo pedido dentro de 1 minuto não gera outro código
    assert client.post("/api/usuarios/recuperar-senha/solicitar", json={"email": "rec@teste.com"}).json().get("codigo_dev") is None

    # e-mail inexistente: mesma resposta, sem código
    r = client.post("/api/usuarios/recuperar-senha/solicitar", json={"email": "naoexiste@teste.com"})
    assert r.status_code == 200 and r.json().get("codigo_dev") is None

    errado = "000000" if codigo != "000000" else "111111"
    r = client.post("/api/usuarios/recuperar-senha/redefinir", json={"email": "rec@teste.com", "codigo": errado, "nova_senha": "novasenha"})
    assert r.status_code == 400

    r = client.post("/api/usuarios/recuperar-senha/redefinir", json={"email": "rec@teste.com", "codigo": codigo, "nova_senha": "novasenha"})
    assert r.status_code == 200
    assert client.post("/api/usuarios/login", json={"email": "rec@teste.com", "senha": "novasenha"}).status_code == 200
    # o código só vale uma vez
    r = client.post("/api/usuarios/recuperar-senha/redefinir", json={"email": "rec@teste.com", "codigo": codigo, "nova_senha": "outrasenha"})
    assert r.status_code == 400


def test_excluir_conta_apaga_tudo_em_cascata(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    client.post(f"/api/pets/{pet['id']}/eventos", json={"tipo": "Vacina", "nome": "V10", "data": "2026-10-01T00:00:00"}, headers=h)
    client.post(f"/api/pets/{pet['id']}/fotos", json={"url_imagem": FOTO}, headers=h)

    assert client.delete("/api/usuarios/me", headers=h).status_code == 204
    assert client.post("/api/usuarios/login", json={"email": "tutor@teste.com", "senha": "123456"}).status_code == 401

    db = SessionLocal()
    try:
        for modelo in (models.Usuario, models.Pet, models.Evento, models.FotoPet):
            assert db.query(modelo).count() == 0
    finally:
        db.close()


# ------------------------------------------------------------------ pets (UC6–UC8)
def test_pet_crud_e_normalizacao(client):
    h = autenticar(client)
    pet = criar_pet(client, h, raca="  ", foto="file:///data/user/0/foto.jpg")
    assert pet["especie"] == "CACHORRO"  # "Cão" normalizado
    assert pet["raca"] is None and pet["foto"] is None

    r = client.put(f"/api/pets/{pet['id']}", json={"nome": "Rex II", "especie": "GATO", "foto": FOTO}, headers=h)
    assert r.status_code == 200 and r.json()["nome"] == "Rex II" and r.json()["foto"] == FOTO

    assert len(client.get("/api/pets", headers=h).json()) == 1
    assert client.delete(f"/api/pets/{pet['id']}", headers=h).status_code == 204
    assert client.get(f"/api/pets/{pet['id']}", headers=h).status_code == 404


def test_pet_validacoes(client):
    h = autenticar(client)
    r = client.post("/api/pets", json={"nome": "X", "especie": "Gato", "data_nascimento": "2999-01-01"}, headers=h)
    assert r.status_code == 422 and "futuro" in r.json()["detail"]
    r = client.post("/api/pets", json={"nome": "", "especie": "Gato"}, headers=h)
    assert r.status_code == 422
    r = client.post("/api/pets", json={"nome": "X", "especie": "Gato", "peso": -3}, headers=h)
    assert r.status_code == 422


def test_isolamento_entre_tutores(client):
    a = autenticar(client, email="a@teste.com")
    b = autenticar(client, email="b@teste.com")
    pet = criar_pet(client, a)
    assert client.get("/api/pets", headers=b).json() == []
    assert client.get(f"/api/pets/{pet['id']}", headers=b).status_code == 404
    assert client.put(f"/api/pets/{pet['id']}", json={"nome": "Hack", "especie": "Gato"}, headers=b).status_code == 404
    assert client.delete(f"/api/pets/{pet['id']}", headers=b).status_code == 404
    assert client.get(f"/api/pets/{pet['id']}/eventos", headers=b).status_code == 404


# ------------------------------------------------------------------ fotos (UC9–UC10)
def test_galeria_de_fotos(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    r = client.post(f"/api/pets/{pet['id']}/fotos", json={"url_imagem": FOTO}, headers=h)
    assert r.status_code == 201
    foto_id = r.json()["id"]

    assert client.post(f"/api/pets/{pet['id']}/fotos", json={"url_imagem": "file:///x.jpg"}, headers=h).status_code == 422

    r = client.patch(f"/api/fotos/{foto_id}", json={"descricao": "No parque"}, headers=h)
    assert r.json()["descricao"] == "No parque"
    assert len(client.get(f"/api/pets/{pet['id']}/fotos", headers=h).json()) == 1
    assert client.delete(f"/api/fotos/{foto_id}", headers=h).status_code == 204
    assert client.get(f"/api/pets/{pet['id']}/fotos", headers=h).json() == []


# ------------------------------------------------------------------ eventos (UC11–UC14)
def test_eventos_crud_e_filtros(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    base = f"/api/pets/{pet['id']}/eventos"

    r = client.post(base, json={"tipo": "Vacina", "nome": "V10", "data": "2026-10-01T00:00:00", "custo": 120, "proxima_dose": "2027-10-01T00:00:00", "notificacao_ativa": True}, headers=h)
    assert r.status_code == 201
    ev = r.json()
    assert ev["tipo"] == "VACINA" and ev["pet_nome"] == "Rex" and ev["notificacao_ativa"] is True
    client.post(base, json={"tipo": "CONSULTA", "nome": "Rotina", "data": "2026-11-05T00:00:00", "custo": 80}, headers=h)

    assert len(client.get(base, headers=h).json()) == 2
    assert [e["nome"] for e in client.get(base + "?tipo=vacina", headers=h).json()] == ["V10"]
    assert [e["nome"] for e in client.get(base + "?inicio=2026-11-01&fim=2026-11-30", headers=h).json()] == ["Rotina"]
    assert client.get(base + "?tipo=banana", headers=h).status_code == 400
    assert len(client.get("/api/eventos", headers=h).json()) == 2

    r = client.put(f"/api/eventos/{ev['id']}", json={"tipo": "VACINA", "nome": "V10 (reforço)", "data": "2026-10-01T00:00:00", "custo": 130}, headers=h)
    assert r.status_code == 200 and r.json()["nome"] == "V10 (reforço)" and r.json()["notificacao_ativa"] is False

    assert client.delete(f"/api/eventos/{ev['id']}", headers=h).status_code == 204
    assert client.get(f"/api/eventos/{ev['id']}", headers=h).status_code == 404


def test_evento_validacoes(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    base = f"/api/pets/{pet['id']}/eventos"
    r = client.post(base, json={"tipo": "Banho", "nome": "x", "data": "2026-10-01T00:00:00"}, headers=h)
    assert r.status_code == 422
    r = client.post(base, json={"tipo": "VACINA", "nome": "x", "data": "2026-10-01T00:00:00", "proxima_dose": "2026-01-01T00:00:00"}, headers=h)
    assert r.status_code == 422
    r = client.post(base, json={"tipo": "VACINA", "nome": "x", "data": "2026-10-01T00:00:00", "notificacao_ativa": True}, headers=h)
    assert r.status_code == 422


# ------------------------------------------------------------------ notificações (UC15)
def test_notificacoes_sem_duplicar_e_limpeza_ao_desligar_lembrete(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    ev = client.post(
        f"/api/pets/{pet['id']}/eventos",
        json={"tipo": "VACINA", "nome": "V10", "data": "2026-10-01T00:00:00", "proxima_dose": "2027-10-01T00:00:00", "notificacao_ativa": True},
        headers=h,
    ).json()

    corpo = {"mensagem": "V10 - Rex", "data_agendada": "2027-09-30T12:00:00.000Z", "evento_id": ev["id"]}
    n1 = client.post("/api/notificacoes", json=corpo, headers=h)
    n2 = client.post("/api/notificacoes", json=corpo, headers=h)
    assert n1.status_code == 201 and n2.status_code == 201 and n1.json()["id"] == n2.json()["id"]
    assert len(client.get("/api/notificacoes", headers=h).json()) == 1

    r = client.patch(f"/api/notificacoes/{n1.json()['id']}/lida", headers=h)
    assert r.json()["lida"] is True
    assert client.get("/api/notificacoes?lida=false", headers=h).json() == []

    # desligar o lembrete no evento remove a notificação
    client.put(f"/api/eventos/{ev['id']}", json={"tipo": "VACINA", "nome": "V10", "data": "2026-10-01T00:00:00", "notificacao_ativa": False}, headers=h)
    assert client.get("/api/notificacoes", headers=h).json() == []


# ------------------------------------------------------------------ relatórios (UC18–UC19), dashboard (UC16), gastos (UC14)
def test_relatorios(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    r = client.post("/api/relatorios", json={"titulo": "Relatório de Rex", "pet_id": pet["id"], "periodo_inicio": "2026-01-01", "periodo_fim": "2026-12-31"}, headers=h)
    assert r.status_code == 201
    rid = r.json()["id"]
    r = client.post(f"/api/relatorios/{rid}/compartilhar", json={"destinatario": "vet@clinica.com"}, headers=h)
    assert r.json()["compartilhado_com"] == "vet@clinica.com"
    assert len(client.get("/api/relatorios", headers=h).json()) == 1

    r = client.post("/api/relatorios", json={"titulo": "x", "pet_id": pet["id"], "periodo_inicio": "2026-05-01", "periodo_fim": "2026-01-01"}, headers=h)
    assert r.status_code == 422
    outro = autenticar(client, email="outro@teste.com")
    assert client.post("/api/relatorios", json={"titulo": "x", "pet_id": pet["id"]}, headers=outro).status_code == 404


def test_dashboard_e_resumo_de_gastos(client):
    h = autenticar(client)
    pet = criar_pet(client, h)
    base = f"/api/pets/{pet['id']}/eventos"
    client.post(base, json={"tipo": "VACINA", "nome": "A", "data": "2026-01-10T00:00:00", "custo": 100}, headers=h)
    client.post(base, json={"tipo": "CONSULTA", "nome": "B", "data": "2026-02-10T00:00:00", "custo": 50.5}, headers=h)
    client.post(base, json={"tipo": "VACINA", "nome": "C", "data": "2026-03-10T00:00:00", "custo": 20, "proxima_dose": "2999-01-01T00:00:00"}, headers=h)

    d = client.get("/api/dashboard", headers=h).json()
    assert d["total_pets"] == 1 and d["total_eventos"] == 3 and d["total_gastos"] == 170.5
    assert [e["nome"] for e in d["proximos_eventos"]] == ["C"]

    g = client.get("/api/gastos/resumo", headers=h).json()
    assert g["total"] == 170.5
    assert {t["tipo"]: t["total"] for t in g["por_tipo"]} == {"VACINA": 120.0, "CONSULTA": 50.5}
    assert [m["mes"] for m in g["por_mes"]] == ["2026-01", "2026-02", "2026-03"]
    assert g["por_pet"][0]["pet_nome"] == "Rex"

    g = client.get("/api/gastos/resumo?inicio=2026-02-01&fim=2026-02-28", headers=h).json()
    assert g["total"] == 50.5


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["banco"] == "ok"


def test_rbac_admin_x_tutor(client):
    tutor = autenticar(client, email="tutor@teste.com")
    admin = autenticar(client, email="admin@teste.com", nome="Admin")
    assert client.get("/api/usuarios/me", headers=admin).json()["papel"] == "ADMIN"
    assert client.get("/api/usuarios/me", headers=tutor).json()["papel"] == "TUTOR"

    # tutor comum e requisição sem token não acessam a área administrativa
    assert client.get("/api/admin/usuarios", headers=tutor).status_code == 403
    assert client.get("/api/admin/usuarios").status_code == 401

    lista = client.get("/api/admin/usuarios", headers=admin)
    assert lista.status_code == 200 and len(lista.json()) == 2

    alvo = next(u for u in lista.json() if u["email"] == "tutor@teste.com")
    assert client.put(f"/api/admin/usuarios/{alvo['id']}/papel", json={"papel": "XYZ"}, headers=admin).status_code == 422
    assert client.delete(f"/api/admin/usuarios/{alvo['id']}", headers=admin).status_code == 204
    adm = next(u for u in lista.json() if u["email"] == "admin@teste.com")
    assert client.delete(f"/api/admin/usuarios/{adm['id']}", headers=admin).status_code == 400  # não exclui a si mesmo
