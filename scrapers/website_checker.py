"""Website Checker — verifica existência, HTTPS, velocidade e conteúdo."""

from __future__ import annotations

import ssl
import socket
import time
from typing import Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

import config
from crm.lead import Lead, WebsiteInfo
from utils.logger import get_logger
from utils.helpers import normalizar_url, truncar

log = get_logger("website_checker")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def _verificar_ssl(hostname: str) -> bool:
    """Verifica se o certificado SSL é válido."""
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.socket(), server_hostname=hostname) as s:
            s.settimeout(5)
            s.connect((hostname, 443))
        return True
    except Exception:
        return False


def analisar_website(url: str) -> WebsiteInfo:
    """
    Analisa um website e retorna métricas detalhadas.

    Args:
        url: URL do website a analisar.

    Returns:
        WebsiteInfo com todos os dados recolhidos.
    """
    url = normalizar_url(url)
    if not url:
        return WebsiteInfo()

    parsed = urlparse(url)
    hostname = parsed.netloc

    info = WebsiteInfo(url=url)

    try:
        inicio = time.monotonic()
        with httpx.Client(
            headers=HEADERS,
            timeout=config.REQUEST_TIMEOUT,
            follow_redirects=True,
            verify=False,  # verificamos SSL manualmente
        ) as client:
            resp = client.get(url)

        info.tempo_resposta_ms = round((time.monotonic() - inicio) * 1000, 1)
        info.http_code = resp.status_code
        info.ativo = resp.status_code < 400

        # HTTPS e SSL
        final_url = str(resp.url)
        info.https = final_url.startswith("https://")
        if info.https:
            info.ssl_valido = _verificar_ssl(hostname)

        # Parsing HTML
        if info.ativo and "text/html" in resp.headers.get("content-type", ""):
            soup = BeautifulSoup(resp.text, "html.parser")

            title = soup.find("title")
            info.title = truncar(title.get_text(strip=True), 120) if title else None

            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc and meta_desc.get("content"):
                info.meta_description = truncar(meta_desc["content"], 200)

            h1 = soup.find("h1")
            info.h1 = truncar(h1.get_text(strip=True), 120) if h1 else None

    except httpx.TimeoutException:
        info.erro = "Timeout"
        log.debug(f"Timeout: {url}")
    except Exception as exc:
        info.erro = str(exc)[:100]
        log.debug(f"Erro ao analisar {url}: {exc}")

    return info


def verificar_leads(leads: list[Lead], progresso_cb=None) -> list[Lead]:
    """
    Analisa o website de cada lead e actualiza website_info.

    Args:
        leads: Lista de leads a processar.
        progresso_cb: Callback opcional chamado após cada lead (para barra de progresso).

    Returns:
        Lista de leads com website_info preenchida.
    """
    com_site = [l for l in leads if l.tem_website]
    log.info(f"A verificar websites de [bold]{len(com_site)}[/bold] empresas...")

    for lead in com_site:
        lead.website_info = analisar_website(lead.website)
        status = "✅" if lead.website_info.ativo else "❌"
        ms = f"{lead.website_info.tempo_resposta_ms}ms" if lead.website_info.tempo_resposta_ms else "—"
        log.debug(f"  {status} {lead.nome} → {ms}")
        if progresso_cb:
            progresso_cb()

    return leads
