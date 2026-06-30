"""Base de dados SQLite para persistência de leads — LuxLeads AI."""

import sqlite3
import json
from pathlib import Path
from typing import Optional
from crm.lead import Lead
from utils.logger import get_logger

log = get_logger("database")


class Database:
    """Gestão da base de dados SQLite para leads."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._conn: Optional[sqlite3.Connection] = None
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_schema(self) -> None:
        """Cria tabelas se não existirem."""
        conn = self._connect()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS leads (
                place_id           TEXT PRIMARY KEY,
                nome               TEXT NOT NULL,
                categorias         TEXT,
                morada             TEXT,
                cidade             TEXT,
                codigo_postal      TEXT,
                telefone           TEXT,
                website            TEXT,
                tem_website        INTEGER,
                rating             REAL,
                num_avaliacoes     INTEGER,
                google_maps_url    TEXT,
                latitude           REAL,
                longitude          REAL,
                horario            TEXT,
                business_status    TEXT,
                website_info_json  TEXT,
                seo_json           TEXT,
                social_json        TEXT,
                lead_score         INTEGER DEFAULT 0,
                lead_stars         TEXT,
                estado             TEXT DEFAULT 'por contactar',
                notas              TEXT,
                criado_em          TEXT DEFAULT (datetime('now')),
                atualizado_em      TEXT DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_leads_cidade    ON leads(cidade);
            CREATE INDEX IF NOT EXISTS idx_leads_score     ON leads(lead_score DESC);
            CREATE INDEX IF NOT EXISTS idx_leads_tem_site  ON leads(tem_website);
            CREATE INDEX IF NOT EXISTS idx_leads_estado    ON leads(estado);
        """)
        conn.commit()
        conn.close()
        log.debug(f"Base de dados inicializada: {self.path}")

    def upsert(self, lead: Lead) -> None:
        """Insere ou actualiza um lead."""
        conn = self._connect()
        conn.execute("""
            INSERT INTO leads (
                place_id, nome, categorias, morada, cidade, codigo_postal,
                telefone, website, tem_website, rating, num_avaliacoes,
                google_maps_url, latitude, longitude, horario, business_status,
                website_info_json, seo_json, social_json,
                lead_score, lead_stars, estado, notas, atualizado_em
            ) VALUES (
                :place_id, :nome, :categorias, :morada, :cidade, :codigo_postal,
                :telefone, :website, :tem_website, :rating, :num_avaliacoes,
                :google_maps_url, :latitude, :longitude, :horario, :business_status,
                :website_info_json, :seo_json, :social_json,
                :lead_score, :lead_stars, :estado, :notas, datetime('now')
            )
            ON CONFLICT(place_id) DO UPDATE SET
                nome=excluded.nome, categorias=excluded.categorias,
                morada=excluded.morada, cidade=excluded.cidade,
                codigo_postal=excluded.codigo_postal, telefone=excluded.telefone,
                website=excluded.website, tem_website=excluded.tem_website,
                rating=excluded.rating, num_avaliacoes=excluded.num_avaliacoes,
                google_maps_url=excluded.google_maps_url,
                latitude=excluded.latitude, longitude=excluded.longitude,
                horario=excluded.horario, business_status=excluded.business_status,
                website_info_json=excluded.website_info_json,
                seo_json=excluded.seo_json, social_json=excluded.social_json,
                lead_score=excluded.lead_score, lead_stars=excluded.lead_stars,
                atualizado_em=datetime('now')
        """, {
            "place_id":         lead.place_id,
            "nome":             lead.nome,
            "categorias":       json.dumps(lead.categorias),
            "morada":           lead.morada,
            "cidade":           lead.cidade,
            "codigo_postal":    lead.codigo_postal,
            "telefone":         lead.telefone,
            "website":          lead.website,
            "tem_website":      int(lead.tem_website),
            "rating":           lead.rating,
            "num_avaliacoes":   lead.num_avaliacoes,
            "google_maps_url":  lead.google_maps_url,
            "latitude":         lead.latitude,
            "longitude":        lead.longitude,
            "horario":          lead.horario,
            "business_status":  lead.business_status,
            "website_info_json": lead.website_info.model_dump_json(),
            "seo_json":         lead.seo.model_dump_json(),
            "social_json":      lead.social.model_dump_json(),
            "lead_score":       lead.lead_score,
            "lead_stars":       lead.lead_stars,
            "estado":           lead.estado,
            "notas":            lead.notas,
        })
        conn.commit()
        conn.close()

    def upsert_many(self, leads: list[Lead]) -> None:
        for lead in leads:
            self.upsert(lead)
        log.info(f"[bold]{len(leads)}[/bold] leads guardados na base de dados.")

    def contar(self, apenas_sem_site: bool = False) -> int:
        conn = self._connect()
        q = "SELECT COUNT(*) FROM leads"
        if apenas_sem_site:
            q += " WHERE tem_website = 0"
        count = conn.execute(q).fetchone()[0]
        conn.close()
        return count

    def listar(
        self,
        cidade: Optional[str] = None,
        apenas_sem_site: bool = False,
        min_score: int = 0,
        limite: int = 1000,
    ) -> list[dict]:
        """Retorna leads como dicionários (para exportação directa)."""
        conn = self._connect()
        filtros = ["1=1"]
        params: list = []
        if cidade:
            filtros.append("cidade LIKE ?")
            params.append(f"%{cidade}%")
        if apenas_sem_site:
            filtros.append("tem_website = 0")
        if min_score:
            filtros.append("lead_score >= ?")
            params.append(min_score)

        q = f"SELECT * FROM leads WHERE {' AND '.join(filtros)} ORDER BY lead_score DESC LIMIT ?"
        params.append(limite)
        rows = conn.execute(q, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]
