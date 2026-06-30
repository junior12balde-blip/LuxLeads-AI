"""Modelo de dados central — Lead (empresa prospectada)."""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, model_validator, computed_field
import config


class WebsiteInfo(BaseModel):
    """Resultado da análise do website."""
    url: Optional[str] = None
    ativo: bool = False
    https: bool = False
    tempo_resposta_ms: Optional[float] = None
    http_code: Optional[int] = None
    title: Optional[str] = None
    meta_description: Optional[str] = None
    h1: Optional[str] = None
    ssl_valido: bool = False
    erro: Optional[str] = None


class SeoInfo(BaseModel):
    """Score e problemas SEO detectados."""
    score: int = 0          # 0–160 — quanto maior, PIOR o SEO (= melhor oportunidade)
    problemas: list[str] = Field(default_factory=list)

    @property
    def stars(self) -> str:
        return config.score_to_stars(self.score)


class SocialInfo(BaseModel):
    """Presença em redes sociais."""
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    tiktok: Optional[str] = None
    linkedin: Optional[str] = None

    @property
    def tem_alguma(self) -> bool:
        return any([self.facebook, self.instagram, self.tiktok, self.linkedin])

    @property
    def redes_ativas(self) -> list[str]:
        redes = []
        if self.facebook:  redes.append("Facebook")
        if self.instagram: redes.append("Instagram")
        if self.tiktok:    redes.append("TikTok")
        if self.linkedin:  redes.append("LinkedIn")
        return redes


class Lead(BaseModel):
    """Representa uma empresa encontrada e analisada."""

    # ── Dados da Places API ────────────────────────────────────────────────
    place_id: str
    nome: str
    categorias: list[str] = Field(default_factory=list)
    morada: str = ""
    cidade: str = ""
    codigo_postal: str = ""
    telefone: Optional[str] = None
    telefone_internacional: Optional[str] = None
    website: Optional[str] = None
    rating: Optional[float] = None
    num_avaliacoes: Optional[int] = None
    google_maps_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    horario: Optional[str] = None          # texto resumido dos horários
    business_status: str = "OPERATIONAL"

    # ── Análises ───────────────────────────────────────────────────────────
    website_info: WebsiteInfo = Field(default_factory=WebsiteInfo)
    seo: SeoInfo = Field(default_factory=SeoInfo)
    social: SocialInfo = Field(default_factory=SocialInfo)

    # ── CRM ────────────────────────────────────────────────────────────────
    lead_score: int = 0
    lead_stars: str = "★☆☆☆☆"
    estado: str = "por contactar"
    notas: str = ""

    # ── Computed ───────────────────────────────────────────────────────────
    @computed_field
    @property
    def tem_website(self) -> bool:
        return bool(self.website)

    def calcular_lead_score(self) -> None:
        """
        Calcula o Lead Score (oportunidade de venda).
        Quanto maior o score, MAIOR a oportunidade de vender um website/serviço.

        Critérios:
          Sem website          → +100
          Sem HTTPS            → +20
          Sem meta description → +10
          Sem H1               → +10
          Website lento >3s    → +20
          Sem Facebook         → +5
          Sem Instagram        → +5
          Rating >= 4.0        → +10  (empresa boa mas com fraca presença)
          Num avaliações > 50  → +5   (empresa activa)
        """
        score = 0

        if not self.tem_website:
            score += 100
        else:
            wi = self.website_info
            if not wi.https:
                score += 20
            if not wi.meta_description:
                score += 10
            if not wi.h1:
                score += 10
            if wi.tempo_resposta_ms and wi.tempo_resposta_ms > 3000:
                score += 20

        if not self.social.facebook:
            score += 5
        if not self.social.instagram:
            score += 5

        if self.rating and self.rating >= 4.0:
            score += 10
        if self.num_avaliacoes and self.num_avaliacoes > 50:
            score += 5

        self.lead_score = score
        self.lead_stars = config.score_to_stars(score)

    def categoria_principal(self) -> str:
        return self.categorias[0] if self.categorias else ""

    def to_dict(self) -> dict:
        """Converte para dicionário plano — usado nas exportações."""
        return {
            "Nome":                self.nome,
            "Categoria":           self.categoria_principal(),
            "Cidade":              self.cidade,
            "Código Postal":       self.codigo_postal,
            "Morada":              self.morada,
            "Telefone":            self.telefone or "",
            "Website":             self.website or "",
            "Tem Website":         "Sim" if self.tem_website else "Não",
            "HTTPS":               "Sim" if self.website_info.https else "Não",
            "Tempo Resposta (ms)": round(self.website_info.tempo_resposta_ms or 0),
            "HTTP Code":           self.website_info.http_code or "",
            "Title":               self.website_info.title or "",
            "Meta Description":    self.website_info.meta_description or "",
            "H1":                  self.website_info.h1 or "",
            "SEO Score":           self.seo.score,
            "Problemas SEO":       " | ".join(self.seo.problemas),
            "Facebook":            self.social.facebook or "",
            "Instagram":           self.social.instagram or "",
            "TikTok":              self.social.tiktok or "",
            "LinkedIn":            self.social.linkedin or "",
            "Rating":              self.rating or "",
            "Nº Avaliações":       self.num_avaliacoes or "",
            "Lead Score":          self.lead_score,
            "Lead Stars":          self.lead_stars,
            "Google Maps":         self.google_maps_url or "",
            "Latitude":            self.latitude or "",
            "Longitude":           self.longitude or "",
            "Horário":             self.horario or "",
            "Estado":              self.estado,
            "Notas":               self.notas,
        }
