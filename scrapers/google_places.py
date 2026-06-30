"""Scraper da Google Places API (New) — pesquisa por texto com paginação."""

from __future__ import annotations

import time
from typing import Optional

import requests

import config
from crm.lead import Lead
from utils.logger import get_logger
from utils.helpers import formatar_telefone

log = get_logger("google_places")


# ── Parsers de campos da API ──────────────────────────────────────────────────

def _extrair_cidade(components: list[dict]) -> str:
    for c in components:
        if "locality" in c.get("types", []):
            return c.get("longText", "")
    for c in components:
        if "administrative_area_level_2" in c.get("types", []):
            return c.get("longText", "")
    return ""


def _extrair_postal(components: list[dict]) -> str:
    for c in components:
        if "postal_code" in c.get("types", []):
            return c.get("longText", "")
    return ""


def _extrair_horario(place: dict) -> Optional[str]:
    horario = place.get("currentOpeningHours", {})
    descricao = horario.get("weekdayDescriptions", [])
    if descricao:
        return " | ".join(descricao[:3])  # primeiros 3 dias
    return None


def _parse_lead(place: dict) -> Lead:
    """Converte um resultado bruto da API num objecto Lead."""
    components = place.get("addressComponents", [])
    loc = place.get("location", {})
    tipos = [t for t in place.get("types", []) if t not in ("point_of_interest", "establishment")]

    return Lead(
        place_id=place.get("id", ""),
        nome=place.get("displayName", {}).get("text", "Desconhecido"),
        categorias=tipos,
        morada=place.get("formattedAddress", ""),
        cidade=_extrair_cidade(components),
        codigo_postal=_extrair_postal(components),
        telefone=formatar_telefone(place.get("nationalPhoneNumber")),
        telefone_internacional=place.get("internationalPhoneNumber"),
        website=place.get("websiteUri"),
        rating=place.get("rating"),
        num_avaliacoes=place.get("userRatingCount"),
        google_maps_url=place.get("googleMapsUri"),
        latitude=loc.get("latitude"),
        longitude=loc.get("longitude"),
        horario=_extrair_horario(place),
        business_status=place.get("businessStatus", "OPERATIONAL"),
    )


# ── Pesquisa principal ────────────────────────────────────────────────────────

def pesquisar(
    categoria: str,
    cidade: str = config.DEFAULT_CITY,
    max_resultados: int = config.DEFAULT_MAX,
    apenas_sem_website: bool = False,
) -> list[Lead]:
    """
    Pesquisa empresas na Google Places API (New) por categoria e cidade.

    Args:
        categoria: Tipo de negócio em inglês (ex: "restaurant").
        cidade: Nome da cidade (ex: "Luxembourg").
        max_resultados: Limite de resultados a recolher (máx. 60 por pesquisa).
        apenas_sem_website: Se True, filtra apenas empresas sem website.

    Returns:
        Lista de leads encontrados (sem análise de SEO/social ainda).
    """
    api_key = config.get_api_key()
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": config.FIELD_MASK,
    }

    query = f"{categoria} in {cidade}, Luxembourg"
    leads: list[Lead] = []
    place_ids_vistos: set[str] = set()
    next_page_token: Optional[str] = None
    pagina = 1

    log.info(f"Pesquisa: [bold]{query}[/bold]  (máx: {max_resultados})")

    while len(leads) < max_resultados:
        payload: dict = {
            "textQuery": query,
            "languageCode": "fr",
            "maxResultCount": min(20, max_resultados - len(leads)),
        }
        if next_page_token:
            payload["pageToken"] = next_page_token
            time.sleep(1.5)  # obrigatório entre páginas

        try:
            resp = requests.post(
                config.PLACES_SEARCH_URL,
                json=payload,
                headers=headers,
                timeout=config.REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            log.error(f"Erro HTTP {exc.response.status_code}: {exc.response.text[:200]}")
            break
        except requests.exceptions.RequestException as exc:
            log.error(f"Erro de ligação: {exc}")
            break

        data = resp.json()
        places = data.get("places", [])

        if not places:
            log.debug("Sem mais resultados na API.")
            break

        novos = 0
        for place in places:
            pid = place.get("id", "")
            if pid in place_ids_vistos:
                continue
            place_ids_vistos.add(pid)

            lead = _parse_lead(place)
            if lead.business_status != "OPERATIONAL":
                continue
            if apenas_sem_website and lead.tem_website:
                continue
            leads.append(lead)
            novos += 1

        log.debug(f"  Página {pagina}: {len(places)} resultados, {novos} novos")
        pagina += 1

        next_page_token = data.get("nextPageToken")
        if not next_page_token:
            break

    log.info(f"Total recolhido: [bold]{len(leads)}[/bold] empresas")
    return leads
