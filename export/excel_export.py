"""Exportação de leads para Excel com 3 folhas e formatação profissional."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import (
    Alignment, Border, Font, PatternFill, Side
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from crm.lead import Lead
from utils.logger import get_logger

log = get_logger("excel_export")

# ── Paleta de cores ────────────────────────────────────────────────────────────
COR_HEADER      = "1A73E8"   # azul Google
COR_SEM_SITE    = "FFF3CD"   # amarelo (oportunidade)
COR_COM_SITE    = "D4EDDA"   # verde suave
COR_TOP_SCORE   = "F8D7DA"   # rosa — top leads
COR_TEXTO_BRANCO = "FFFFFF"
COR_TEXTO_ESCURO = "212121"


def _borda_fina(cor: str = "D0D0D0") -> Border:
    lado = Side(style="thin", color=cor)
    return Border(left=lado, right=lado, top=lado, bottom=lado)


def _formatar_folha(ws: Worksheet, col_score: int | None = None) -> None:
    """Aplica formatação visual completa a uma folha."""
    BORDA = _borda_fina()

    # Cabeçalho
    for cell in ws[1]:
        cell.font = Font(bold=True, color=COR_TEXTO_BRANCO, size=10)
        cell.fill = PatternFill("solid", fgColor=COR_HEADER)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDA
    ws.row_dimensions[1].height = 28

    # Encontrar coluna "Tem Website"
    col_tem_site = None
    for idx, cell in enumerate(ws[1], 1):
        if cell.value == "Tem Website":
            col_tem_site = idx
        if cell.value == "Lead Score":
            col_score = idx

    # Linhas de dados
    for row in ws.iter_rows(min_row=2):
        tem_site = True
        score = 0

        if col_tem_site:
            tem_site = row[col_tem_site - 1].value == "Sim"
        if col_score:
            try:
                score = int(row[col_score - 1].value or 0)
            except (ValueError, TypeError):
                score = 0

        if score >= 90:
            cor = COR_TOP_SCORE
        elif not tem_site:
            cor = COR_SEM_SITE
        else:
            cor = COR_COM_SITE

        for cell in row:
            cell.fill = PatternFill("solid", fgColor=cor)
            cell.alignment = Alignment(vertical="center", wrap_text=False)
            cell.border = BORDA
            cell.font = Font(size=9, color=COR_TEXTO_ESCURO)

    # Larguras das colunas
    larguras: dict[str, int] = {
        "Nome": 32, "Categoria": 18, "Cidade": 16, "Código Postal": 13,
        "Morada": 40, "Telefone": 18, "Website": 35, "Tem Website": 13,
        "HTTPS": 8, "Tempo Resposta (ms)": 18, "HTTP Code": 11,
        "Title": 30, "Meta Description": 35, "H1": 25,
        "SEO Score": 11, "Problemas SEO": 35,
        "Facebook": 30, "Instagram": 30, "TikTok": 25, "LinkedIn": 30,
        "Rating": 8, "Nº Avaliações": 14,
        "Lead Score": 11, "Lead Stars": 13,
        "Google Maps": 35, "Latitude": 12, "Longitude": 12,
        "Horário": 40, "Estado": 16, "Notas": 30,
    }
    for idx, cell in enumerate(ws[1], 1):
        col = get_column_letter(idx)
        ws.column_dimensions[col].width = larguras.get(str(cell.value), 16)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def exportar(leads: list[Lead], caminho: Path) -> Path:
    """
    Exporta leads para Excel com 3 folhas:
      - Folha 1: Todos os leads
      - Folha 2: Apenas sem website
      - Folha 3: Top leads por Lead Score (score >= 70)

    Args:
        leads: Lista de leads a exportar.
        caminho: Caminho do ficheiro .xlsx de saída.

    Returns:
        Caminho do ficheiro criado.
    """
    if not leads:
        log.warning("Nenhum lead para exportar em Excel.")
        return caminho

    registos = [l.to_dict() for l in leads]
    df_todos = pd.DataFrame(registos)
    df_sem_site = df_todos[df_todos["Tem Website"] == "Não"].copy()
    df_top = df_todos[df_todos["Lead Score"] >= 70].sort_values("Lead Score", ascending=False).copy()

    caminho.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(caminho, engine="openpyxl") as writer:
        df_todos.to_excel(writer, sheet_name="Todos os Leads", index=False)
        df_sem_site.to_excel(writer, sheet_name="Sem Website", index=False)
        df_top.to_excel(writer, sheet_name="Top Leads (Score 70+)", index=False)

    # Aplicar formatação
    wb = load_workbook(caminho)
    for sheet_name in wb.sheetnames:
        _formatar_folha(wb[sheet_name])

    # Separadores coloridos por folha
    wb["Todos os Leads"].sheet_properties.tabColor = "1A73E8"
    wb["Sem Website"].sheet_properties.tabColor = "FFC107"
    wb["Top Leads (Score 70+)"].sheet_properties.tabColor = "DC3545"

    wb.save(caminho)

    log.info(
        f"Excel exportado: [bold]{caminho.name}[/bold] "
        f"({len(df_todos)} total | {len(df_sem_site)} sem site | {len(df_top)} top)"
    )
    return caminho
