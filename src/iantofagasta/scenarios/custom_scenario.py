"""General Free-Form Scenario & Question Simulator for IAntofagasta.

Allows the user to propose any topic, problem statement, time horizon, and territorial
focus, combining IPF synthetic population microsimulation with Hybrid Gemini/Ollama synthesis.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal
import duckdb
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

from iantofagasta.agents.llm_router import check_backends
from iantofagasta.config import DUCKDB_PATH, GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_HOST, OLLAMA_MODEL


class CustomScenarioReport(BaseModel):
    """Structured simulation output for any user-defined Antofagasta scenario."""

    topic: str
    problem_statement: str
    time_horizon: str
    territorial_focus: str
    backend_used: str
    executive_summary: str
    overall_support_pct: float
    overall_concern_pct: float
    most_impacted_macrozona: str
    most_impacted_quintil: str
    macrozona_breakdown: list[dict] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    policy_recommendations: list[str] = Field(default_factory=list)


def _infer_dimension_weights(topic: str, problem: str) -> dict[str, float]:
    """Infer territorial/socioeconomic sensitivity weights from the user's topic & problem."""
    text = f"{topic} {problem}".lower()
    weights = {
        "economic_pressure": 0.45,
        "climate_heat_salience": 0.30,
        "health_access_salience": 0.35,
        "housing_precarious_salience": 0.30,
        "urban_density_salience": 0.35,
    }
    if any(k in text for k in ("precio", "tarifa", "costo", "pasaje", "impuesto", "empleo", "sueldo", "econom", "arriendo")):
        weights["economic_pressure"] = 0.85
    if any(k in text for k in ("calor", "temperatura", "clima", "niño", "sequía", "agua", "sombra", "verde", "uv")):
        weights["climate_heat_salience"] = 0.90
    if any(k in text for k in ("salud", "cesfam", "hospital", "contamin", "aire", "polvo", "plomo", "enferm")):
        weights["health_access_salience"] = 0.85
    if any(k in text for k in ("campamento", "vivienda", "toma", "subsidio", "habitacional", "hacinamiento")):
        weights["housing_precarious_salience"] = 0.90
    if any(k in text for k in ("transporte", "tráfico", "congestión", "seguridad", "delito", "centro", "comercio")):
        weights["urban_density_salience"] = 0.85
    return weights


def _synthesize_with_llm(
    topic: str,
    problem: str,
    time_horizon: str,
    territorial_focus: str,
    summary_stats: dict,
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
) -> tuple[dict, str]:
    avail = check_backends()
    chosen = backend
    if backend == "auto":
        chosen = "gemini" if avail["gemini"] else ("ollama" if avail["ollama"] else "offline")

    prompt = (
        "Eres el motor analítico del Gemelo Digital IAntofagasta (ciudad de Antofagasta, Chile).\n"
        f"Tema: {topic}\n"
        f"Problemática: {problem}\n"
        f"Horizonte de tiempo: {time_horizon}\n"
        f"Foco territorial: {territorial_focus}\n"
        f"Resultados cuantitativos de la población sintética IPF (N=347,605 hab.):\n"
        f"{json.dumps(summary_stats, ensure_ascii=False)}\n\n"
        "Responde SOLO en JSON válido con las claves:\n"
        "- executive_summary (string de 3-4 frases con cifras reales del resumen)\n"
        "- key_risks (lista de 3 strings concretos para Antofagasta)\n"
        "- policy_recommendations (lista de 3 strings accionables)"
    )

    if chosen == "gemini" and avail["gemini"]:
        try:
            from google import genai

            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY)
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return json.loads(resp.text), f"gemini:{GEMINI_MODEL}"
        except Exception:
            pass

    if chosen == "ollama" and avail["ollama"]:
        try:
            import requests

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
            return json.loads(resp.json()["message"]["content"]), f"ollama:{OLLAMA_MODEL}"
        except Exception:
            pass

    # Data-grounded fallback
    top_mz = summary_stats["most_impacted_macrozona"]
    top_q = summary_stats["most_impacted_quintil"]
    return (
        {
            "executive_summary": (
                f"Para el escenario '{topic}' en horizonte '{time_horizon}' (foco: {territorial_focus}), "
                f"la microsimulación sobre 347.605 habitantes proyecta un {summary_stats['overall_support_pct']}% "
                f"de receptividad/adaptación favorable y un {summary_stats['overall_concern_pct']}% de preocupación o resistencia crítica. "
                f"El mayor impacto se concentra en {top_mz} y en el segmento {top_q}."
            ),
            "key_risks": [
                f"Amplificación de brechas territoriales en {top_mz} y sectores altos respecto al borde costero sur.",
                f"Alta sensibilidad socioeconómica en {top_q} si la medida implica costos directos para el hogar.",
                f"Desajuste operativo en el horizonte {time_horizon} si no se coordina infraestructura municipal y CESFAM.",
            ],
            "policy_recommendations": [
                f"Focalizar medidas piloto en {top_mz} priorizando hogares de {top_q} antes de escalar a toda la comuna.",
                "Acompañar la implementación con comunicación hiperlocal en juntas vecinales y centros de salud.",
                "Monitorear indicadores semanales de impacto y retroalimentar el gemelo digital con encuestas locales.",
            ],
        },
        "offline-statistical-grounded",
    )


def run_custom_scenario(
    topic: str,
    problem_statement: str,
    time_horizon: str = "Corto plazo (2026–2027)",
    territorial_focus: str = "Todas",
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
    db_path: Path = DUCKDB_PATH,
) -> CustomScenarioReport:
    """Simulate any user-defined scenario across Antofagasta's synthetic population."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        agents = con.execute("SELECT * FROM synthetic_agents").df()

    w = _infer_dimension_weights(topic, problem_statement)
    rng = np.random.default_rng(abs(hash(topic + problem_statement)) % (2**31))

    horizon_factor = 1.0
    if "mediano" in time_horizon.lower():
        horizon_factor = 1.12
    elif "largo" in time_horizon.lower():
        horizon_factor = 1.25

    focus_mult = np.where(
        (territorial_focus == "Todas") | (agents["macrozona"] == territorial_focus),
        1.0,
        0.55,
    )

    is_low_q = agents["quintil"].isin(["Q1", "Q2"]).astype(float)
    is_precarious = (agents["housing_type"] == "Ligera / Campamento").astype(float)
    low_health = (1.0 - agents["cesfam_access_score"]).clip(0.0, 1.0)
    dense_mz = agents["macrozona"].isin(["Centro Histórico", "Centro-Norte"]).astype(float)

    impact_score = np.clip(
        horizon_factor
        * focus_mult
        * (
            0.30 * w["economic_pressure"] * is_low_q
            + 0.25 * w["climate_heat_salience"] * agents["heat_vulnerability_index"]
            + 0.20 * w["health_access_salience"] * low_health
            + 0.15 * w["housing_precarious_salience"] * is_precarious
            + 0.15 * w["urban_density_salience"] * dense_mz
        )
        + rng.normal(0.0, 0.08, size=len(agents)),
        0.0,
        1.0,
    )

    # Receptivity / support vs critical concern
    concern_flag = impact_score >= 0.36
    support_flag = impact_score < 0.30

    df = agents.copy()
    df["impact_score"] = impact_score.round(3)
    df["concern"] = concern_flag
    df["support"] = support_flag

    mz_df = (
        df.groupby("macrozona", as_index=False)
        .agg(
            represented_pop=("expansion_factor", "sum"),
            mean_impact=("impact_score", lambda s: round(float(s.mean()), 3)),
            concern_pct=("concern", lambda s: round(float(s.mean() * 100), 1)),
            support_pct=("support", lambda s: round(float(s.mean() * 100), 1)),
        )
        .sort_values("mean_impact", ascending=False)
        .reset_index(drop=True)
    )
    mz_df["represented_pop"] = mz_df["represented_pop"].round(0).astype(int)

    q_impact = df.groupby("quintil")["impact_score"].mean().sort_values(ascending=False)
    most_impacted_mz = str(mz_df["macrozona"].iloc[0])
    most_impacted_q = str(q_impact.index[0])

    summary_stats = {
        "overall_support_pct": round(float(df["support"].mean() * 100), 1),
        "overall_concern_pct": round(float(df["concern"].mean() * 100), 1),
        "most_impacted_macrozona": most_impacted_mz,
        "most_impacted_quintil": most_impacted_q,
        "macrozona_breakdown": mz_df.to_dict(orient="records"),
    }

    llm_data, used_backend = _synthesize_with_llm(
        topic=topic,
        problem=problem_statement,
        time_horizon=time_horizon,
        territorial_focus=territorial_focus,
        summary_stats=summary_stats,
        backend=backend,
    )

    return CustomScenarioReport(
        topic=topic,
        problem_statement=problem_statement,
        time_horizon=time_horizon,
        territorial_focus=territorial_focus,
        backend_used=used_backend,
        executive_summary=llm_data.get("executive_summary", ""),
        overall_support_pct=summary_stats["overall_support_pct"],
        overall_concern_pct=summary_stats["overall_concern_pct"],
        most_impacted_macrozona=most_impacted_mz,
        most_impacted_quintil=most_impacted_q,
        macrozona_breakdown=summary_stats["macrozona_breakdown"],
        key_risks=llm_data.get("key_risks", []),
        policy_recommendations=llm_data.get("policy_recommendations", []),
    )
