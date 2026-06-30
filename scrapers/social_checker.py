"""Social Checker — detecta presença em Facebook, Instagram, TikTok, LinkedIn."""

from __future__ import annotations

import re
from typing import Optional

import httpx

import config
from crm.lead import Lead, SocialInfo
from utils.logger import get_logger

log = get_logger("social_checker")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# Padrões de URL de redes sociais (para detectar nos websites)
SOCIAL_PATTERNS: dict[str, re.Pattern] = {
    "facebook":  re.compile(r"facebook\.com/(?!sharer|share|login|dialog)([\w.\-]+)", re.I),
    "instagram": re.compile(r"instagram\.com/([\w.\-]+)", re.I),
    "tiktok":    re.compile(r"tiktok\.com/@([\w.\-]+)", re.I),
    "linkedin":  re.compile(r"linkedin\.com/(?:company|in)/([\w.\-]+)", re.I),
}

# Slugs de fallback baseados no nome da empresa (pesquisa directa)
def _slug_candidatos(nome: str) -> list[str]:
    """Gera variações de slug a partir do nome da empresa."""
    limpo = re.sub(r"[^a-z0-9]", "", nome.lower())
    com_hifens = re.sub(r"[^a-z0-9]+", "-", nome.lower()).strip("-")
    return list(dict.fromkeys([limpo, com_hifens]))  # sem duplicados


def _extrair_das_redes(html: str) -> dict[str, Optional[str]]:
    """Extrai URLs de redes sociais do HTML de um website."""
    encontrados: dict[str, Optional[str]] = {k: None for k in SOCIAL_PATTERNS}
    for rede, pattern in SOCIAL_PATTERNS.items():
        match = pattern.search(html)
        if match:
            slug = match.group(1).rstrip("/")
            if rede == "facebook":
                encontrados[rede] = f"https://www.facebook.com/{slug}"
            elif rede == "instagram":
                encontrados[rede] = f"https://www.instagram.com/{slug}"
            elif rede == "tiktok":
                encontrados[rede] = f"https://www.tiktok.com/@{slug}"
            elif rede == "linkedin":
                encontrados[rede] = f"https://www.linkedin.com/company/{slug}"
    return encontrados


def _verificar_facebook_directo(nome: str, client: httpx.Client) -> Optional[str]:
    """Tenta encontrar página de Facebook pelo nome da empresa."""
    for slug in _slug_candidatos(nome):
        url = f"https://www.facebook.com/{slug}"
        try:
            resp = client.get(url, timeout=6)
            # Facebook redirige para login se a página não existir
            if resp.status_code == 200 and "login" not in str(resp.url):
                return url
        except Exception:
            pass
    return None


def analisar_social(lead: Lead) -> SocialInfo:
    """
    Detecta presença em redes sociais para um lead.

    Estratégia:
    1. Se o lead tem website → procura links sociais no HTML.
    2. Sem website → tenta pesquisa directa no Facebook pelo nome.
    """
    with httpx.Client(
        headers=HEADERS,
        timeout=config.REQUEST_TIMEOUT,
        follow_redirects=True,
        verify=False,
    ) as client:

        encontrados: dict[str, Optional[str]] = {k: None for k in SOCIAL_PATTERNS}

        # Estratégia 1: scraping do website
        if lead.tem_website and lead.website_info.ativo:
            try:
                resp = client.get(lead.website, timeout=8)
                if resp.status_code < 400:
                    encontrados.update(_extrair_das_redes(resp.text))
            except Exception as exc:
                log.debug(f"Erro ao ler website de {lead.nome}: {exc}")

        # Estratégia 2: pesquisa directa no Facebook se não detectado ainda
        if not encontrados.get("facebook"):
            encontrados["facebook"] = _verificar_facebook_directo(lead.nome, client)

    return SocialInfo(
        facebook=encontrados.get("facebook"),
        instagram=encontrados.get("instagram"),
        tiktok=encontrados.get("tiktok"),
        linkedin=encontrados.get("linkedin"),
    )


def enriquecer_leads(leads: list[Lead], apenas_sem_site: bool = False) -> list[Lead]:
    """
    Analisa presença social de cada lead e actualiza lead.social.

    Args:
        leads: Lista de leads.
        apenas_sem_site: Se True, analisa apenas leads sem website (mais rápido).

    Returns:
        Lista de leads com social preenchido.
    """
    alvos = [l for l in leads if not l.tem_website] if apenas_sem_site else leads
    log.info(f"A verificar redes sociais de [bold]{len(alvos)}[/bold] empresas...")

    for lead in alvos:
        lead.social = analisar_social(lead)
        if lead.social.tem_alguma:
            redes = ", ".join(lead.social.redes_ativas)
            log.debug(f"  📱 {lead.nome} → {redes}")

    return leads
