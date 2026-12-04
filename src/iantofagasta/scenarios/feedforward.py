"""FeedForward Strategic Prospecting Engine for IAntofagasta.

Crosses the digital twin's empirical layers (Censo 2024, IPF synthetic population,
climate/Bahía San Jorge, urban accessibility) against 5 official regional & national strategies:
1. ERI  — Estrategia Regional de Innovación de Antofagasta
2. EMRA — Estrategia Minera de la Región de Antofagasta
3. ERD  — Estrategia Regional de Desarrollo de Antofagasta
4. ECLP — Estrategia Climática de Largo Plazo de Chile (2050)
5. Corredor Bioceánico de Capricornio
"""

from __future__ import annotations

from datetime import date
import json
import os
from pathlib import Path
from typing import Literal
import numpy as np
import pandas as pd
import requests
from pydantic import BaseModel, Field

from iantofagasta.agents.llm_router import check_backends
from iantofagasta.config import DUCKDB_PATH, GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_HOST, OLLAMA_MODEL
from iantofagasta.scenarios.futures_chat import BASELINE_DATE, filter_synthetic_subgroup

STRATEGIC_FRAMEWORKS: dict[str, dict[str, str]] = {
    "ERI (Estrategia Regional de Innovación)": {
        "focus": "Diversificación económica, I+D+i, litio/energía solar, talento digital y proveedores tecnológicos locales.",
        "key_axis": "innovation_tech",
    },
    "EMRA (Estrategia Minera Región de Antofagasta)": {
        "focus": "Minería sustentable, desalación, encadenamiento productivo local y convivencia ciudad-faena.",
        "key_axis": "mining_value",
    },
    "ERD (Estrategia Regional de Desarrollo)": {
        "focus": "Equidad territorial, reducción de campamentos, salud/CESFAM, seguridad y calidad de vida urbana.",
        "key_axis": "social_cohesion",
    },
    "ECLP (Estrategia Climática Largo Plazo 2050)": {
        "focus": "Carbono neutralidad 2050, resiliencia ante olas de calor, borde costero y seguridad hídrica.",
        "key_axis": "climate_resilience",
    },
    "Corredor Bioceánico de Capricornio": {
        "focus": "Integración logística Atlántico-Pacífico, infraestructura portuaria, aduanas y servicios urbanos.",
        "key_axis": "logistics_corridor",
    },
}


class FeedForwardReport(BaseModel):
    """Structured FeedForward strategic foresight report."""

    target_date: str
    years_ahead: float
    selected_strategies: list[str]
    custom_topics: str
    subgroup_pop: int
    subgroup_share_pct: float
    alignment_score: float
    social_friction_risk_pct: float
    backend_used: str
    strategic_diagnosis: str
    synergies: list[str] = Field(default_factory=list)
    tensions_and_gaps: list[str] = Field(default_factory=list)
    feedforward_actions: list[str] = Field(default_factory=list)
    strategy_scores: list[dict] = Field(default_factory=list)


def run_feedforward_analysis(
    selected_strategies: list[str],
    custom_topics: str = "",
    target_date: date = date(2035, 1, 1),
    filters: dict[str, list[str]] | None = None,
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
    db_path: Path = DUCKDB_PATH,
) -> FeedForwardReport:
    """Run FeedForward strategic crossing for a demographic subgroup at a future target date."""
    strategies = selected_strategies or list(STRATEGIC_FRAMEWORKS.keys())
    df_sub, total_pop = filter_synthetic_subgroup(filters=filters, db_path=db_path)
    years_ahead = round(max(0.0, (target_date - BASELINE_DATE).days / 365.25), 2)

    if df_sub.empty:
        return FeedForwardReport(
            target_date=target_date.isoformat(),
            years_ahead=years_ahead,
            selected_strategies=strategies,
            custom_topics=custom_topics or "Sin tópicos adicionales",
            subgroup_pop=0,
            subgroup_share_pct=0.0,
            alignment_score=0.0,
            social_friction_risk_pct=0.0,
            backend_used="empty-subgroup",
            strategic_diagnosis="No hay agentes sintéticos para la combinación de filtros demográficos seleccionada.",
        )

    sub_pop = int(round(df_sub["expansion_factor"].sum()))
    share_pct = round(sub_pop / max(total_pop, 1) * 100, 1)

    # Empirical readiness & friction metrics from filtered subgroup
    sup_edu_pct = float(df_sub["education_level"].str.contains("Superior", na=False).mean() * 100)
    internet_pct = float(df_sub["internet_access"].mean() * 100)
    formal_pct = float((df_sub["employment_formality"] == "Dependiente Formal").mean() * 100)
    mining_pct = float((df_sub["economic_sector"] == "Minería y Energía").mean() * 100)
    precarious_pct = float((df_sub["housing_type"] == "Ligera / Campamento").mean() * 100)
    heat_vuln = float(df_sub["heat_vulnerability_index"].mean())
    dist_transit = float(df_sub["dist_transit_m"].median())

    # Compute readiness (0-100) and tension (0-100) per selected strategy
    strat_rows = []
    for s in strategies:
        if "ERI" in s:
            readiness = min(95.0, 0.45 * sup_edu_pct + 0.35 * internet_pct + 0.20 * formal_pct + years_ahead * 0.8)
            friction = max(5.0, 100.0 - readiness - 12.0)
        elif "EMRA" in s:
            readiness = min(95.0, 42.0 + 0.65 * mining_pct + 0.35 * formal_pct + years_ahead * 0.5)
            friction = min(85.0, 22.0 + 0.8 * precarious_pct + 25.0 * heat_vuln)
        elif "ERD" in s:
            readiness = min(95.0, 62.0 - 0.7 * precarious_pct + 0.15 * formal_pct + years_ahead * 0.6)
            friction = min(85.0, 18.0 + 1.1 * precarious_pct + 20.0 * heat_vuln)
        elif "ECLP" in s:
            readiness = min(95.0, 58.0 - 45.0 * heat_vuln + 0.15 * internet_pct + years_ahead * 0.9)
            friction = min(90.0, 15.0 + 95.0 * heat_vuln + 0.5 * precarious_pct)
        else:  # Corredor Bioceánico de Capricornio
            readiness = min(95.0, 52.0 + 0.25 * formal_pct + max(0.0, 15.0 - dist_transit / 40.0) + years_ahead * 0.7)
            friction = min(85.0, 24.0 + dist_transit / 50.0 + 0.4 * precarious_pct)

        strat_rows.append(
            {
                "strategy": s,
                "readiness_pct": round(float(readiness), 1),
                "friction_risk_pct": round(float(friction), 1),
            }
        )

    alignment_score = round(float(np.mean([r["readiness_pct"] for r in strat_rows])), 1)
    friction_risk = round(float(np.mean([r["friction_risk_pct"] for r in strat_rows])), 1)

    avail = check_backends()
    chosen = backend
    if backend == "auto":
        chosen = "gemini" if avail["gemini"] else ("ollama" if avail["ollama"] else "offline")

    topics_str = custom_topics.strip() if custom_topics and custom_topics.strip() else "Sin tópicos adicionales."
    strat_context = {s: STRATEGIC_FRAMEWORKS[s]["focus"] for s in strategies if s in STRATEGIC_FRAMEWORKS}

    prompt = (
        "Eres el módulo FeedForward de prospectiva estratégica de IAntofagasta (Antofagasta, Chile).\n"
        f"Fecha objetivo futura: {target_date.isoformat()} (+{years_ahead} años desde 2026-12-02).\n"
        f"Estrategias cruzadas: {json.dumps(strat_context, ensure_ascii=False)}\n"
        f"Tópicos adicionales del usuario: {topics_str}\n"
        f"Subgrupo demográfico filtrado: {sub_pop:,} hab. ({share_pct}% del total), "
        f"Educación Superior={sup_edu_pct:.1f}%, Formalidad={formal_pct:.1f}%, Minería={mining_pct:.1f}%, "
        f"Vivienda precaria={precarious_pct:.1f}%, Vulnerabilidad térmica={heat_vuln:.2f}, "
        f"Alineamiento={alignment_score}%, Riesgo fricción={friction_risk}%.\n\n"
        "Responde SOLO en JSON válido con estas 4 claves:\n"
        "- strategic_diagnosis (string de 3-4 frases con análisis FeedForward al año objetivo)\n"
        "- synergies (lista de 3 strings con sinergias concretas entre estrategias y el subgrupo)\n"
        "- tensions_and_gaps (lista de 3 strings con brechas o riesgos de conflicto ciudadano)\n"
        "- feedforward_actions (lista de 3 strings con decisiones anticipatorias recomendadas hoy)"
    )

    llm_out: dict | None = None
    used_label = chosen

    if chosen == "gemini" and avail["gemini"]:
        try:
            from google import genai

            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY)
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            llm_out = json.loads(resp.text)
            used_label = f"gemini:{GEMINI_MODEL}"
        except Exception:
            llm_out = None
    elif chosen == "ollama" and avail["ollama"]:
        try:
            resp = requests.post(
                f"{OLLAMA_HOST}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "format": "json",
                    "stream": False,
                },
                proxies={"http": None, "https": None},
                timeout=90,
            )
            resp.raise_for_status()
            llm_out = json.loads(resp.json()["message"]["content"])
            used_label = f"ollama:{OLLAMA_MODEL}"
        except Exception:
            llm_out = None

    if llm_out is None:
        used_label = "offline-statistical-grounded"
        llm_out = {
            "strategic_diagnosis": (
                f"Al horizonte {target_date.isoformat()} (+{years_ahead} años), el cruce FeedForward de "
                f"{len(strategies)} estrategias sobre el subgrupo ({sub_pop:,} hab., {share_pct}% de la ciudad) "
                f"arroja un alineamiento estratégico de {alignment_score}% y un riesgo de fricción social de {friction_risk}%. "
                f"Tópicos incorporados: {topics_str}"
            ),
            "synergies": [
                f"Conectividad digital ({internet_pct:.1f}%) y educación superior ({sup_edu_pct:.1f}%) facilitan adopción de ERI y reconversión EMRA.",
                "Inversión climática ECLP reduce directamente el estrés térmico en sectores con mayor vulnerabilidad habitacional.",
                "El Corredor Bioceánico de Capricornio puede traccionar empleo formal en logística y servicios urbanos si se articula con la ERD.",
            ],
            "tensions_and_gaps": [
                f"Brecha de precariedad habitacional ({precarious_pct:.1f}%) y déficit urbano generan tensión frente a megaproyectos sin retorno local.",
                f"La informalidad o baja formalización fuera del núcleo minero ({100 - formal_pct:.1f}%) limita la captura de beneficios de la ERI/EMRA.",
                f"Externalidades de tráfico pesado (Corredor Bioceánico) y calor extremo (ECLP) presionan la infraestructura hacia {target_date.year}.",
            ],
            "feedforward_actions": [
                "Condicionar cartera de inversión EMRA y Corredor Bioceánico a metas medibles de infraestructura verde y sombreaderos urbanos (ECLP/ERD).",
                "Focalizar programas de reconversión técnica ERI en trabajadores independientes e informales del subgrupo antes de 2030.",
                "Instalar monitoreo trimestral en IAntofagasta para recalibrar metas estratégicas con encuestas ciudadanas locales.",
            ],
        }

    return FeedForwardReport(
        target_date=target_date.isoformat(),
        years_ahead=years_ahead,
        selected_strategies=strategies,
        custom_topics=topics_str,
        subgroup_pop=sub_pop,
        subgroup_share_pct=share_pct,
        alignment_score=alignment_score,
        social_friction_risk_pct=friction_risk,
        backend_used=used_label,
        strategic_diagnosis=str(llm_out.get("strategic_diagnosis", "")),
        synergies=llm_out.get("synergies", []),
        tensions_and_gaps=llm_out.get("tensions_and_gaps", []),
        feedforward_actions=llm_out.get("feedforward_actions", []),
        strategy_scores=strat_rows,
    )
