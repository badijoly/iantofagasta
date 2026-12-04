"""Automated Synthetic Focus Group across Antofagasta macrozones using Hybrid Gemini/Ollama."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal
import duckdb
from pydantic import BaseModel, Field

from iantofagasta.agents.llm_router import (
    EmpathyMap,
    _call_gemini,
    _call_ollama,
    check_backends,
    generate_empathy_map,
)
from iantofagasta.config import DUCKDB_PATH, GEMINI_MODEL, OLLAMA_MODEL


class FocusGroupActor(BaseModel):
    name: str
    macrozona: str = "Todas"
    quintil: str = "Todos"
    role_note: str = ""


class FocusGroupTurn(BaseModel):
    round: int
    speaker: str
    macrozona: str
    quintil: str
    stance: str
    intervention: str


class FocusGroupSystematization(BaseModel):
    executive_summary: str
    consensus_points: list[str] = Field(default_factory=list)
    tensions_and_divergences: list[str] = Field(default_factory=list)
    key_quotes: list[str] = Field(default_factory=list)
    actionable_recommendations: list[str] = Field(default_factory=list)


class FocusGroupResult(BaseModel):
    scenario_context: str
    backend_used: str
    actors_summary: list[dict] = Field(default_factory=list)
    dialogue: list[FocusGroupTurn] = Field(default_factory=list)
    systematization: FocusGroupSystematization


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
        modal_q = grp["quintil"].mode().iloc[0]
        sub = grp[grp["quintil"] == modal_q]
        profile = {
            "macrozona": mz,
            "quintil": modal_q,
            "franja_territorial": sub["franja_territorial"].mode().iloc[0],
            "age_group": sub["age_group"].mode().iloc[0],
            "housing_type": sub["housing_type"].mode().iloc[0],
            "employment_formality": sub["employment_formality"].mode().iloc[0],
            "economic_sector": sub["economic_sector"].mode().iloc[0],
            "ac_pct": float(sub["has_ac"].mean() * 100),
            "mean_heat_vuln": float(sub["heat_vulnerability_index"].mean()),
        }
        results.append(generate_empathy_map(profile, scenario_context=scenario_context, backend=backend))
    return results


def _ground_actors(actors: list[FocusGroupActor], db_path: Path) -> list[dict]:
    with duckdb.connect(str(db_path), read_only=True) as con:
        df = con.execute("SELECT * FROM synthetic_agents").df()

    total_n = max(len(df), 1)
    grounded: list[dict] = []
    for act in actors:
        sub = df
        if act.macrozona and act.macrozona != "Todas":
            sub = sub[sub["macrozona"] == act.macrozona]
        if act.quintil and act.quintil != "Todos":
            sub = sub[sub["quintil"] == act.quintil]
        if sub.empty:
            sub = df

        grounded.append(
            {
                "name": act.name.strip() or f"Actor {act.macrozona}",
                "macrozona": act.macrozona,
                "quintil": act.quintil,
                "role_note": act.role_note.strip() or "Ciudadano/a participante",
                "sample_share_pct": round(len(sub) / total_n * 100, 1),
                "modal_age": str(sub["age_group"].mode().iloc[0]),
                "modal_sector": str(sub["economic_sector"].mode().iloc[0]),
                "modal_formality": str(sub["employment_formality"].mode().iloc[0]),
                "modal_housing": str(sub["housing_type"].mode().iloc[0]),
            }
        )
    return grounded


def _deterministic_focus_group(
    scenario_context: str,
    grounded_actors: list[dict],
    rounds: int,
) -> dict:
    turns: list[dict] = []
    stances = ["Crítico-constructivo", "Pragmático", "Demandante de equidad", "Propositivo"]

    for rnd in range(1, max(1, rounds) + 1):
        for idx, act in enumerate(grounded_actors):
            prev_speaker = grounded_actors[idx - 1]["name"] if idx > 0 else None
            is_low_q = any(q in act["quintil"] for q in ("Q1", "Q2"))
            stance = stances[(idx + rnd) % len(stances)]
            if rnd == 1:
                intervention = (
                    f"Desde {act['macrozona']} ({act['quintil']}, {act['role_note']}), frente a '{scenario_context}', "
                    + (
                        f"vemos con urgencia que el impacto no recaiga en hogares de ingresos ajustados ni en trabajadores de {act['modal_sector']}."
                        if is_low_q
                        else f"necesitamos reglas claras, plazos realistas y coordinación con la realidad laboral de {act['modal_sector']}."
                    )
                )
            else:
                ref = f"Recogiendo lo que planteó {prev_speaker}, " if prev_speaker else "En esta segunda ronda, "
                intervention = (
                    f"{ref}en {act['macrozona']} ({act['modal_formality']}) creemos viable avanzar solo si hay "
                    f"transparencia territorial, indicadores verificables y mesas barriales de seguimiento."
                )
            turns.append(
                {
                    "round": rnd,
                    "speaker": act["name"],
                    "macrozona": act["macrozona"],
                    "quintil": act["quintil"],
                    "stance": stance,
                    "intervention": intervention,
                }
            )

    names = ", ".join(a["name"] for a in grounded_actors)
    return {
        "dialogue": turns,
        "systematization": {
            "executive_summary": (
                f"El focus group con {len(grounded_actors)} actores ({names}) analizó '{scenario_context}'. "
                "La conversación evidencia una tensión estructural entre la urgencia de implementación urbana y la "
                "protección del presupuesto familiar y la equidad territorial entre macrozonas Norte, Centro y Sur."
            ),
            "consensus_points": [
                "Necesidad de información transparente y cronograma claro antes de implementar cambios.",
                "Urgencia de evitar asimetrías territoriales entre el borde costero, Centro y sector Norte.",
                "Importancia de monitoreo participativo con juntas vecinales, pymes y gremios locales.",
            ],
            "tensions_and_divergences": [
                "Sectores Q1–Q2 priorizan alivio económico directo y acceso cercano; Q4–Q5 enfatizan eficiencia y orden.",
                "Diferencias en ritmo de adaptación según formalidad laboral y dependencia del transporte/servicios.",
            ],
            "key_quotes": [
                f"{t['speaker']} ({t['macrozona']} · {t['quintil']}): \"{t['intervention']}\""
                for t in turns[: min(4, len(turns))]
            ],
            "actionable_recommendations": [
                "Diseñar compensación o gradualidad focalizada para quintiles Q1–Q2 y trabajadores informales.",
                "Establecer hitos trimestrales públicos por macrozona vinculados al escenario evaluado.",
                "Integrar una mesa técnica-ciudadana permanente previa al despliegue definitivo.",
            ],
        },
    }


def simulate_focus_group_dialogue(
    scenario_context: str,
    actors: list[FocusGroupActor],
    rounds: int = 2,
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
    db_path: Path = DUCKDB_PATH,
) -> FocusGroupResult:
    """Simulate a multi-actor focus group conversation and produce its systematization."""
    if not actors:
        actors = [
            FocusGroupActor(name="Dirigenta Vecinal Norte", macrozona="Norte", quintil="Q1", role_note="Junta de vecinos"),
            FocusGroupActor(name="Comerciante Centro", macrozona="Centro-Norte", quintil="Q3", role_note="Pyme local"),
            FocusGroupActor(name="Profesional Sector Sur", macrozona="Sur", quintil="Q5", role_note="Servicios / Minería"),
            FocusGroupActor(name="Joven Estudiante", macrozona="Todas", quintil="Q2", role_note="Educación superior"),
        ]

    grounded = _ground_actors(actors, db_path)
    avail = check_backends()
    chosen = backend
    if backend == "auto":
        if avail["gemini"]:
            chosen = "gemini"
        elif avail["ollama"]:
            chosen = "ollama"
        else:
            chosen = "offline"

    prompt = (
        "Eres un moderador experto en investigación cualitativa y participación ciudadana en Antofagasta, Chile.\n"
        f"ESCENARIO EN DISCUSIÓN: {scenario_context}\n"
        f"RONDAS DE CONVERSACIÓN: {rounds}\n"
        f"ACTORES PARTICIPANTES (con respaldo estadístico Censo/IPF):\n{json.dumps(grounded, ensure_ascii=False, indent=2)}\n\n"
        "Simula un FOCUS GROUP realista donde los actores dialogan entre sí (en la ronda 2 deben responder o reaccionar "
        "explícitamente a lo dicho por otros participantes en la ronda 1) y entrega la SISTEMATIZACIÓN final.\n"
        "Responde SOLO en JSON válido con las claves exactas:\n"
        "1. 'dialogue': lista de objetos con {round (int), speaker (string), macrozona (string), quintil (string), stance (string), intervention (string de 2-3 frases)}.\n"
        "2. 'systematization': objeto con {executive_summary (string), consensus_points (lista de 3 strings), tensions_and_divergences (lista de 2-3 strings), key_quotes (lista de 3-4 strings), actionable_recommendations (lista de 3 strings)}."
    )

    data: dict | None = None
    used_label = chosen
    if chosen == "gemini" and avail["gemini"]:
        try:
            data = _call_gemini(prompt)
            used_label = f"gemini:{GEMINI_MODEL}"
        except Exception:
            data = None
    elif chosen == "ollama" and avail["ollama"]:
        try:
            data = _call_ollama(prompt)
            used_label = f"ollama:{OLLAMA_MODEL}"
        except Exception:
            data = None

    if not isinstance(data, dict) or "dialogue" not in data or "systematization" not in data:
        data = _deterministic_focus_group(scenario_context, grounded, rounds)
        used_label = "offline-statistical-grounded"

    turns = [FocusGroupTurn(**t) for t in data.get("dialogue", [])]
    sys_obj = FocusGroupSystematization(**data.get("systematization", {}))
    return FocusGroupResult(
        scenario_context=scenario_context,
        backend_used=used_label,
        actors_summary=grounded,
        dialogue=turns,
        systematization=sys_obj,
    )
