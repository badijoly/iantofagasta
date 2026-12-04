"""Automated Synthetic Focus Group across Antofagasta macrozones using Hybrid Gemini/Ollama."""

from __future__ import annotations

from pathlib import Path
from typing import Literal
import duckdb

from iantofagasta.agents.llm_router import EmpathyMap, generate_empathy_map
from iantofagasta.config import DUCKDB_PATH


def run_synthetic_focus_group(
    scenario_context: str = "Verano 2026-2027 en Antofagasta bajo El Niño y Plan de Refugios Climáticos",
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
    db_path: Path = DUCKDB_PATH,
) -> list[EmpathyMap]:
    """Generate one representative EmpathyMap per macrozona (modal vulnerable/median profile)."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        df = con.execute("SELECT * FROM synthetic_agents").df()

    results: list[EmpathyMap] = []
    for mz, grp in df.groupby("macrozona"):
        # Pick the most stressed quintil in that macrozona for policy insight, or modal quintil
        modal_q = grp["quintil"].mode().iloc[0]
        sub = grp[grp["quintil"] == modal_q]
        profile = {
            "macrozona": mz,
            "quintil": modal_q,
            "franja_territorial": sub["franja_territorial"].mode().iloc[0],
            "age_group": sub["age_group"].mode().iloc[0],
            "housing_type": sub["housing_type"].mode().iloc[0],
            "ac_pct": float(sub["has_ac"].mean() * 100),
            "mean_heat_vuln": float(sub["heat_vulnerability_index"].mean()),
        }
        results.append(generate_empathy_map(profile, scenario_context=scenario_context, backend=backend))
    return results
