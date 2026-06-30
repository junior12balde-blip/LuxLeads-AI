"""Configurações globais — LuxLeads AI."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")


# ── API ───────────────────────────────────────────────────────────────────────

def get_api_key() -> str:
    key = os.getenv("GOOGLE_API_KEY", "")
    if not key or key.startswith("coloca_aqui"):
        raise EnvironmentError(
            "GOOGLE_API_KEY não definida.\n"
            "Edita o ficheiro .env e coloca a tua chave da Google Maps API.\n"
            "→ https://console.cloud.google.com/ (activa 'Places API')"
        )
    return key


PLACES_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"

FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.addressComponents",
    "places.nationalPhoneNumber",
    "places.internationalPhoneNumber",
    "places.websiteUri",
    "places.rating",
    "places.userRatingCount",
    "places.googleMapsUri",
    "places.location",
    "places.currentOpeningHours",
    "places.types",
    "places.businessStatus",
    "places.priceLevel",
])

# ── Defaults ──────────────────────────────────────────────────────────────────

DEFAULT_CITY   = "Luxembourg"
DEFAULT_RADIUS = 10_000   # metros
DEFAULT_MAX    = 60
REQUEST_TIMEOUT = 12      # segundos

# ── Categorias pré-definidas ──────────────────────────────────────────────────

CATEGORIAS: dict[str, str] = {
    "restaurantes":       "restaurant",
    "cafes":              "cafe",
    "bares":              "bar",
    "barbeiros":          "barber_shop",
    "coiffeurs":          "hair_salon",
    "clinicas_dentarias": "dentist",
    "clinicas":           "doctor",
    "farmacias":          "pharmacy",
    "garagens":           "car_repair",
    "padarias":           "bakery",
    "nail_salons":        "nail_salon",
    "hoteis":             "lodging",
    "ginasios":           "gym",
    "supermercados":      "supermarket",
    "livrarias":          "book_store",
    "floristas":          "florist",
    "optometristas":      "optician",
    "seguros":            "insurance_agency",
    "contabilistas":      "accounting",
    "advogados":          "lawyer",
}

# ── Directorias ───────────────────────────────────────────────────────────────

DATA_DIR    = BASE_DIR / "data"
EXPORTS_DIR = BASE_DIR / "exports"
LOGS_DIR    = BASE_DIR / "logs"

for _d in (DATA_DIR, EXPORTS_DIR, LOGS_DIR):
    _d.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "luxleads.db"

# ── Lead Score thresholds ─────────────────────────────────────────────────────

SCORE_STARS = [
    (90, "★★★★★"),
    (70, "★★★★☆"),
    (50, "★★★☆☆"),
    (30, "★★☆☆☆"),
    (0,  "★☆☆☆☆"),
]

def score_to_stars(score: int) -> str:
    for threshold, stars in SCORE_STARS:
        if score >= threshold:
            return stars
    return "★☆☆☆☆"
