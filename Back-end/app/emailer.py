import logging
import smtplib
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("petcare.email")


def enviar_codigo_recuperacao(destino: str, nome: str, codigo: str) -> None:
    """Envia o código por SMTP. Sem SMTP configurado, só registra no log do servidor (desenvolvimento)."""
    if not settings.SMTP_HOST:
        log.warning("SMTP não configurado. Código de recuperação de %s: %s", destino, codigo)
        return

    msg = EmailMessage()
    msg["Subject"] = "PetCare — código para redefinir sua senha"
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = destino
    msg.set_content(
        f"Olá, {nome}!\n\n"
        f"Seu código para redefinir a senha do PetCare é: {codigo}\n"
        f"Ele vale por {settings.RESET_CODE_EXPIRE_MINUTES} minutos.\n\n"
        "Se você não pediu a redefinição, ignore este e-mail.\n"
    )
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
            smtp.starttls()
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(msg)
        log.info("Código de recuperação enviado para %s", destino)
    except Exception:
        log.exception("Falha ao enviar e-mail de recuperação para %s", destino)
