# -*- coding: utf-8 -*-
"""
Scheduler module for Sincronizador XML.
Checks if the previous month's XMLs need to be sent and triggers the send.
"""

import time
import threading
import logging
from datetime import datetime, timedelta

import config
from xml_parser import parse_month_data, format_cnpj
from compressor import compress_month_xmls, cleanup_zip_files
from summary import generate_summary_html
from mailer import send_email

logger = logging.getLogger("SincronizadorXML")

CHECK_INTERVAL = 3600  # Check every hour


def get_previous_month():
    """
    Get the previous month as (year, month) tuple and period string 'AAAAMM'.
    """
    today = datetime.now()
    first_of_month = today.replace(day=1)
    last_month = first_of_month - timedelta(days=1)
    year = last_month.year
    month = last_month.month
    period = "{:04d}{:02d}".format(year, month)
    return year, month, period


def get_period_for(year, month):
    """Get period string 'AAAAMM' for given year and month."""
    return "{:04d}{:02d}".format(year, month)


def get_period_display(year, month):
    """Get display string 'MM/YYYY' for given year and month."""
    return "{:02d}/{:04d}".format(month, year)


def send_for_period(amsoft_path, year, month, smtp_config, to_email,
                    on_status=None, stop_event=None):
    """
    Process and send XMLs for a specific AMSOFT path and period.
    Returns True on success, False on failure.
    """
    period = get_period_for(year, month)
    period_display = get_period_display(year, month)

    if on_status:
        on_status("Analisando XMLs de {} em {}...".format(period_display, amsoft_path))

    # Parse XMLs
    month_data = parse_month_data(amsoft_path, period)

    if not month_data["xml_dirs"]:
        logger.warning("Nenhum XML encontrado em %s para o periodo %s",
                       amsoft_path, period)
        if on_status:
            on_status("Nenhum XML encontrado para {} em {}.".format(
                period_display, amsoft_path))
        return True  # Nothing to send is not a failure

    # Generate summary HTML
    if on_status:
        on_status("Gerando resumo...")

    html_body = generate_summary_html(month_data, period_display)

    # Compress XMLs
    if on_status:
        on_status("Compactando XMLs...")

    period_file = "{:02d}_{:04d}".format(month, year)
    zip_files = compress_month_xmls(month_data["xml_dirs"], period_file)

    if not zip_files:
        logger.warning("Nenhum arquivo ZIP gerado para %s", period)
        if on_status:
            on_status("Nenhum arquivo para enviar.")
        return True

    # Build email subject
    company = month_data["company"]
    cnpj_fmt = format_cnpj(company["cnpj"]) if company["cnpj"] else ""
    razao = company["razao_social"] or ""
    subject = u"Arquivos XMLs {} {} {}".format(period_display, razao, cnpj_fmt).strip()

    # Send email
    if on_status:
        on_status("Enviando email...")

    try:
        success = send_email(
            smtp_config=smtp_config,
            to_email=to_email,
            subject=subject,
            html_body=html_body,
            attachments=zip_files,
            on_status=on_status,
            stop_event=stop_event,
        )
        return success
    finally:
        # Cleanup ZIP files regardless
        cleanup_zip_files(zip_files)


def auto_send_check(on_status=None, stop_event=None):
    """
    Check if any AMSOFT paths need to send their previous month data.
    Returns True if all sends were successful (or nothing needed to be sent).
    """
    cfg = config.load()
    if not config.is_configured(cfg):
        return False

    year, month, period = get_previous_month()
    amsoft_paths = cfg.get("amsoft_paths", [])
    smtp_config = cfg.get("smtp", {})
    to_email = cfg.get("accountant_email", "")

    all_success = True
    for amsoft_path in amsoft_paths:
        last = config.get_last_sent(cfg, amsoft_path)
        if last == period:
            logger.info("Ja enviado %s para %s, pulando.", period, amsoft_path)
            continue

        logger.info("Enviando XMLs de %s para %s", period, amsoft_path)
        success = send_for_period(
            amsoft_path=amsoft_path,
            year=year,
            month=month,
            smtp_config=smtp_config,
            to_email=to_email,
            on_status=on_status,
            stop_event=stop_event,
        )

        if success:
            config.set_last_sent(cfg, amsoft_path, period)
            logger.info("Envio concluido para %s periodo %s", amsoft_path, period)
        else:
            all_success = False
            logger.error("Falha no envio para %s periodo %s", amsoft_path, period)

    return all_success


class SchedulerThread(threading.Thread):
    """Background thread that periodically checks for auto-send."""

    def __init__(self):
        super(SchedulerThread, self).__init__()
        self.daemon = True
        self.stop_event = threading.Event()
        self._status_callback = None

    def set_status_callback(self, callback):
        self._status_callback = callback

    def run(self):
        """Run the scheduler loop."""
        # Initial check after 10 seconds
        if not self.stop_event.wait(10):
            self._check()

        # Then check periodically
        while not self.stop_event.is_set():
            if not self.stop_event.wait(CHECK_INTERVAL):
                self._check()

    def _check(self):
        """Perform auto-send check."""
        try:
            auto_send_check(
                on_status=self._status_callback,
                stop_event=self.stop_event,
            )
        except Exception as e:
            logger.error("Erro no auto-send: %s", e)

    def stop(self):
        """Signal the scheduler to stop."""
        self.stop_event.set()
