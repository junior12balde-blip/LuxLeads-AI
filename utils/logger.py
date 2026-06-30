"""Logger centralizado com Rich — escreve para consola e para ficheiro."""

import logging
import sys
from datetime import datetime
from pathlib import Path
from rich.logging import RichHandler
from rich.console import Console

console = Console()


def get_logger(name: str = "luxleads") -> logging.Logger:
    """
    Retorna um logger configurado com dois handlers:
    - RichHandler (consola colorida)
    - FileHandler  (ficheiro em logs/)
    """
    from config import LOGS_DIR

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger  # já configurado

    logger.setLevel(logging.DEBUG)

    # Consola — apenas INFO+
    rich_handler = RichHandler(
        console=console,
        show_time=False,
        show_path=False,
        markup=True,
        rich_tracebacks=True,
    )
    rich_handler.setLevel(logging.INFO)

    # Ficheiro — tudo (DEBUG+)
    log_file = LOGS_DIR / f"luxleads_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
    )

    logger.addHandler(rich_handler)
    logger.addHandler(file_handler)
    return logger
