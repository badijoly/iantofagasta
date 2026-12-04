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
        "Eres un analista territorial, conductual y sociológico de Antofagasta, Chile. "
        "Construye un Mapa de Empatía realista basado ESTRICTAMENTE en el perfil estadístico del segmento "
        "y centrado EXCLUSIVAMENTE en el escenario planteado por el usuario (NO asumas que trata sobre calor o clima "
        "a menos que el escenario lo mencione explícitamente):\n"
        f"- Escenario a analizar: {scenario_context}\n"
        f"- Macrozona: {segment.get('macrozona')}\n"
        f"- Franja: {segment.get('franja_territorial', 'Urbana')}\n"
        f"- Quintil socioeconómico: {segment.get('quintil')}\n"
        f"- Grupo etario predominante: {segment.get('age_group', 'Mixto')}\n"
        f"- Nivel educacional predominante: {segment.get('education_level', 'Mixto')}\n"
        f"- Formalidad laboral: {segment.get('employment_formality', 'Mixta')}\n"
        f"- Sector económico predominante: {segment.get('economic_sector', 'Servicios y Comercio')}\n"
        f"- Tipo de vivienda predominante: {segment.get('housing_type', 'Mixta')}\n"
        f"- Población estimada en el segmento: {segment.get('population_count', 'N/D')}\n\n"
        "Responde SOLO en JSON válido con las claves: persona_label (string), "
        "thinks_and_feels (lista de 3 strings), sees (lista de 3 strings), "
        "hears (lista de 3 strings), says_and_does (lista de 3 strings), "
        "pains (lista de 3 strings), gains_and_needs (lista de 3 strings), "
        "policy_reaction (string de 2-3 frases directamente referidas al escenario)."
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
    mz = str(segment.get("macrozona", "Todas las macrozonas"))
    q = str(segment.get("quintil", "Todos los quintiles"))
    ac = float(segment.get("ac_pct", 15.0))
    vuln = float(segment.get("mean_heat_vuln", 0.25))
    housing = str(segment.get("housing_type", "Mixta"))
    sector = str(segment.get("economic_sector", "Servicios y Comercio"))
    formality = str(segment.get("employment_formality", "Mixta"))
    age_group = str(segment.get("age_group", "Adultos"))

    sc_lower = scenario_context.lower()
    is_heat = any(k in sc_lower for k in ("calor", "el niño", "térmic", "refugio clim", "ola de calor", "verano 2026"))
    high_vuln = vuln >= 0.35 or any(x in q for x in ("Q1", "Q2"))

    if is_heat:
        return {
            "persona_label": f"Residente de {mz} ({q}, vivienda {housing})",
            "thinks_and_feels": [
                "Preocupación por noches más cálidas y dificultad para conciliar el sueño"
                if high_vuln
                else "Atención al alza de temperaturas diurnas y radiación UV en traslados",
                "Sensación de bochorno acumulado dentro de la vivienda durante la tarde"
                if ac < 25
                else "Alivio al contar con climatización, pero alerta por el alza en la cuenta eléctrica",
                f"Incertidumbre frente a: {scenario_context}",
            ],
            "sees": [
                f"Escasa cobertura arbórea y sombra en espacios públicos de {mz}",
                "Viviendas con techumbre ligera que retienen calor hasta la noche"
                if "Ligera" in housing
                else "Aumento de compra de ventiladores, cortinas térmicas y agua embotellada",
                "Trabajadores en faenas y comercio ambulante expuestos en horas punta (12:00-16:00)",
            ],
            "hears": [
                "Alertas de la DMC y noticias sobre verano más cálido",
                "Comentarios de vecinos sobre bochorno nocturno y alzas de luz/agua",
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

    # General scenario-grounded empathy map
    return {
        "persona_label": f"Residente de {mz} · {q} ({age_group}, {sector})",
        "thinks_and_feels": [
            f"Evaluación cotidiana de cómo '{scenario_context}' impactará el presupuesto del hogar y la estabilidad en {sector}",
            "Sensación de vulnerabilidad ante cambios bruscos de costo de vida o acceso a servicios"
            if high_vuln
            else "Expectativa de reglas claras, eficiencia urbana y retorno tangible en calidad de vida",
            f"Inquietud territorial sobre si {mz} recibirá inversión equivalente al resto de Antofagasta",
        ],
        "sees": [
            f"Efectos concretos en la vida diaria de {mz}: tiempos de traslado, comercio local y uso del espacio público",
            f"Compañeros de trabajo en {sector} ({formality}) comentando ajustes en ingresos, turnos o demanda",
            "Contrastes entre la actividad económica minera/portuaria y los servicios barriales disponibles",
        ],
        "hears": [
            f"Conversaciones en juntas vecinales, transporte público y redes locales sobre '{scenario_context}'",
            "Debates en prensa regional respecto a prioridades municipales, empleo y seguridad ciudadana",
            "Experiencias de familiares sobre costos de arriendo, transporte y tiempos de espera en salud",
        ],
        "says_and_does": [
            f"Reorganiza rutinas familiares y gastos mensuales anticipándose a '{scenario_context}'",
            "Busca redes de apoyo vecinal o alternativas informales para amortiguar costos"
            if high_vuln
            else "Compara opciones privadas/formales y exige transparencia en la ejecución de medidas",
            f"Expresa su postura en cabildos, encuestas o redes locales de {mz}",
        ],
        "pains": [
            "Desconexión entre decisiones centralizadas y la realidad cotidiana de su barrio"
            if high_vuln
            else "Incertidumbre regulatoria, congestión urbana y sobrecarga en infraestructura",
            f"Riesgo de pérdida de poder adquisitivo o fricción laboral en {sector} ({formality})",
            "Desconfianza institucional si las medidas no muestran resultados verificables en el corto plazo",
        ],
        "gains_and_needs": [
            f"Implementación gradual, con información clara y foco territorial en {mz}",
            "Mecanismos de compensación o transición justa para hogares de menores ingresos"
            if high_vuln
            else "Infraestructura moderna, conectividad norte-sur y certeza para emprender e invertir",
            "Participación ciudadana vinculante para ajustar la medida según el impacto real en el barrio",
        ],
        "policy_reaction": (
            f"Frente a '{scenario_context}', el segmento {q} de {mz} ({sector}, {formality}) "
            + (
                "condiciona su respaldo a medidas de alivio directo, cercanía territorial y protección del ingreso familiar."
                if high_vuln
                else "evalúa el escenario según su impacto en competitividad, orden urbano y retorno en calidad de vida."
            )
        ),
    }


def generate_empathy_map(
    segment: dict,
    scenario_context: str = "Transformación urbana, empleo y calidad de vida en Antofagasta al 2030",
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
