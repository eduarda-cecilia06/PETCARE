import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import emailer, imagens, models, schemas, security
from ..config import settings
from ..database import get_db
from ..deps import get_usuario_atual

log = logging.getLogger("petcare.usuarios")

router = APIRouter(prefix="/api/usuarios", tags=["Conta"])

MSG_RECUPERACAO = "Se o e-mail estiver cadastrado, enviaremos um código de 6 dígitos para redefinir a senha."


def _por_email(db: Session, email: str):
    return db.query(models.Usuario).filter(func.lower(models.Usuario.email) == email.lower()).first()


@router.post("", response_model=schemas.UsuarioResponse, status_code=201, summary="Cadastrar tutor")
def cadastrar(dados: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    if _por_email(db, dados.email):
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")
    usuario = models.Usuario(nome=dados.nome, email=dados.email, senha_hash=security.gerar_hash_senha(dados.senha))
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/login", response_model=schemas.TokenResponse, summary="Fazer login")
def login(dados: schemas.LoginRequest, db: Session = Depends(get_db)):
    usuario = _por_email(db, dados.email)
    if not usuario or not security.verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")
    return {"access_token": security.criar_token_acesso(usuario.id), "token_type": "bearer"}


@router.get("/me", response_model=schemas.UsuarioResponse, summary="Dados do tutor logado")
def obter_me(usuario: models.Usuario = Depends(get_usuario_atual)):
    return usuario


@router.put("/me", response_model=schemas.UsuarioResponse, summary="Editar perfil do tutor")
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
    return usuario  


@router.delete("/me", status_code=204, summary="Excluir conta")
def excluir_me(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    db.query(models.Imagem).filter(models.Imagem.usuario_id == usuario.id).delete(synchronize_session=False)
    db.delete(usuario)  
    db.commit()
    return Response(status_code=204)


@router.put("/me/foto", response_model=schemas.UsuarioResponse, summary="Definir/trocar a foto de perfil do tutor")
def definir_foto(
    dados: schemas.FotoUsuario,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_usuario_atual),
):
    antiga = usuario.foto
    nova = imagens.salvar(db, usuario.id, dados.foto)
    usuario.foto = nova
    if antiga and antiga != nova:
        imagens.apagar(db, usuario.id, antiga)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.delete("/me/foto", response_model=schemas.UsuarioResponse, summary="Remover a foto de perfil do tutor")
def remover_foto(db: Session = Depends(get_db), usuario: models.Usuario = Depends(get_usuario_atual)):
    antiga = usuario.foto
    usuario.foto = None
    imagens.apagar(db, usuario.id, antiga)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.put("/me/senha", response_model=schemas.Mensagem, summary="Alterar senha")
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

@router.post(
    "/recuperar-senha/solicitar",
    response_model=schemas.Mensagem,
    summary="Enviar código de recuperação por e-mail",
)
def solicitar_recuperacao(dados: schemas.SolicitarRecuperacao, db: Session = Depends(get_db)):
    if not emailer.configurado() and not settings.DEV_EXPOSE_RESET_CODE:
        raise HTTPException(status_code=503, detail="O envio de e-mails não está configurado no servidor. Avise o administrador do app.")

    resposta = {"detail": MSG_RECUPERACAO}
    usuario = _por_email(db, dados.email)
    if not usuario:
        return resposta  

    ultimo = (
        db.query(models.CodigoRecuperacao)
        .filter(models.CodigoRecuperacao.usuario_id == usuario.id)
        .order_by(models.CodigoRecuperacao.criado_em.desc())
        .first()
    )
    if ultimo and ultimo.criado_em and security.agora() - ultimo.criado_em < timedelta(seconds=60):
        return resposta  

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

    if emailer.configurado():
        try:
            emailer.enviar_codigo_recuperacao(usuario.email, usuario.nome, codigo)
        except emailer.FalhaEnvio:
            log.exception("Falha ao enviar o código de recuperação para %s", usuario.email)
            db.query(models.CodigoRecuperacao).filter(models.CodigoRecuperacao.usuario_id == usuario.id).delete()
            db.commit()
            raise HTTPException(status_code=502, detail="Não foi possível enviar o e-mail agora. Tente novamente em instantes.")
    if settings.DEV_EXPOSE_RESET_CODE:
        resposta["codigo_dev"] = codigo
    return resposta


@router.post(
    "/recuperar-senha/redefinir",
    response_model=schemas.Mensagem,
    summary="Redefinir a senha com o código recebido",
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
