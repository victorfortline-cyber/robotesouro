from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

import requests

from .config import AlertConfig

logger = logging.getLogger(__name__)


class AlertService:
    def __init__(self, config: AlertConfig):
        self._config = config

    def send(self, subject: str, message: str) -> None:
        logger.info("Enviando alerta: %s", subject)
        if self._config.email_enabled:
            self._send_email(subject, message)
        if self._config.telegram_enabled:
            self._send_telegram(f"{subject}\n{message}")

    def _send_email(self, subject: str, message: str) -> None:
        if not all([
            self._config.email_from,
            self._config.email_to,
            self._config.smtp_host,
            self._config.smtp_user,
            self._config.smtp_password,
        ]):
            logger.warning("Configuração de e-mail incompleta. Alerta não enviado por e-mail.")
            return

        msg = EmailMessage()
        msg["From"] = self._config.email_from
        msg["To"] = self._config.email_to
        msg["Subject"] = subject
        msg.set_content(message)

        with smtplib.SMTP(self._config.smtp_host, self._config.smtp_port) as smtp:
            smtp.starttls()
            smtp.login(self._config.smtp_user, self._config.smtp_password)
            smtp.send_message(msg)

    def _send_telegram(self, text: str) -> None:
        if not self._config.telegram_bot_token or not self._config.telegram_chat_id:
            logger.warning("Configuração de Telegram incompleta. Alerta não enviado no Telegram.")
            return

        url = f"https://api.telegram.org/bot{self._config.telegram_bot_token}/sendMessage"
        payload = {"chat_id": self._config.telegram_chat_id, "text": text}
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
