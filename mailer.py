# -*- coding: utf-8 -*-
"""
Email sending module for Sincronizador XML.
Sends emails via SMTP with retry logic.
"""

import os
import time
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

logger = logging.getLogger("SincronizadorXML")

RETRY_INTERVAL = 60  # seconds between retries


def send_email(smtp_config, to_email, subject, html_body, attachments=None,
               on_status=None, stop_event=None):
    """
    Send an email with attachments. Retries indefinitely on failure.

    smtp_config: dict with server, port, tls, username, password
    to_email: recipient email address
    subject: email subject
    html_body: HTML content for the email body
    attachments: list of file paths to attach
    on_status: callback(str) for status updates
    stop_event: threading.Event to signal cancellation

    Returns True on success.
    """
    if attachments is None:
        attachments = []

    msg = MIMEMultipart()
    msg["From"] = smtp_config["username"]
    msg["To"] = to_email
    msg["Subject"] = subject

    # HTML body
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # Attachments
    for filepath in attachments:
        if not os.path.exists(filepath):
            continue
        try:
            with open(filepath, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=os.path.basename(filepath),
            )
            msg.attach(part)
        except IOError as e:
            logger.error("Erro ao anexar arquivo %s: %s", filepath, e)

    # Send with retry
    attempt = 0
    while True:
        if stop_event and stop_event.is_set():
            logger.info("Envio cancelado pelo usuario.")
            return False

        attempt += 1
        try:
            if on_status:
                if attempt == 1:
                    on_status("Conectando ao servidor SMTP...")
                else:
                    on_status("Tentativa {} - Reconectando ao SMTP...".format(attempt))

            server = smtplib.SMTP(smtp_config["server"], int(smtp_config["port"]),
                                  timeout=3600)
            server.ehlo()
            if smtp_config.get("tls", True):
                server.starttls()
                server.ehlo()
            server.login(smtp_config["username"], smtp_config["password"])

            if on_status:
                on_status("Enviando email...")

            server.sendmail(smtp_config["username"], to_email, msg.as_string())
            server.quit()

            logger.info("Email enviado com sucesso para %s", to_email)
            if on_status:
                on_status("Email enviado com sucesso!")
            return True

        except (smtplib.SMTPException, IOError, OSError) as e:
            logger.warning("Falha no envio (tentativa %d): %s", attempt, e)
            if on_status:
                on_status("Falha no envio. Tentando novamente em {}s...".format(
                    RETRY_INTERVAL))

            # Wait with periodic checks for stop signal
            for _ in range(RETRY_INTERVAL):
                if stop_event and stop_event.is_set():
                    return False
                time.sleep(1)
