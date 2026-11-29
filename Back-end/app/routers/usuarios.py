from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import emailer, models, schemas, security
from ..config import settings
from ..database import get_db
from ..deps import get_usuario_atual

router = APIRouter(prefix="/api/usuarios", tags=["Conta (UC1–UC5)"])

MSG_RECUPERACAO = "Se o e-mail estiver cadastrado, enviaremos um código de 6 dígitos para redefinir a senha."


def _por_email(db: Session, email: str):
    return db.query(models.Usuario).filter(func.lower(models.Usuario.email) == email.lower()).first()


@router.post("", response_model=schemas.UsuarioResponse, status_code=201, summary="UC1 — Cadastrar tutor")
def cadastrar(dados: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    if _por_email(db, dados.email):
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")
    papel = "ADMIN" if dados.email in settings.ADMIN_EMAILS else "TUTOR"
    usuario = models.Usuario(nome=dados.nome, email=dados.email, senha_hash=security.gerar_hash_senha(dados.senha), papel=papel)
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/login", response_model=schemas.TokenResponse, summary="UC2 — Fazer login (JWT)")
def login(dados: schemas.LoginRequest, db: Session = Depends(get_db)):
    usuario = _por_email(db, dados.email)
    if not usuario or not security.verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")
    return {"access_token": security.criar_token_acesso(usuario.id, usuario.papel), "token_type": "bearer"}


@router.get("/me", response_model=schemas.UsuarioResponse, summary="Dados do tutor logado")
def obter_me(usuario: models.Usuario = Depends(get_usuario_atual)):
    return usuario


@router.put("/me", response_model=schemas.UsuarioResponse, summary="UC3 — Editar perfil do tutor")
def editar_me(
    dados: schemas.UsuarioUpdate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    outro = _por_email(db, dados.email)
    if outro and outro.id != usuario.id:
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")
    usuario.nome = dados.nome
    usuario.email = dados.email
    db.commit()
    db.refresh(usuario)
    return usuario  # o token usa o id, então continua válido mesmo se o e-mail mudou


@router.delete("/me", status_code=204, summary="UC4 — Excluir conta (e todos os dados)")
def excluir_me(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.delete(usuario)  # cascata: pets, eventos, fotos, notificações, relatórios e códigos
    db.commit()
    return Response(status_code=204)


@router.put("/me/senha", response_model=schemas.Mensagem, summary="Alterar senha (logado)")
def alterar_senha(
    dados: schemas.AlterarSenha,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    if not security.verificar_senha(dados.senha_atual, usuario.senha_hash):
        raise HTTPException(status_code=400, detail="Senha atual incorreta")
    usuario.senha_hash = security.gerar_hash_senha(dados.nova_senha)
    db.commit()
    return {"detail": "Senha alterada com sucesso"}


# ------------------------------------------------------------------ UC5 — Recuperar senha
@router.post(
    "/recuperar-senha/solicitar",
    response_model=schemas.Mensagem,
    summary="UC5 (passo 1) — Enviar código de recuperação por e-mail",
)
def solicitar_recuperacao(
    dados: schemas.SolicitarRecuperacao,
    tarefas: BackgroundTasks,
    db: Session = Depends(get_db),
):
    resposta = {"detail": MSG_RECUPERACAO}
    usuario = _por_email(db, dados.email)
    if not usuario:
        return resposta  # mesma resposta: não revela se o e-mail existe

    ultimo = (
        db.query(models.CodigoRecuperacao)
        .filter(models.CodigoRecuperacao.usuario_id == usuario.id)
        .order_by(models.CodigoRecuperacao.criado_em.desc())
        .first()
    )
    if ultimo and ultimo.criado_em and security.agora() - ultimo.criado_em < timedelta(seconds=60):
        return resposta  # no máximo 1 pedido por minuto

    db.query(models.CodigoRecuperacao).filter(models.CodigoRecuperacao.usuario_id == usuario.id).delete()
    codigo = security.gerar_codigo()
    db.add(
        models.CodigoRecuperacao(
            usuario_id=usuario.id,
            codigo_hash=security.hash_codigo(codigo, usuario.id),
            criado_em=security.agora(),
            expira_em=security.agora() + timedelta(minutes=settings.RESET_CODE_EXPIRE_MINUTES),
        )
    )
    db.commit()

    tarefas.add_task(emailer.enviar_codigo_recuperacao, usuario.email, usuario.nome, codigo)
    if settings.DEV_EXPOSE_RESET_CODE:
        resposta["codigo_dev"] = codigo
    return resposta


@router.post(
    "/recuperar-senha/redefinir",
    response_model=schemas.Mensagem,
    summary="UC5 (passo 2) — Redefinir a senha com o código recebido",
)
def redefinir_senha(dados: schemas.RedefinirSenha, db: Session = Depends(get_db)):
    invalido = HTTPException(status_code=400, detail="Código inválido ou expirado")
    usuario = _por_email(db, dados.email)
    if not usuario:
        raise invalido
    registro = (
        db.query(models.CodigoRecuperacao)
        .filter(models.CodigoRecuperacao.usuario_id == usuario.id)
        .order_by(models.CodigoRecuperacao.criado_em.desc())
        .first()
    )
    if not registro or registro.expira_em < security.agora() or registro.tentativas >= settings.RESET_CODE_MAX_ATTEMPTS:
        raise invalido

    if not security.codigo_confere(dados.codigo, usuario.id, registro.codigo_hash):
        registro.tentativas += 1
        db.commit()
        raise invalido

    usuario.senha_hash = security.gerar_hash_senha(dados.nova_senha)
    db.query(models.CodigoRecuperacao).filter(models.CodigoRecuperacao.usuario_id == usuario.id).delete()
    db.commit()
    return {"detail": "Senha redefinida com sucesso"}
