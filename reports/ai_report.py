"""Gerador de relatório de prospecção — resumo analítico da sessão."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Counter

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from crm.lead import Lead
from utils.logger import get_logger

log = get_logger("ai_report")
console = Console()


def _pct(parte: int, total: int) -> str:
    if not total:
        return "0%"
    return f"{parte / total * 100:.0f}%"


def gerar_relatorio_consola(leads: list[Lead], categoria: str, cidade: str) -> None:
    """Exibe relatório completo na consola com Rich."""
    total = len(leads)
    if not total:
        console.print("[yellow]⚠ Nenhum lead para reportar.[/yellow]")
        return

    sem_site       = [l for l in leads if not l.tem_website]
    com_site       = [l for l in leads if l.tem_website]
    top_leads      = [l for l in leads if l.lead_score >= 90]
    tem_facebook   = [l for l in leads if l.social.facebook]
    tem_instagram  = [l for l in leads if l.social.instagram]
    sem_https      = [l for l in com_site if not l.website_info.https]
    score_medio    = round(sum(l.lead_score for l in leads) / total)

    # ── Painel de resumo ──────────────────────────────────────────────────────
    console.print()
    console.print(Panel.fit(
        f"[bold blue]📊 Relatório de Prospecção[/bold blue]\n"
        f"[dim]{categoria.title()} em {cidade} — {datetime.now().strftime('%d/%m/%Y %H:%M')}[/dim]",
        border_style="blue",
        padding=(0, 4),
    ))

    # ── Tabela principal ──────────────────────────────────────────────────────
    t = Table(box=box.ROUNDED, border_style="blue", show_header=True, header_style="bold white on blue")
    t.add_column("Métrica",        style="bold", min_width=28)
    t.add_column("Total",          justify="right", style="cyan", min_width=8)
    t.add_column("%",              justify="right", style="dim",  min_width=6)
    t.add_column("Indicador",      min_width=20)

    t.add_row("Empresas encontradas",     str(total),           "100%",              "")
    t.add_row("✅ Com website",            str(len(com_site)),   _pct(len(com_site), total),   "[green]●[/green] " * min(len(com_site), 10))
    t.add_row("🎯 Sem website",            str(len(sem_site)),   _pct(len(sem_site), total),   "[yellow]●[/yellow] " * min(len(sem_site), 10))
    t.add_row("⭐ Top leads (score ≥ 90)", str(len(top_leads)),  _pct(len(top_leads), total),  "[red]●[/red] " * min(len(top_leads), 10))
    t.add_row("🔓 Com HTTP (sem HTTPS)",   str(len(sem_https)),  _pct(len(sem_https), total),  "")
    t.add_row("📘 Com Facebook",           str(len(tem_facebook)), _pct(len(tem_facebook), total), "")
    t.add_row("📸 Com Instagram",          str(len(tem_instagram)), _pct(len(tem_instagram), total), "")
    t.add_row("📈 Lead Score médio",       str(score_medio),     "",                  "")

    console.print(t)

    # ── Top 5 leads ───────────────────────────────────────────────────────────
    top5 = sorted(leads, key=lambda l: l.lead_score, reverse=True)[:5]
    t2 = Table(
        title="🏆 Top 5 Leads por Oportunidade",
        box=box.SIMPLE_HEAVY,
        border_style="green",
        show_lines=True,
    )
    t2.add_column("Stars",    justify="center", min_width=13)
    t2.add_column("Nome",     style="bold", max_width=28)
    t2.add_column("Telefone", style="green", min_width=18)
    t2.add_column("Score",    justify="right", style="cyan", min_width=7)
    t2.add_column("Problemas", style="dim",  max_width=40)

    for l in top5:
        problemas = " | ".join(l.seo.problemas[:3]) or "—"
        t2.add_row(l.lead_stars, l.nome, l.telefone or "—", str(l.lead_score), problemas)

    console.print()
    console.print(t2)


def gerar_relatorio_txt(leads: list[Lead], categoria: str, cidade: str, caminho: Path) -> Path:
    """
    Exporta relatório em texto simples para arquivo.

    Args:
        leads: Lista de leads.
        categoria: Categoria pesquisada.
        cidade: Cidade pesquisada.
        caminho: Caminho do ficheiro .txt.

    Returns:
        Caminho do ficheiro criado.
    """
    total = len(leads)
    sem_site = [l for l in leads if not l.tem_website]
    top = sorted(leads, key=lambda l: l.lead_score, reverse=True)[:10]

    linhas = [
        "=" * 60,
        "LUXLEADS AI — RELATÓRIO DE PROSPECÇÃO",
        "=" * 60,
        f"Data:       {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"Categoria:  {categoria}",
        f"Cidade:     {cidade}",
        f"Total:      {total} empresas",
        f"Sem site:   {len(sem_site)} ({_pct(len(sem_site), total)})",
        "",
        "-" * 60,
        "TOP 10 LEADS POR OPORTUNIDADE",
        "-" * 60,
    ]
    for i, l in enumerate(top, 1):
        linhas.append(f"{i:2}. {l.lead_stars} {l.nome}")
        linhas.append(f"    Telefone: {l.telefone or '—'}")
        linhas.append(f"    Score: {l.lead_score} | {', '.join(l.seo.problemas) or 'OK'}")
        linhas.append(f"    Maps: {l.google_maps_url or '—'}")
        linhas.append("")

    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("\n".join(linhas), encoding="utf-8")
    log.info(f"Relatório TXT: [bold]{caminho.name}[/bold]")
    return caminho
