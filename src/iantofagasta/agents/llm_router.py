"""Hybrid LLM Router for IAntofagasta: combines Gemini API and local Ollama models."""

from __future__ import annotations

import json
import os
from typing import Literal
import requests
from pydantic import BaseModel, Field

from iantofagasta.config import GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_HOST, OLLAMA_MODEL


class EmpathyMap(BaseModel):
    """Structured Empathy Map for an Antofagasta synthetic population segment."""

    persona_label: str
    macrozona: str
    quintil: str
    backend_used: str
    thinks_and_feels: list[str] = Field(default_factory=list)
    sees: list[str] = Field(default_factory=list)
    hears: list[str] = Field(default_factory=list)
    says_and_does: list[str] = Field(default_factory=list)
    pains: list[str] = Field(default_factory=list)
    gains_and_needs: list[str] = Field(default_factory=list)
    policy_reaction: str


def check_backends() -> dict[str, bool]:
    """Check availability of Gemini API key and local Ollama daemon."""
    gemini_ok = bool(os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY)
    ollama_ok = False
    try:
        r = requests.get(
            f"{OLLAMA_HOST}/api/tags",
            timeout=1.5,
            proxies={"http": None, "https": None},
        )
        ollama_ok = r.status_code == 200
    except Exception:
        ollama_ok = False
    return {"gemini": gemini_ok, "ollama": ollama_ok}


def _build_prompt(segment: dict, scenario_context: str) -> str:
    return (
        "Eres un analista territorial y sociológico de Antofagasta, Chile. "
        "Construye un Mapa de Empatía realista basado ESTRICTAMENTE en el perfil estadístico del segmento:\n"
        f"- Macrozona: {segment.get('macrozona')}\n"
        f"- Franja: {segment.get('franja_territorial', 'Urbana')}\n"
        f"- Quintil socioeconómico: {segment.get('quintil')}\n"
        f"- Grupo etario predominante: {segment.get('age_group', 'Mixto')}\n"
        f"- Tipo de vivienda predominante: {segment.get('housing_type')}\n"
        f"- Acceso a aire acondicionado: {segment.get('ac_pct', 0):.1f}%\n"
        f"- Índice de vulnerabilidad térmica (0-1): {segment.get('mean_heat_vuln', 0.3):.2f}\n"
        f"- Escenario: {scenario_context}\n\n"
        "Responde SOLO en JSON válido con las claves: persona_label (string), "
        "thinks_and_feels (lista de 3 strings), sees (lista de 3 strings), "
        "hears (lista de 3 strings), says_and_does (lista de 3 strings), "
        "pains (lista de 3 strings), gains_and_needs (lista de 3 strings), "
        "policy_reaction (string de 2-3 frases)."
    )


def _call_gemini(prompt: str) -> dict:
    from google import genai

    api_key = os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    return json.loads(resp.text)


def _call_ollama(prompt: str) -> dict:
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
    return json.loads(resp.json()["message"]["content"])


def _deterministic_empathy_map(segment: dict, scenario_context: str) -> dict:
    """Data-grounded fallback when neither Gemini API key nor Ollama is active."""
    mz = segment.get("macrozona", "Antofagasta")
    q = segment.get("quintil", "Q3")
    ac = float(segment.get("ac_pct", 15.0))
    vuln = float(segment.get("mean_heat_vuln", 0.25))
    housing = segment.get("housing_type", "Mixta")

    high_vuln = vuln >= 0.35 or q in ("Q1", "Q2")
    return {
        "persona_label": f"Residente de {mz} ({q}, vivienda {housing})",
        "thinks_and_feels": [
            "Preocupación por noches más cálidas y dificultad para conciliar el sueño"
            if high_vuln
            else "Atención al alza de temperaturas diurnas y radiación UV en traslados",
            "Sensación de bochorno acumulado dentro de la vivienda durante la tarde"
            if ac < 25
            else "Alivio al contar con climatización, pero alerta por el alza en la cuenta eléctrica",
            "Incertidumbre sobre olas de calor prolongadas bajo El Niño 2026-2027",
        ],
        "sees": [
            f"Escasa cobertura arbórea y sombra en espacios públicos de {mz}"
            if "Norte" in mz or "Centro" in mz
            else f"Mayor flujo hacia el borde costero en busca de brisa marina desde {mz}",
            "Viviendas con techumbre ligera que retienen calor hasta la noche"
            if "Ligera" in housing
            else "Aumento de compra de ventiladores, cortinas térmicas y agua embotellada",
            "Trabajadores en faenas y comercio ambulante expuestos en horas punta (12:00-16:00)",
        ],
        "hears": [
            "Alertas de la DMC y noticias sobre verano 2026-2027 más cálido por El Niño",
            "Comentarios de vecinos sobre bochorno nocturno y cortes o alzas de luz/agua",
            "Recomendaciones de CESFAM sobre hidratación en adultos mayores y niños",
        ],
        "says_and_does": [
            "Desplaza compras, trámites y caminatas hacia temprano en la mañana o después de las 19:00",
            "Ventila de madrugada o busca sombra en plazas y borde costero"
            if ac < 25
            else "Enciende aire acondicionado en horas críticas y reduce actividad al aire libre",
            "Aumenta consumo de agua fría y protege ventanas del sol de poniente",
        ],
        "pains": [
            "Alta carga térmica interior y déficit de áreas verdes cercanas"
            if high_vuln
            else "Costo eléctrico de climatización y congestión en borde costero",
            "Riesgo de deshidratación y golpe de calor en adultos mayores y trabajadores exteriores",
            "Radiación solar extrema característica del desierto costero de Antofagasta",
        ],
        "gains_and_needs": [
            "Puntos de hidratación, sombreaderos urbanos y refugios climáticos en CESFAM/juntas vecinales",
            "Subsidio eléctrico o kits de aislamiento térmico para techumbres en sectores vulnerables",
            "Alertas tempranas hiperlocales y ajuste de horarios escolares/laborales en olas de calor",
        ],
        "policy_reaction": (
            f"Ante el escenario ({scenario_context}), el segmento {q} de {mz} "
            + (
                "valora prioritariamente refugios climáticos cercanos, sombreaderos y apoyo eléctrico focalizado."
                if high_vuln
                else "adopta medidas privadas de climatización y demanda mejor arborización y horarios flexibles."
            )
        ),
    }


def generate_empathy_map(
    segment: dict,
    scenario_context: str = "Verano 2026-2027 en Antofagasta con El Niño activo (+1.6°C sobre lo normal)",
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
) -> EmpathyMap:
    """Generate an EmpathyMap using Gemini, Ollama, or deterministic data-grounded fallback."""
    avail = check_backends()
    chosen = backend
    if backend == "auto":
        if avail["gemini"]:
            chosen = "gemini"
        elif avail["ollama"]:
            chosen = "ollama"
        else:
            chosen = "offline"

    prompt = _build_prompt(segment, scenario_context)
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

    if data is None:
        data = _deterministic_empathy_map(segment, scenario_context)
        used_label = "offline-statistical-grounded"

    return EmpathyMap(
        persona_label=data.get("persona_label", f"{segment.get('macrozona')} ({segment.get('quintil')})"),
        macrozona=str(segment.get("macrozona", "")),
        quintil=str(segment.get("quintil", "")),
        backend_used=used_label,
        thinks_and_feels=data.get("thinks_and_feels", []),
        sees=data.get("sees", []),
        hears=data.get("hears", []),
        says_and_does=data.get("says_and_does", []),
        pains=data.get("pains", []),
        gains_and_needs=data.get("gains_and_needs", []),
        policy_reaction=data.get("policy_reaction", ""),
    )
