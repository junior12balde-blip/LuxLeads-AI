"""
LuxLeads AI — CLI principal
Uso: python main.py --help
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich import box

sys.path.insert(0, str(Path(__file__).parent))

import config
from crm.lead import Lead
from crm.database import Database
from scrapers import google_places, website_checker, seo_checker, social_checker
from export import csv_export, excel_export
from reports import ai_report
from demo import website_generator
from utils.logger import get_logger
from utils.helpers import timestamp_filename

log     = get_logger("main")
console = Console()
app     = typer.Typer(
    name="luxleads-ai",
    help="🇱🇺 LuxLeads AI — Prospecção inteligente de empresas em Luxembourg",
    add_completion=False,
    rich_markup_mode="rich",
)

db = Database(config.DB_PATH)


# ── Helpers visuais ───────────────────────────────────────────────────────────

def _banner() -> None:
    console.print(Panel.fit(
        "[bold blue]🇱🇺  LuxLeads AI[/bold blue]\n"
        "[dim]Prospecção inteligente · Google Places API · Luxembourg[/dim]",
        border_style="blue",
        padding=(0, 6),
    ))


def _verificar_api() -> None:
    try:
        config.get_api_key()
    except EnvironmentError as e:
        console.print(f"\n[red bold]❌ {e}[/red bold]\n")
        raise typer.Exit(1)


def _tabela_leads_preview(leads: list[Lead], titulo: str = "Prévia dos leads", max_linhas: int = 15) -> None:
    sem_site = [l for l in leads if not l.tem_website]
    alvos = sorted(sem_site, key=lambda l: l.lead_score, reverse=True)[:max_linhas]
    if not alvos:
        console.print("[yellow]⚠  Nenhum lead sem website encontrado.[/yellow]")
        return

    t = Table(
        title=f"🎯 {titulo} ({len(sem_site)} sem website)",
        box=box.SIMPLE_HEAVY,
        border_style="green",
        show_lines=True,
    )
    t.add_column("Stars",     justify="center", min_width=13)
    t.add_column("Nome",      style="bold white", max_width=28)
    t.add_column("Telefone",  style="green",      min_width=18)
    t.add_column("Score",     justify="right",    style="cyan", min_width=7)
    t.add_column("Rating",    justify="center",   min_width=7)
    t.add_column("Cidade",    style="dim",        min_width=12)

    for l in alvos:
        rating = f"⭐ {l.rating}" if l.rating else "—"
        t.add_row(l.lead_stars, l.nome, l.telefone or "—", str(l.lead_score), rating, l.cidade)

    console.print()
    console.print(t)
    if len(sem_site) > max_linhas:
        console.print(f"[dim]… e mais {len(sem_site) - max_linhas} leads no ficheiro exportado.[/dim]")


# ── Comando: categorias ───────────────────────────────────────────────────────

@app.command()
def categorias() -> None:
    """Lista todas as categorias pré-definidas para Luxembourg."""
    _banner()
    t = Table(title="Categorias disponíveis", box=box.ROUNDED, border_style="blue")
    t.add_column("Alias (usar no comando)", style="bold cyan", min_width=24)
    t.add_column("Categoria Google Maps",   style="dim")
    for alias, cat in config.CATEGORIAS.items():
        t.add_row(alias, cat)
    console.print()
    console.print(t)
    console.print("\n[dim]Exemplo: python main.py pesquisar restaurantes --cidade Luxembourg[/dim]\n")


# ── Comando: pesquisar ────────────────────────────────────────────────────────

@app.command()
def pesquisar(
    categoria: str = typer.Argument(..., help="Categoria (ex: restaurantes, cafes, barbeiros)"),
    cidade: str = typer.Option(config.DEFAULT_CITY, "--cidade", "-c", help="Cidade de pesquisa"),
    max_resultados: int = typer.Option(config.DEFAULT_MAX, "--max", "-m", help="Máximo de resultados"),
    apenas_sem_site: bool = typer.Option(False,  "--sem-site",    "-s", help="Mostrar/exportar apenas sem website"),
    verificar_sites: bool = typer.Option(False,  "--verificar",   "-v", help="Verificar websites (mais lento)"),
    check_social:    bool = typer.Option(False,  "--social",            help="Verificar redes sociais"),
    gerar_demos:     bool = typer.Option(False,  "--demos",             help="Gerar demos HTML para leads sem site"),
    formato:         str  = typer.Option("ambos","--formato", "-f",     help="Formato: csv | excel | ambos"),
    salvar_db:       bool = typer.Option(True,   "--db/--no-db",        help="Guardar na base de dados SQLite"),
    relatorio:       bool = typer.Option(True,   "--relatorio/--no-relatorio", help="Mostrar relatório final"),
) -> None:
    """
    Pesquisa empresas no Google Maps e exporta leads qualificados.

    [bold]Exemplos:[/bold]

      python main.py pesquisar restaurantes

      python main.py pesquisar cafes --cidade Esch-sur-Alzette --sem-site

      python main.py pesquisar barbeiros --verificar --social --demos

      python main.py pesquisar clinicas_dentarias --max 40 --formato excel
    """
    _banner()
    _verificar_api()

    # Resolver alias
    cat_api = config.CATEGORIAS.get(categoria, categoria)
    if cat_api != categoria:
        console.print(f"[dim]Alias: [bold]{categoria}[/bold] → [bold]{cat_api}[/bold][/dim]")

    console.print(
        f"\n[bold]📍 Cidade:[/bold] {cidade}  "
        f"[bold]Categoria:[/bold] {cat_api}  "
        f"[bold]Máx:[/bold] {max_resultados}\n"
    )

    leads: list[Lead] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as prog:

        # 1. Pesquisa Places API
        t1 = prog.add_task("🔍 A pesquisar no Google Maps...", total=None)
        leads = google_places.pesquisar(cat_api, cidade, max_resultados)
        prog.update(t1, description=f"✅ {len(leads)} empresas encontradas", completed=True, total=1)

        if not leads:
            console.print("[yellow]⚠  Nenhum resultado encontrado.[/yellow]")
            raise typer.Exit(0)

        # 2. Website checker (opcional)
        if verificar_sites:
            com_site = [l for l in leads if l.tem_website]
            t2 = prog.add_task(f"🌐 A verificar {len(com_site)} websites...", total=len(com_site))
            def _tick(): prog.advance(t2)
            leads = website_checker.verificar_leads(leads, progresso_cb=_tick)
            prog.update(t2, completed=len(com_site))

        # 3. SEO checker
        t3 = prog.add_task("🔎 A calcular SEO score...", total=len(leads))
        leads = seo_checker.auditar_leads(leads)
        prog.advance(t3, len(leads))

        # 4. Lead Score
        t4 = prog.add_task("⭐ A calcular Lead Score...", total=len(leads))
        for l in leads:
            l.calcular_lead_score()
        prog.advance(t4, len(leads))

        # 5. Social checker (opcional)
        if check_social:
            t5 = prog.add_task("📱 A verificar redes sociais...", total=len(leads))
            leads = social_checker.enriquecer_leads(leads, apenas_sem_site=True)
            prog.advance(t5, len(leads))

    # 6. Guardar na BD
    if salvar_db:
        db.upsert_many(leads)

    # 7. Relatório
    if relatorio:
        ai_report.gerar_relatorio_consola(leads, cat_api, cidade)

    # 8. Prévia na consola
    _tabela_leads_preview(leads)

    # 9. Exportar
    leads_export = [l for l in leads if not l.tem_website] if apenas_sem_site else leads
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome_base = f"{cat_api}_{cidade}_{ts}".replace(" ", "_").lower()

    console.print()
    if formato in ("csv", "ambos"):
        p = config.EXPORTS_DIR / f"{nome_base}.csv"
        csv_export.exportar(leads_export, p)
        console.print(f"[green]✅ CSV:[/green] {p}")

    if formato in ("excel", "ambos"):
        p = config.EXPORTS_DIR / f"{nome_base}.xlsx"
        excel_export.exportar(leads_export, p)
        console.print(f"[green]✅ Excel:[/green] {p}")

    # 10. Demos HTML (opcional)
    if gerar_demos:
        demos = website_generator.gerar_demos_batch(leads)
        console.print(f"[green]✅ {len(demos)} demos HTML:[/green] {config.EXPORTS_DIR / 'demos'}")

    # 11. Relatório TXT
    txt_path = config.EXPORTS_DIR / f"{nome_base}_relatorio.txt"
    ai_report.gerar_relatorio_txt(leads, cat_api, cidade, txt_path)
    console.print(f"[green]✅ Relatório:[/green] {txt_path}")

    # Resumo final
    sem_site = sum(1 for l in leads if not l.tem_website)
    console.print(
        f"\n[bold green]🎯 {sem_site} leads sem website prontos para contactar![/bold green]\n"
    )


# ── Comando: listar (da BD) ───────────────────────────────────────────────────

@app.command()
def listar(
    cidade: Optional[str] = typer.Option(None, "--cidade", "-c"),
    apenas_sem_site: bool  = typer.Option(False, "--sem-site", "-s"),
    min_score: int         = typer.Option(0, "--min-score"),
    limite: int            = typer.Option(50, "--limite"),
) -> None:
    """Lista leads guardados na base de dados local."""
    _banner()
    rows = db.listar(cidade=cidade, apenas_sem_site=apenas_sem_site, min_score=min_score, limite=limite)
    if not rows:
        console.print("[yellow]Nenhum lead encontrado na base de dados.[/yellow]")
        return

    t = Table(title=f"Leads na BD ({len(rows)})", box=box.ROUNDED, border_style="blue")
    t.add_column("Stars",    justify="center")
    t.add_column("Nome",     style="bold", max_width=28)
    t.add_column("Score",    justify="right", style="cyan")
    t.add_column("Cidade",   style="dim")
    t.add_column("Telefone", style="green")
    t.add_column("Website",  style="dim")

    for r in rows:
        t.add_row(
            r.get("lead_stars", ""),
            r.get("nome", ""),
            str(r.get("lead_score", 0)),
            r.get("cidade", ""),
            r.get("telefone", "") or "—",
            "✅" if r.get("tem_website") else "❌",
        )
    console.print()
    console.print(t)
    console.print(f"\n[dim]Total na BD: {db.contar()} leads ({db.contar(apenas_sem_site=True)} sem website)[/dim]\n")


if __name__ == "__main__":
    app()
