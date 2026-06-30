"""Funções utilitárias partilhadas por todos os módulos."""

import re
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


def slugify(text: str) -> str:
    """Converte texto em slug seguro para nomes de ficheiros."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "_", text)


def timestamp_filename(prefix: str, ext: str) -> str:
    """Gera nome de ficheiro com timestamp. Ex: restaurantes_20240101_120000.csv"""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{slugify(prefix)}_{ts}.{ext.lstrip('.')}"


def normalizar_url(url: str | None) -> str | None:
    """Garante que o URL tem esquema http/https."""
    if not url:
        return None
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def dominio(url: str | None) -> str:
    """Extrai o domínio de um URL."""
    if not url:
        return ""
    try:
        return urlparse(normalizar_url(url)).netloc.lower().lstrip("www.")
    except Exception:
        return ""


def formatar_telefone(phone: str | None) -> str:
    """Normaliza número de telefone."""
    if not phone:
        return ""
    return re.sub(r"\s+", " ", phone.strip())


def truncar(texto: str | None, max_len: int = 80) -> str:
    """Trunca texto longo adicionando '…'."""
    if not texto:
        return ""
    return texto if len(texto) <= max_len else texto[: max_len - 1] + "…"


def plural(n: int, singular: str, plural_form: str) -> str:
    """Retorna singular ou plural conforme o número."""
    return f"{n} {singular if n == 1 else plural_form}"
