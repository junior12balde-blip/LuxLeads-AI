"""Exportação de leads para CSV (UTF-8 BOM — compatível com Excel)."""

import csv
from pathlib import Path
from crm.lead import Lead
from utils.logger import get_logger

log = get_logger("csv_export")


def exportar(leads: list[Lead], caminho: Path) -> Path:
    """
    Exporta uma lista de leads para CSV.

    Args:
        leads: Lista de leads a exportar.
        caminho: Caminho do ficheiro .csv de saída.

    Returns:
        Caminho do ficheiro criado.
    """
    if not leads:
        log.warning("Nenhum lead para exportar em CSV.")
        return caminho

    registos = [l.to_dict() for l in leads]
    campos = list(registos[0].keys())

    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(registos)

    log.info(f"CSV exportado: [bold]{caminho.name}[/bold] ({len(leads)} leads)")
    return caminho
