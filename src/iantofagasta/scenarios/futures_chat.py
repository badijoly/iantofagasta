"""Multi-Disciplinary Futures & Behavioral Chat Simulator for IAntofagasta.

Supports:
- Free-form chat questions/situations across political, economic, sociological,
  community, urban, and behavioral domains (not restricted to heat/climate).
- Optional conditions/exceptions field (runs seamlessly even when left blank).
- Exact future target date projection (years ahead from 2026-12-02).
- Granular subgroup filtering across age, sex, literacy, education, income quintile,
  labor formality, economic sector, household composition, migration, and macrozona.
"""

from __future__ import annotations

from datetime import date
import json
import os
from pathlib import Path
from typing import Literal
import duckdb
import numpy as np
import pandas as pd
import requests
from pydantic import BaseModel, Field

from iantofagasta.agents.llm_router import check_backends
from iantofagasta.config import DUCKDB_PATH, GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_HOST, OLLAMA_MODEL

BASELINE_DATE = date(2026, 12, 2)


class FuturesChatResponse(BaseModel):
    """Structured multi-disciplinary response from IAntofagasta."""

    situation: str
    conditions: str
    target_date: str
    years_ahead: float
    subgroup_pop: int
    subgroup_share_pct: float
    backend_used: str
    direct_answer: str
    behavioral_science_lens: str
    sociological_community_lens: str
    economic_labor_lens: str
    political_civic_lens: str
    futures_projection: str
    subgroup_metrics: dict[str, object] = Field(default_factory=dict)


def filter_synthetic_subgroup(
    filters: dict[str, list[str]] | None = None,
    db_path: Path = DUCKDB_PATH,
) -> tuple[pd.DataFrame, int]:
    """Load synthetic_agents and apply multi-criteria subgroup filters."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        df = con.execute("SELECT * FROM synthetic_agents").df()

    total_pop = int(round(df["expansion_factor"].sum()))
    if filters:
        for col, allowed in filters.items():
            if allowed and col in df.columns:
                df = df[df[col].isin(allowed)]
    return df, total_pop


def _compute_temporal_projection_metrics(
    df: pd.DataFrame,
    total_pop: int,
    years_ahead: float,
) -> dict[str, object]:
    """Compute subgroup profile and future-adjusted demographic/behavioral indicators."""
    if df.empty:
        return {"subgroup_pop": 0, "subgroup_share_pct": 0.0}

    sub_pop = int(round(df["expansion_factor"].sum()))
    # Future demographic & urban compounding (Censo 2024 -> target_date)
    pop_growth_rate = 0.016  # ~1.6%/yr Antofagasta trend
    projected_pop = int(round(sub_pop * ((1.0 + pop_growth_rate) ** years_ahead)))

    senior_share = float((df["age_group"] == "65+").mean() * 100)
    projected_senior_share = round(min(45.0, senior_share + 0.55 * years_ahead), 1)

    informal_share = float(
        df["employment_formality"].isin(["Independiente / Informal", "Desocupado"]).mean() * 100
    )
    formal_share = float((df["employment_formality"] == "Dependiente Formal").mean() * 100)
    internet_pct = round(min(99.5, float(df["internet_access"].mean() * 100) + 0.35 * years_ahead), 1)

    return {
        "subgroup_pop": sub_pop,
        "projected_pop_at_target_date": projected_pop,
        "subgroup_share_pct": round(sub_pop / max(total_pop, 1) * 100, 1),
        "dominant_macrozona": str(df["macrozona"].mode().iloc[0]),
        "dominant_quintil": str(df["quintil"].mode().iloc[0]),
        "dominant_household": str(df["household_type"].mode().iloc[0]),
        "dominant_transport": str(df["transport_mode"].mode().iloc[0]),
        "formal_employment_pct": round(formal_share, 1),
        "informal_or_unemployed_pct": round(informal_share, 1),
        "senior_65_plus_pct": round(senior_share, 1),
        "projected_senior_65_plus_pct": projected_senior_share,
        "internet_connectivity_pct": internet_pct,
        "median_dist_transit_m": round(float(df["dist_transit_m"].median()), 0),
        "median_dist_commerce_m": round(float(df["dist_commerce_m"].median()), 0),
        "median_dist_police_m": round(float(df["dist_police_m"].median()), 0),
    }


def run_futures_chat(
    situation: str,
    conditions: str = "",
    target_date: date = date(2027, 6, 1),
    filters: dict[str, list[str]] | None = None,
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
    db_path: Path = DUCKDB_PATH,
) -> FuturesChatResponse:
    """Run a multi-disciplinary behavioral & futurology simulation on Antofagasta's digital twin."""
    df_sub, total_pop = filter_synthetic_subgroup(filters=filters, db_path=db_path)
    years_ahead = round(max(0.0, (target_date - BASELINE_DATE).days / 365.25), 2)
    metrics = _compute_temporal_projection_metrics(df_sub, total_pop, years_ahead)

    if df_sub.empty:
        return FuturesChatResponse(
            situation=situation,
            conditions=conditions or "Ninguna",
            target_date=target_date.isoformat(),
            years_ahead=years_ahead,
            subgroup_pop=0,
            subgroup_share_pct=0.0,
            backend_used="empty-subgroup",
            direct_answer="No existen agentes sintéticos que cumplan exactamente con esa combinación de filtros.",
            behavioral_science_lens="Sin datos para el subgrupo.",
            sociological_community_lens="Sin datos para el subgrupo.",
            economic_labor_lens="Sin datos para el subgrupo.",
            political_civic_lens="Sin datos para el subgrupo.",
            futures_projection="Ajusta o amplía los filtros de segmentación para obtener una proyección.",
            subgroup_metrics=metrics,
        )

    avail = check_backends()
    chosen = backend
    if backend == "auto":
        chosen = "gemini" if avail["gemini"] else ("ollama" if avail["ollama"] else "offline")

    cond_text = conditions.strip() if conditions and conditions.strip() else "Sin condiciones ni excepciones adicionales."
    prompt = (
        "Eres IAntofagasta, el Gemelo Digital científico y multidisciplinario de la ciudad de Antofagasta, Chile.\n"
        f"Fecha base de datos: 2026-12-02. Fecha futura consultada: {target_date.isoformat()} ({years_ahead} años hacia adelante).\n"
        f"Situación o pregunta del usuario: {situation}\n"
        f"Condiciones o excepciones establecidas: {cond_text}\n"
        f"Perfil estadístico real del subgrupo analizado (Censo 2024 + CASEN + OSM):\n"
        f"{json.dumps(metrics, ensure_ascii=False)}\n\n"
        "Analiza la situación desde las ciencias del comportamiento, sociología, economía, ciencia política y futurología.\n"
        "Responde SOLO en JSON válido con exactamente estas 6 claves de texto (2-4 frases cada una, citando cifras del perfil):\n"
        "- direct_answer\n"
        "- behavioral_science_lens\n"
        "- sociological_community_lens\n"
        "- economic_labor_lens\n"
        "- political_civic_lens\n"
        "- futures_projection"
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
            "direct_answer": (
                f"Para el subgrupo evaluado ({metrics['subgroup_pop']:,} hab., {metrics['subgroup_share_pct']}% de la población) "
                f"al horizonte {target_date.isoformat()} (+{years_ahead} años), la situación '{situation}' "
                f"impacta principalmente a {metrics['dominant_macrozona']} ({metrics['dominant_quintil']}). "
                f"Condiciones aplicadas: {cond_text}"
            ),
            "behavioral_science_lens": (
                f"Predomina el sesgo de aversión a la pérdida inmediata en hogares de {metrics['dominant_quintil']}, "
                f"con adopción digital potencial del {metrics['internet_connectivity_pct']}% y dependencia de {metrics['dominant_transport']}."
            ),
            "sociological_community_lens": (
                f"La estructura familiar modal ({metrics['dominant_household']}) y una distancia mediana de "
                f"{int(metrics['median_dist_commerce_m'])} m a comercio y {int(metrics['median_dist_police_m'])} m a seguridad "
                "condicionan la cohesión vecinal y la respuesta comunitaria."
            ),
            "economic_labor_lens": (
                f"El subgrupo presenta {metrics['formal_employment_pct']}% de empleo dependiente formal y "
                f"{metrics['informal_or_unemployed_pct']}% en informalidad o desocupación, lo que determina su elasticidad ante shocks económicos."
            ),
            "political_civic_lens": (
                f"La legitimidad institucional y el apoyo electoral dependerán de soluciones visibles en {metrics['dominant_macrozona']} "
                "sin trasladar costos regresivos al presupuesto familiar."
            ),
            "futures_projection": (
                f"Hacia {target_date.isoformat()} (+{years_ahead} años), este segmento crecería a ~{metrics['projected_pop_at_target_date']:,} habitantes, "
                f"con la población 65+ aumentando de {metrics['senior_65_plus_pct']}% a {metrics['projected_senior_65_plus_pct']}%, "
                "exigiendo mayor capacidad de servicios y adaptación territorial."
            ),
        }

    return FuturesChatResponse(
        situation=situation,
        conditions=cond_text,
        target_date=target_date.isoformat(),
        years_ahead=years_ahead,
        subgroup_pop=int(metrics["subgroup_pop"]),
        subgroup_share_pct=float(metrics["subgroup_share_pct"]),
        backend_used=used_label,
        direct_answer=str(llm_out.get("direct_answer", "")),
        behavioral_science_lens=str(llm_out.get("behavioral_science_lens", "")),
        sociological_community_lens=str(llm_out.get("sociological_community_lens", "")),
        economic_labor_lens=str(llm_out.get("economic_labor_lens", "")),
        political_civic_lens=str(llm_out.get("political_civic_lens", "")),
        futures_projection=str(llm_out.get("futures_projection", "")),
        subgroup_metrics=metrics,
    )
