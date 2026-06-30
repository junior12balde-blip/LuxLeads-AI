"""
Gerador de demo de website — cria uma página HTML de demonstração
para apresentar a um potencial cliente sem website.
"""

from __future__ import annotations

from pathlib import Path
from datetime import datetime

from crm.lead import Lead
from utils.logger import get_logger
from utils.helpers import slugify

log = get_logger("website_generator")

_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="{meta_desc}">
  <title>{nome} — Luxembourg</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --primary: #1A73E8;
      --dark:    #212121;
      --light:   #f8f9fa;
      --accent:  #fbbc04;
    }}
    body {{ font-family: 'Segoe UI', Arial, sans-serif; color: var(--dark); background: var(--light); }}

    /* HERO */
    .hero {{
      background: linear-gradient(135deg, var(--primary) 0%, #0d47a1 100%);
      color: #fff;
      padding: 80px 20px;
      text-align: center;
    }}
    .hero h1 {{ font-size: clamp(2rem, 5vw, 3.5rem); font-weight: 800; margin-bottom: 12px; }}
    .hero p  {{ font-size: 1.2rem; opacity: .88; max-width: 600px; margin: 0 auto 28px; }}
    .btn {{
      display: inline-block; padding: 14px 36px; border-radius: 40px;
      background: var(--accent); color: var(--dark); font-weight: 700;
      font-size: 1.05rem; text-decoration: none; transition: transform .15s;
    }}
    .btn:hover {{ transform: scale(1.04); }}

    /* ABOUT */
    section {{ padding: 64px 20px; max-width: 900px; margin: 0 auto; }}
    h2 {{ font-size: 1.8rem; margin-bottom: 16px; color: var(--primary); }}
    p  {{ line-height: 1.7; color: #444; margin-bottom: 12px; }}

    /* INFO CARDS */
    .cards {{ display: flex; flex-wrap: wrap; gap: 20px; margin-top: 32px; }}
    .card {{
      flex: 1 1 200px; background: #fff; border-radius: 12px;
      padding: 24px; box-shadow: 0 2px 12px rgba(0,0,0,.08); text-align: center;
    }}
    .card .icon {{ font-size: 2.2rem; margin-bottom: 10px; }}
    .card strong {{ display: block; font-size: 1.05rem; margin-bottom: 6px; }}

    /* CONTACT */
    .contact {{ background: var(--primary); color: #fff; padding: 60px 20px; text-align: center; }}
    .contact h2 {{ color: #fff; margin-bottom: 16px; }}
    .contact a  {{ color: var(--accent); font-weight: 700; text-decoration: none; }}

    /* FOOTER */
    footer {{ text-align: center; padding: 24px; font-size: .8rem; color: #888; }}
    .demo-badge {{
      position: fixed; top: 12px; right: 12px;
      background: #dc3545; color: #fff;
      padding: 6px 14px; border-radius: 20px; font-size: .78rem; font-weight: 700;
      z-index: 999; box-shadow: 0 2px 8px rgba(0,0,0,.3);
    }}
  </style>
</head>
<body>
  <div class="demo-badge">DEMO — LuxLeads AI</div>

  <div class="hero">
    <h1>{nome}</h1>
    <p>{subtitulo}</p>
    {btn_reserva}
  </div>

  <section>
    <h2>À propos de nous</h2>
    <p>{sobre}</p>
    <p>Situé(e) à <strong>{cidade}, Luxembourg</strong>, nous vous accueillons avec plaisir
       {horario_texto}.</p>

    <div class="cards">
      {card_telefone}
      {card_morada}
      {card_rating}
      <div class="card">
        <div class="icon">🇱🇺</div>
        <strong>Luxembourg</strong>
        <span>{cidade}</span>
      </div>
    </div>
  </section>

  <div class="contact">
    <h2>Nous contacter</h2>
    <p>{contato_telefone}</p>
    <p style="margin-top:16px;">
      <a href="{maps_url}" target="_blank">📍 Voir sur Google Maps</a>
    </p>
  </div>

  <footer>
    Site créé par <strong>LuxLeads AI</strong> · Démo uniquement ·
    {ano} — {nome}
  </footer>
</body>
</html>
"""


def _card(icon: str, titulo: str, valor: str) -> str:
    return (
        f'<div class="card">'
        f'<div class="icon">{icon}</div>'
        f"<strong>{titulo}</strong><span>{valor}</span>"
        f"</div>"
    )


def gerar_demo(lead: Lead, pasta_saida: Path | None = None) -> Path:
    """
    Gera um ficheiro HTML de demonstração personalizado para um lead.

    Args:
        lead: Lead sem website para o qual gerar a demo.
        pasta_saida: Directório de saída (default: exports/demos/).

    Returns:
        Caminho do ficheiro HTML gerado.
    """
    from config import EXPORTS_DIR

    if pasta_saida is None:
        pasta_saida = EXPORTS_DIR / "demos"
    pasta_saida.mkdir(parents=True, exist_ok=True)

    nome = lead.nome
    categoria = lead.categoria_principal().replace("_", " ")
    cidade = lead.cidade or "Luxembourg"
    telefone = lead.telefone or ""

    # Textos dinâmicos
    subtitulo = f"Votre {categoria} de confiance à {cidade}"
    sobre = (
        f"{nome} est un(e) {categoria} établi(e) à {cidade}, Luxembourg. "
        f"Nous vous proposons des services de qualité et un accueil chaleureux. "
        f"N'hésitez pas à nous contacter pour plus d'informations."
    )
    meta_desc = f"{nome} — {categoria} à {cidade}, Luxembourg. Contactez-nous dès aujourd'hui."
    horario_texto = "selon nos horaires habituels"
    if lead.horario:
        horario_texto = "selon nos horaires"

    btn_reserva = ""
    if telefone:
        btn_reserva = f'<a class="btn" href="tel:{telefone}">📞 Appeler maintenant</a>'

    card_tel = _card("📞", "Téléphone", telefone) if telefone else ""
    card_morada = _card("📍", "Adresse", lead.morada or cidade) if lead.morada else ""
    card_rating = (
        _card("⭐", "Note Google", f"{lead.rating}/5 ({lead.num_avaliacoes} avis)")
        if lead.rating else ""
    )
    contato_tel = (
        f'Appelez-nous : <a href="tel:{telefone}">{telefone}</a>'
        if telefone else "Contactez-nous via Google Maps."
    )

    html = _HTML_TEMPLATE.format(
        nome=nome,
        subtitulo=subtitulo,
        sobre=sobre,
        meta_desc=meta_desc,
        cidade=cidade,
        horario_texto=horario_texto,
        btn_reserva=btn_reserva,
        card_telefone=card_tel,
        card_morada=card_morada,
        card_rating=card_rating,
        maps_url=lead.google_maps_url or "#",
        contato_telefone=contato_tel,
        ano=datetime.now().year,
    )

    ficheiro = pasta_saida / f"demo_{slugify(nome)}.html"
    ficheiro.write_text(html, encoding="utf-8")
    log.info(f"Demo gerada: [bold]{ficheiro.name}[/bold]")
    return ficheiro


def gerar_demos_batch(leads: list[Lead], apenas_sem_site: bool = True) -> list[Path]:
    """
    Gera demos HTML para uma lista de leads.

    Args:
        leads: Lista de leads.
        apenas_sem_site: Se True, gera apenas para leads sem website.

    Returns:
        Lista de caminhos dos ficheiros gerados.
    """
    alvos = [l for l in leads if not l.tem_website] if apenas_sem_site else leads
    log.info(f"A gerar {len(alvos)} demos HTML...")
    return [gerar_demo(l) for l in alvos]
