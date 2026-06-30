"""SEO Checker — calcula score de oportunidade SEO por lead."""

from __future__ import annotations

from crm.lead import Lead, SeoInfo
from utils.logger import get_logger

log = get_logger("seo_checker")


def calcular_seo(lead: Lead) -> SeoInfo:
    """
    Calcula o score SEO de um lead com base nos dados do website_info.

    Score de oportunidade: quanto MAIOR, PIOR o SEO actual → MAIOR a oportunidade.

    Critérios:
        Sem website              → 100 pts
        Sem HTTPS                → +20 pts
        Sem meta description     → +10 pts
        Sem H1                   → +10 pts
        Website lento (>3 000ms) → +20 pts
        SSL inválido             → +10 pts
        Erro / site offline      → +15 pts
        Title ausente            → +10 pts
    """
    score = 0
    problemas: list[str] = []

    if not lead.tem_website:
        score += 100
        problemas.append("Sem website")
        return SeoInfo(score=score, problemas=problemas)

    wi = lead.website_info

    if not wi.ativo:
        score += 15
        problemas.append(f"Site offline ou erro ({wi.erro or wi.http_code or '?'})")

    if not wi.https:
        score += 20
        problemas.append("Sem HTTPS")

    if wi.https and not wi.ssl_valido:
        score += 10
        problemas.append("SSL inválido")

    if not wi.title:
        score += 10
        problemas.append("Sem title")

    if not wi.meta_description:
        score += 10
        problemas.append("Sem meta description")

    if not wi.h1:
        score += 10
        problemas.append("Sem H1")

    if wi.tempo_resposta_ms and wi.tempo_resposta_ms > 3_000:
        score += 20
        problemas.append(f"Site lento ({wi.tempo_resposta_ms:.0f}ms)")

    return SeoInfo(score=score, problemas=problemas)


def auditar_leads(leads: list[Lead]) -> list[Lead]:
    """
    Calcula o SEO score para todos os leads e actualiza lead.seo.

    Args:
        leads: Lista de leads (com website_info já preenchida).

    Returns:
        Lista de leads com seo preenchido.
    """
    log.info(f"A calcular SEO score de [bold]{len(leads)}[/bold] leads...")
    for lead in leads:
        lead.seo = calcular_seo(lead)
        if lead.seo.problemas:
            log.debug(f"  {lead.nome} | score={lead.seo.score} | {', '.join(lead.seo.problemas)}")
    return leads
