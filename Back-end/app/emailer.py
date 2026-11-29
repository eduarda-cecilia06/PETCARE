import html
import json
import logging
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage
from email.utils import parseaddr

from .config import settings

log = logging.getLogger("petcare.email")

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class FalhaEnvio(Exception):
    """Não foi possível entregar o e-mail ao provedor."""


def configurado() -> bool:
    return bool(settings.BREVO_API_KEY)


def provedor() -> str:
    return "brevo" if settings.BREVO_API_KEY else ("smtp")


def _remetente() -> tuple[str, str]:
    nome, email = parseaddr(settings.MAIL_FROM or "")
    if not email:
        raise FalhaEnvio("MAIL_FROM não configurado (use: PetCare <petcarecompanymobile@gmail.com>)")
    return (nome or "PetCare"), email


def _enviar_brevo(destino: str, nome_destino: str, assunto: str, texto: str, corpo_html: str) -> None:
    nome_rem, email_rem = _remetente()
    corpo = json.dumps(
        {
            "sender": {"name": nome_rem, "email": email_rem},
            "to": [{"email": destino, "name": nome_destino or destino}],
            "subject": assunto,
            "htmlContent": corpo_html,
            "textContent": texto,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        BREVO_URL,
        data=corpo,
        method="POST",
        headers={
            "api-key": settings.BREVO_API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "PetCare-API/4.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status not in (200, 201, 202):
                raise FalhaEnvio(f"Brevo respondeu {resp.status}")
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "ignore")[:300]
        raise FalhaEnvio(f"Brevo recusou o envio ({e.code}): {detalhe}") from e
    except urllib.error.URLError as e:
        raise FalhaEnvio(f"Sem conexão com a Brevo: {e.reason}") from e


def _enviar_smtp(destino: str, assunto: str, texto: str, corpo_html: str) -> None:
    nome_rem, email_rem = _remetente()
    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = f"{nome_rem} <{email_rem}>"
    msg["To"] = destino
    msg.set_content(texto)
    msg.add_alternative(corpo_html, subtype="html")
    try:
        if settings.SMTP_PORT == 465:
            servidor = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20)
        else:
            servidor = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20)
        with servidor as smtp:
            if settings.SMTP_PORT != 465 and settings.SMTP_STARTTLS:
                smtp.starttls()
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        raise FalhaEnvio(f"Falha no SMTP: {e}") from e


def enviar(destino: str, nome_destino: str, assunto: str, texto: str, corpo_html: str) -> None:
    if settings.BREVO_API_KEY:
        _enviar_brevo(destino, nome_destino, assunto, texto, corpo_html)
    elif settings.SMTP_HOST:
        _enviar_smtp(destino, assunto, texto, corpo_html)
    else:
        raise FalhaEnvio("Nenhum provedor de e-mail configurado.")
    log.info("E-mail '%s' enviado para %s via %s", assunto, destino, provedor())


def enviar_codigo_recuperacao(destino: str, nome: str, codigo: str) -> None:
    """Envia o código de 6 dígitos. Levanta FalhaEnvio se não conseguir entregar ao provedor."""
    minutos = settings.RESET_CODE_EXPIRE_MINUTES
    assunto = "PetCare — código para redefinir sua senha"
    texto = (
        f"Olá, {nome}!\n\n"
        f"Seu código para redefinir a senha do PetCare é: {codigo}\n"
        f"Ele vale por {minutos} minutos.\n\n"
        "Se você não pediu a redefinição, ignore este e-mail.\n"
    )
    corpo_html = f"""<!DOCTYPE html><html><body style="margin:0;background:#f4f6f4;font-family:Arial,Helvetica,sans-serif;">
<div style="max-width:480px;margin:0 auto;padding:24px;">
  <div style="background:#16a34a;color:#fff;border-radius:16px 16px 0 0;padding:18px 24px;font-size:20px;font-weight:bold;">🐾 PetCare</div>
  <div style="background:#fff;border:1px solid #e2e8f0;border-top:0;border-radius:0 0 16px 16px;padding:24px;color:#0f172a;">
    <p style="margin:0 0 12px;">Olá, <b>{html.escape(nome)}</b>!</p>
    <p style="margin:0 0 16px;">Use o código abaixo para redefinir a sua senha:</p>
    <div style="font-size:34px;letter-spacing:8px;font-weight:bold;text-align:center;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;padding:16px;color:#15803d;">{codigo}</div>
    <p style="margin:16px 0 0;color:#64748b;font-size:13px;">O código vale por {minutos} minutos. Se você não pediu a redefinição, ignore este e-mail.</p>
  </div>
</div></body></html>"""
    enviar(destino, nome, assunto, texto, corpo_html)
