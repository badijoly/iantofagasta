"""News-to-Future City Evolution, Future Focus Group, Discourse Analysis,
and Alexander Osterwalder Empathy Maps for IAntofagasta Digital Twin (2026-2050).
"""

from __future__ import annotations

import re
from datetime import date
import json
from pathlib import Path
from typing import Literal

import duckdb
from pydantic import BaseModel, Field

from iantofagasta.agents.llm_router import _call_gemini, _call_ollama, check_backends
from iantofagasta.config import DUCKDB_PATH, GEMINI_MODEL, OLLAMA_MODEL
from iantofagasta.models.daily_pulse import ANNUAL_POP_GROWTH, CENSO_2024_DATE, CENSO_2024_POP
from iantofagasta.scenarios.futures_chat import (
    BASELINE_DATE,
    _compute_temporal_projection_metrics,
    filter_synthetic_subgroup,
)


class OsterwalderMap(BaseModel):
    persona_label: str
    segment_tag: str
    thinks_and_feels: list[str] = Field(default_factory=list)
    sees: list[str] = Field(default_factory=list)
    hears: list[str] = Field(default_factory=list)
    says_and_does: list[str] = Field(default_factory=list)
    pains: list[str] = Field(default_factory=list)
    gains: list[str] = Field(default_factory=list)


class NewsFocusTurn(BaseModel):
    round: int
    speaker: str
    segment: str
    stance: str
    intervention: str


class DiscourseAnalysis(BaseModel):
    emotional_tone: str
    dominant_frames: list[str] = Field(default_factory=list)
    key_concepts: list[str] = Field(default_factory=list)
    opinion_synthesis: str
    consensus_and_cleavages: list[str] = Field(default_factory=list)


class BehaviorIndicator(BaseModel):
    label: str
    pct: float
    detail: str


class SayDoGap(BaseModel):
    declared_attitude: str
    observed_behavior: str
    comb_barrier: str
    gap_magnitude_pct: float


class FieldObservationTurn(BaseModel):
    window: str
    node: str
    observed_conduct: str


class BehavioralObservatory(BaseModel):
    domain_detected: str
    indicators: list[BehaviorIndicator] = Field(default_factory=list)
    say_do_gaps: list[SayDoGap] = Field(default_factory=list)
    ethnographic_log: list[FieldObservationTurn] = Field(default_factory=list)
    behavioral_synthesis: str = ""


class NewsFutureProjection(BaseModel):
    target_date: str
    years_ahead: float
    projected_city_pop: int
    projected_tmax_c: float
    subgroup_pop: int
    subgroup_share_pct: float
    backend_used: str
    news_excerpt: str
    city_evolution_summary: str
    structural_impacts: dict[str, str] = Field(default_factory=dict)
    focus_group: list[NewsFocusTurn] = Field(default_factory=list)
    discourse_analysis: DiscourseAnalysis
    osterwalder_empathy_maps: list[OsterwalderMap] = Field(default_factory=list)
    behavioral_observatory: BehavioralObservatory | None = None
    rrss_video_script: str = ""


def _extract_news_snippet(news_text: str, max_len: int = 180) -> str:
    clean = " ".join(news_text.strip().split())
    return clean if len(clean) <= max_len else clean[: max_len - 3] + "..."


def _extract_news_facts(news_text: str, target_date: date) -> dict[str, object]:
    """Extract mentioned years, key quantitative phrases, and timeline anchor relative to target_date."""
    years_found = sorted({int(y) for y in re.findall(r"\b(20[2-4][0-9])\b", news_text)})
    past_years = [y for y in years_found if y < target_date.year]
    if past_years:
        latest_past = past_years[-1]
        diff = target_date.year - latest_past
        timeline_note = (
            f"En el año simulado {target_date.year}, los hitos de {', '.join(map(str, past_years))} "
            f"YA OCURRIERON (han pasado {diff} años desde {latest_past}); analiza cómo la ciudad vive sus consecuencias en {target_date.year}, NO como algo futuro."
        )
    else:
        timeline_note = f"Sitúa todo el análisis en el año simulado {target_date.year}."

    nums = re.findall(r"(?:\$?\d[\d\.,]*\s*(?:mil|millones|estaciones|habitantes|años|meses|m²|%|km/h)?)", news_text, flags=re.IGNORECASE)
    key_figures = [n.strip() for n in nums if len(n.strip()) >= 3][:6]
    return {"years_mentioned": years_found, "timeline_note": timeline_note, "key_figures": key_figures}


def _detect_news_domain(news_text: str) -> str:
    """Classify any news topic into a primary urban behavioral domain."""
    txt = news_text.lower()
    rules = [
        ("Seguridad y Espacio Público", ("robo", "delito", "seguridad", "inseguridad", "carabineros", "nocturn", "violencia", "iluminación", "luminaria")),
        ("Vivienda, Arriendo y Suelo", ("arriendo", "vivienda", "campamento", "habitacional", "suelo", "inmobili", "hacinamiento", "subsidio")),
        ("Educación y Salud", ("colegio", "escuela", "liceo", "simce", "paes", "universidad", "educación", "matrícula", "cesfam", "hospital", "salud", "lista de espera")),
        ("Clima, Agua y Energía", ("calor", "el niño", "desaladora", "agua", "sequía", "tarifa eléctrica", "luz", "pm10", "contaminación", "uv", "borde costero")),
        ("Empleo, Minería y Economía", ("empleo", "trabajo", "minera", "litio", "cobre", "pyme", "comercio", "empresa", "sueldo", "automatización", "puerto")),
        ("Movilidad y Transporte", ("metro", "transporte", "estacionamiento", "bus", "micro", "colectivo", "congestión", "tránsito", "ciclovía", "corredor", "tarifa")),
    ]
    best_dom, best_hits = "Dinámica Urbana General", 0
    for dom, kws in rules:
        hits = sum(1 for k in kws if k in txt)
        if hits > best_hits:
            best_dom, best_hits = dom, hits
    return best_dom


def _build_behavioral_observatory(
    news_text: str,
    target_year: int,
    mz: str,
    sector: str,
    metrics: dict,
    tctx: dict,
) -> dict:
    """Build domain-agnostic COM-B Say-Do Gap analysis and Non-Participant Meta-Observer field log."""
    dom = _detect_news_domain(news_text)
    form_pct = float(metrics.get("formal_employment_pct", 62.0))
    inf_pct = float(metrics.get("informal_or_unemployed_pct", 24.0))
    dist_tr = float(metrics.get("median_dist_transit_m", 320.0))
    dist_pol = float(metrics.get("median_dist_police_m", 850.0))
    inseg = float(tctx.get("percepcion_inseguridad_pct", 58.0))
    arr_k = round(int(tctx.get("arriendo_prom_clp", 650000)) / 1000)
    vel = float(tctx.get("vel_punta_kmh", 21.0))
    snippet = _extract_news_snippet(news_text, 85)

    adopt_pct = round(max(18.0, min(68.0, 26.0 + form_pct * 0.42 - max(0.0, dist_tr - 300.0) * 0.015)), 1)
    inertia_pct = round(max(15.0, min(55.0, 100.0 - adopt_pct - 18.0)), 1)
    avoid_pct = round(max(8.0, min(42.0, 10.0 + inseg * 0.25)), 1)
    friction_pct = round(max(10.0, min(48.0, 12.0 + inf_pct * 0.48 + (arr_k / 100.0))), 1)
    civic_pct = round(max(12.0, min(52.0, 18.0 + form_pct * 0.28)), 1)

    domain_templates = {
        "Seguridad y Espacio Público": {
            "gaps": [
                ("Declaran querer recuperar la vida barrial y el comercio local en horarios extendidos.",
                 f"En la práctica, un {avoid_pct}% adelanta el regreso a casa antes de las 20:00 y evita tramos con distancia > {int(dist_pol)}m a puntos policiales.",
                 "Oportunidad física (iluminación, vigilancia y distancia a resguardo)", round(avoid_pct * 0.9, 1)),
                ("Expresan disposición a organizarse en comités vecinales de prevención.",
                 f"Solo un {civic_pct}% sostiene reuniones presenciales periódicas; el resto opta por monitoreo pasivo en chats vecinales y rejas privadas.",
                 "Motivación reflexiva y confianza institucional", 24.5),
            ],
            "log": [
                ("Mañana (07:30–09:30)", f"{mz} · Ejes comerciales y paraderos", "Desplazamiento rápido en grupos pequeños; alta rotación en apertura de locales y revisión de entornos antes de abrir cortinas."),
                ("Tarde (13:00–17:00)", "Centro y servicios públicos", "Concentración de trámites y compras en horario diurno para evitar salir tarde; mayor flujo peatonal en vías iluminadas."),
                ("Noche (19:30–22:30)", f"{mz} · Borde y plazas", "Cierre anticipado de comercios secundarios, veredas semivacías y preferencia por traslados puerta a puerta en vehículo o aplicación."),
            ],
        },
        "Vivienda, Arriendo y Suelo": {
            "gaps": [
                ("Manifiestan aspiración a vivienda propia o arriendo formal cercano a equipamiento.",
                 f"Con arriendos en ${arr_k} mil y {inf_pct}% sin red formal, un {friction_pct}% recurre a allegamiento, subarriendo informal o traslado hacia periferia.",
                 "Capacidad económica (ingreso estable vs. valor de arriendo)", round(friction_pct * 0.92, 1)),
                ("Declaran rechazo al crecimiento desordenado de asentamientos precarios.",
                 f"Un {inertia_pct}% mantiene redes de consumo y trabajo ligadas al sector por cercanía laboral pese a la precariedad de servicios básicos.",
                 "Oportunidad material (oferta habitacional asequible intra-urbana)", 29.0),
            ],
            "log": [
                ("Mañana (07:30–09:30)", f"{mz} · Zonas residenciales y salidas", "Salidas tempranas desde sectores altos/periféricos con recorridos largos hacia polos de empleo y establecimientos escolares."),
                ("Tarde (13:00–17:00)", "Oficinas municipales y comercio de barrio", "Filas en atención social/habitacional y compra fraccionada en almacenes cercanos para ajustar gasto diario."),
                ("Noche (19:30–22:30)", f"{mz} · Pasajes y campamentos", "Alta ocupación interior de viviendas compartidas, carga de bidones/estanques y baja permanencia en áreas sin áreas verdes."),
            ],
        },
        "Educación y Salud": {
            "gaps": [
                ("Declaran priorizar establecimientos y atención primaria cercana a su domicilio.",
                 f"Un {friction_pct}% realiza viajes cruzados Norte–Centro por percepción de brecha de calidad, saturando transporte en hora punta ({vel} km/h).",
                 "Oportunidad institucional (calidad homogénea por macrozona)", round(friction_pct * 0.85, 1)),
                ("Expresan compromiso con controles preventivos y continuidad escolar.",
                 f"En la práctica, un {avoid_pct}% posterga consultas no urgentes o trámites presenciales cuando coinciden con turnos laborales extensos.",
                 "Capacidad temporal y compatibilidad laboral", 22.0),
            ],
            "log": [
                ("Mañana (07:30–09:30)", f"{mz} · Entorno CESFAM y colegios", "Congestión breve en accesos escolares desde las 07:45 y filas tempranas de adultos mayores para toma de horas médicas."),
                ("Tarde (13:00–17:00)", "Centros educativos y áreas verdes", "Traslado de estudiantes hacia talleres/preuniversitarios céntricos; uso de plazas cercanas como zona de espera."),
                ("Noche (19:30–22:30)", "Urgencias y hogares", "Aumento de consultas vespertinas en SAPU tras la jornada laboral y uso de conectividad digital para tareas y trámites."),
            ],
        },
        "Clima, Agua y Energía": {
            "gaps": [
                ("Declaran alta preocupación ambiental y disposición al ahorro energético/hídrico.",
                 f"Ante alzas tarifarias o calor extremo, un {inertia_pct}% mantiene consumo base por falta de aislación térmica o artefactos eficientes en el hogar.",
                 "Capacidad financiera para reconversión tecnológica doméstica", 27.5),
                ("Valoran los espacios públicos verdes y el borde costero como refugio.",
                 f"Entre las 12:00 y 16:30, un {avoid_pct}% evita caminar por ejes sin sombra y concentra sus salidas después de las 18:30.",
                 "Oportunidad ambiental (sombra urbana e infraestructura hídrica)", round(avoid_pct * 0.88, 1)),
            ],
            "log": [
                ("Mañana (07:30–09:30)", f"{mz} · Ferias y borde costero", "Concentración temprana de compras y caminata aprovechando brisa marina antes del alza de radiación UV."),
                ("Tarde (13:00–17:00)", "Ejes urbanos expuestos", "Desplazamiento por veredas con sombra, búsqueda de locales climatizados y caída visible del flujo peatonal al aire libre."),
                ("Noche (19:30–22:30)", "Borde costero y plazas", "Repunte nocturno de familias en paseos costeros para disipar calor acumulado en viviendas de techumbre ligera."),
            ],
        },
        "Empleo, Minería y Economía": {
            "gaps": [
                ("Expresan interés en reconversión laboral y encadenamiento con grandes proyectos.",
                 f"Mientras un {adopt_pct}% formalizado en {sector} accede a capacitación, un {friction_pct}% queda fuera por falta de certificación técnica o tiempo libre.",
                 "Capacidad técnica y acceso a formación certificada", round(friction_pct * 0.9, 1)),
                ("Apoyan la modernización comercial y tecnológica de la ciudad.",
                 f"En la operación diaria, un {inertia_pct}% de pymes y trabajadores independientes sigue operando con medios tradicionales y baja digitalización comercial.",
                 "Oportunidad de financiamiento y adopción digital", 26.0),
            ],
            "log": [
                ("Mañana (07:30–09:30)", f"{mz} · Polos logísticos y paraderos", "Recambio de turnos, alto movimiento de transporte contratista y apertura escalonada de proveedores locales."),
                ("Tarde (13:00–17:00)", "Centro financiero y zonas comerciales", "Trámites bancarios, carga/descarga en horarios restringidos y comparación activa de precios en comercio minorista."),
                ("Noche (19:30–22:30)", "Sectores residenciales", "Retorno tardío de jornadas extendidas, consumo concentrado en plataformas digitales y descanso doméstico."),
            ],
        },
        "Movilidad y Transporte": {
            "gaps": [
                ("Declaran alto respaldo a sistemas de transporte público modernos y ordenados.",
                 f"Cuando el acceso a pie supera {int(dist_tr)}m o la velocidad cae bajo {vel} km/h, un {inertia_pct}% vuelve al vehículo particular o colectivo.",
                 "Oportunidad física (último kilómetro, frecuencia e integración tarifaria)", round(inertia_pct * 0.85, 1)),
                ("Manifiestan disposición a caminar más en ejes peatonales.",
                 f"Un {avoid_pct}% sustituye la caminata por transporte puerta a puerta al caer la tarde por percepción de inseguridad ({inseg}%).",
                 "Motivación automática y seguridad en el entorno vial", round(avoid_pct * 0.8, 1)),
            ],
            "log": [
                ("Mañana (07:30–09:30)", f"{mz} · Corredores Norte–Centro", f"Flujo concentrado hacia nodos de transbordo, espera en paraderos y congestión en cruces semaforizados ({vel} km/h)."),
                ("Tarde (13:00–17:00)", "Centro y polos de servicio", "Viajes cortos encadenados (trámites + compras), búsqueda de estacionamiento en superficie y rotación de carga."),
                ("Noche (19:30–22:30)", f"{mz} · Ejes de retorno", "Descenso rápido de peatones solitarios, filas en puntos iluminados de transporte y preferencia por paradas cercanas al hogar."),
            ],
        },
    }

    tpl = domain_templates.get(dom, domain_templates["Empleo, Minería y Economía"])
    indicators = [
        {"label": "Adopción / Cambio de Hábito", "pct": adopt_pct, "detail": f"Segmento con capacidad material para ajustar su rutina ante el escenario ({dom})."},
        {"label": "Inercia Conductual", "pct": inertia_pct, "detail": "Aprueba el cambio en discurso pero mantiene su hábito cotidiano previo."},
        {"label": "Conductas de Evitación", "pct": avoid_pct, "detail": "Desplaza horarios, rutas o reduce permanencia en espacio público por riesgo/costo."},
        {"label": "Fricción de Acceso / Costo", "pct": friction_pct, "detail": "Bloqueado por distancia a equipamiento, tarifa o falta de red laboral formal."},
        {"label": "Respuesta Cívica Activa", "pct": civic_pct, "detail": "Participa en redes vecinales, consultas o seguimiento público de la medida."},
    ]
    say_do_gaps = [
        {"declared_attitude": g[0], "observed_behavior": g[1], "comb_barrier": g[2], "gap_magnitude_pct": g[3]}
        for g in tpl["gaps"]
    ]
    ethnographic_log = [
        {"window": l[0], "node": l[1], "observed_conduct": l[2]}
        for l in tpl["log"]
    ]
    synthesis = (
        f"En el dominio '{dom}' al año {target_year}, la observación no participante sobre '{snippet}' muestra una brecha clara "
        f"entre discurso y conducta: aunque existe apertura declarada al cambio, solo un {adopt_pct}% modifica efectivamente su rutina, "
        f"mientras un {friction_pct}% enfrenta fricciones materiales (empleo, costo o distancia) y un {avoid_pct}% adopta conductas defensivas o de evitación."
    )
    return {
        "domain_detected": dom,
        "indicators": indicators,
        "say_do_gaps": say_do_gaps,
        "ethnographic_log": ethnographic_log,
        "behavioral_synthesis": synthesis,
    }


def _summarize_news_for_speech(news_text: str) -> str:
    """Turn raw news headline/body into a natural spoken 'sobre ...' clause without bureaucratic boilerplate."""
    import re

    clean = " ".join(news_text.strip().split()).rstrip(".,;:")
    # Strip common bureaucratic date/office prefixes
    clean = re.sub(r"^con fecha [^,]+,\s*", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"^ingres[oó] a la oficina de partes[^,]*?(?:propuesta|proyecto|iniciativa)\s+(?:privada\s+)?(?:de\s+[^,]+?)?\s*(?:para|sobre|bajo)?\s*", "", clean, flags=re.IGNORECASE)
    clean = re.sub(
        r"^(?:la\s+municipalidad\s+de\s+antofagasta|el\s+municipio|el\s+gobierno|el\s+ministerio)\s+(?:present[oó]|anunci[oó]|aprob[oó]|lanz[oó]|ingres[oó])\s+(?:en\s+\d{4}\s+)?",
        "",
        clean,
        flags=re.IGNORECASE,
    )
    clean = re.sub(r"^(?:se\s+)?(?:aprueba|anuncia|presenta|aumentan|sube|cae)\s+(?:un\s+\d+%\s+)?", "", clean, flags=re.IGNORECASE)
    first_sent = clean.split(".")[0].strip()
    words = first_sent.split()
    if len(words) > 7:
        words = words[:7]
    while words and words[-1].lower().strip(".,;:") in (
        "de", "del", "en", "y", "o", "para", "por", "el", "la", "los", "las",
        "a", "con", "un", "una", "que", "cual", "donde", "como", "su", "sus",
    ):
        words.pop()
    first_sent = " ".join(words)
    if first_sent:
        first_sent = first_sent[0].lower() + first_sent[1:]
    return f"sobre {first_sent}"


def _humanize_audience(mz: str, age: str, q: str, sector: str) -> tuple[str, str, str]:
    """Translate technical demographic codes into plain science-communication Spanish."""
    q_map = {
        "Q1": "las familias de menores ingresos",
        "Q2": "las familias de ingresos medios-bajos",
        "Q3": "la clase media",
        "Q4": "los hogares de ingresos medios-altos",
        "Q5": "los sectores de mayores ingresos",
    }
    age_map = {
        "0-14": "niños y escolares",
        "15-29": "jóvenes",
        "30-44": "adultos jóvenes",
        "45-64": "adultos",
        "65+": "adultos mayores",
    }
    mz_map = {
        "Norte / La Chimba": "el sector norte",
        "Centro-Norte": "el sector centro-norte",
        "Centro Histórico": "el centro de la ciudad",
        "Centro-Sur": "el sector centro-sur",
        "Sur / Coviefi-Coloso": "el sector sur",
    }
    q_plain = q_map.get(q.strip(), "las familias antofagastinas")
    age_plain = age_map.get(age.strip(), "")
    who_plain = f"{q_plain} ({age_plain})" if age_plain else q_plain
    mz_plain = mz_map.get(mz.strip(), "sus barrios")
    sec_plain = "el trabajo diario" if "Todos" in sector or "Servicios, Comercio" in sector else sector.lower()
    return who_plain, mz_plain, sec_plain


def _load_territorial_context(macrozona: str, db_path: Path = DUCKDB_PATH) -> dict[str, object]:
    """Load real housing, safety, education, and mobility indicators for a macrozona from DuckDB."""
    ctx: dict[str, object] = {
        "arriendo_prom_clp": 650000,
        "campamentos_est": 18,
        "precariedad_pct": 12.0,
        "percepcion_inseguridad_pct": 58.0,
        "urgencias_resp_10k": 120,
        "paes_promedio": 605.0,
        "vel_punta_kmh": 21.0,
    }
    try:
        with duckdb.connect(str(db_path), read_only=True) as con:
            h = con.execute("SELECT * FROM ref_housing_camps_macrozona WHERE macrozona = ?", [macrozona]).df()
            s = con.execute("SELECT * FROM ref_safety_health_sinim WHERE macrozona = ?", [macrozona]).df()
            e = con.execute("SELECT * FROM edu_macrozona_summary WHERE macrozona = ?", [macrozona]).df()
            m = con.execute("SELECT * FROM ref_mobility_corridors WHERE macrozona = ?", [macrozona]).df()
            if not h.empty:
                ctx["arriendo_prom_clp"] = int(h["arriendo_prom_clp"].iloc[0])
                ctx["campamentos_est"] = int(h["campamentos_est"].iloc[0])
                ctx["precariedad_pct"] = float(h["precariedad_pct"].iloc[0])
            if not s.empty:
                ctx["percepcion_inseguridad_pct"] = float(s["percepcion_inseguridad_pct"].iloc[0])
                ctx["urgencias_resp_10k"] = int(s["urgencias_resp_10k"].iloc[0])
            if not e.empty:
                ctx["paes_promedio"] = float(e["paes_promedio"].iloc[0])
            if not m.empty:
                ctx["vel_punta_kmh"] = float(m["vel_punta_kmh"].iloc[0])
    except Exception:
        pass
    return ctx


def _build_hook_question(domain: str, mz_plain: str, news_text: str = "") -> str:
    txt = news_text.lower()
    if "metro" in txt:
        return "¿Cómo cambiaría la movilidad en la ciudad con una red de Metro?"
    if "estacionamiento" in txt:
        return "¿Cómo cambiaría el centro con estacionamientos subterráneos?"
    hooks = {
        "Movilidad y Transporte": "¿Cómo cambiaría la movilidad en Antofagasta con este nuevo escenario?",
        "Seguridad y Espacio Público": f"¿Cómo cambiaría la vida de barrio si recuperamos la seguridad en {mz_plain}?",
        "Vivienda, Arriendo y Suelo": "¿Podrán las familias antofagastinas acceder a vivienda y arriendos sostenibles?",
        "Educación y Salud": f"¿Qué cambiaría en tu hogar con mejor educación y salud en {mz_plain}?",
        "Clima, Agua y Energía": "¿Está preparada Antofagasta para el clima futuro y el costo del agua y la luz?",
        "Empleo, Minería y Economía": "¿Cómo impactará este escenario en el trabajo y el bolsillo de Antofagasta?",
    }
    return hooks.get(domain, "¿Cómo imaginas el futuro de Antofagasta frente a este cambio?")


def _compose_rrss_script(
    news_text: str,
    target_year: int,
    proj_pop: int,
    mz: str,
    age: str,
    q: str,
    sector: str,
    opinion_synthesis: str,
    consensus_and_cleavages: list[str],
    maps: list[dict],
    metrics: dict | None = None,
    tctx: dict | None = None,
) -> str:
    """Redact a clean, direct, oral RRSS spoken script matching the user's communication voice."""
    dom = _detect_news_domain(news_text)
    news_clause = _summarize_news_for_speech(news_text)
    pop_k = f"{round(proj_pop / 1000):,} mil".replace(",", ".")
    who_plain, mz_plain, sec_plain = _humanize_audience(mz, age, q, sector)
    hook = _build_hook_question(dom, mz_plain, news_text=news_text)
    tema = sec_plain if sec_plain != "el trabajo diario" else f"el costo de vida y los servicios en {mz_plain}"

    metrics = metrics or {}
    form_pct = round(float(metrics.get("formal_employment_pct", 62.0)))

    if form_pct >= 50 and sec_plain != "el trabajo diario":
        oportunidades = f"aprovechar la formalidad en {sec_plain} para reconversión laboral y mejorar traslados"
    elif form_pct >= 50:
        oportunidades = f"impulsar empleo formal, modernizar servicios y dinamizar la vida urbana en {mz_plain}"
    else:
        oportunidades = f"generar alivio directo al presupuesto familiar y acercar inversión a {mz_plain}"

    if dom == "Movilidad y Transporte":
        desafios = f"evitar que los arriendos, la inseguridad y el área de la ciudad fuera de esta red dejen rezagados a {who_plain}"
    else:
        desafios = f"evitar que los arriendos, la inseguridad y la brecha territorial dejen rezagados a {who_plain}"

    return (
        f"{hook}\n\n"
        f"A partir de la noticia {news_clause}, le he consultado a los habitantes del gemelo digital de Antofagasta "
        f"qué opinan sobre {tema}, en el año {target_year}.\n\n"
        f"En ese horizonte observamos que en una ciudad sobre los {pop_k} habitantes, las mayores oportunidades están en {oportunidades} "
        f"y los mayores desafíos están en {desafios}. ¿Qué opinas?\n\n"
        f"Comparte tus pensamientos en los comentarios."
    )


def _deterministic_news_projection(
    news_text: str,
    target_date: date,
    years_ahead: float,
    proj_pop: int,
    proj_tmax: float,
    metrics: dict,
    filters: dict[str, list[str]],
    tctx: dict | None = None,
) -> dict:
    snippet = _extract_news_snippet(news_text, 140)
    mz = ", ".join(filters.get("macrozona") or [metrics.get("dominant_macrozona", "Antofagasta")])
    q = ", ".join(filters.get("quintil") or [metrics.get("dominant_quintil", "Mixto")])
    age = ", ".join(filters.get("age_group") or ["Todos los tramos"])
    sector = ", ".join(filters.get("economic_sector") or ["Servicios, Comercio y Minería"])
    yr = target_date.year
    tctx = tctx or {}
    inf_pct = metrics.get("informal_or_unemployed_pct", 34.0)
    form_pct = metrics.get("formal_employment_pct", 66.0)
    sen_proj = metrics.get("projected_senior_65_plus_pct", 14.0)
    arr = int(tctx.get("arriendo_prom_clp", 650000))
    camps = int(tctx.get("campamentos_est", 18))
    inseg = float(tctx.get("percepcion_inseguridad_pct", 58.0))
    vel = float(tctx.get("vel_punta_kmh", 21.0))
    paes = float(tctx.get("paes_promedio", 605.0))
    pop_fmt = f"{proj_pop:,}".replace(",", ".")

    return {
        "city_evolution_summary": (
            f"Al {target_date.isoformat()} (+{years_ahead:.1f} años, {pop_fmt} hab. proyectados y {proj_tmax:.1f} °C estivales), "
            f"la simulación sugiere que las personas en {mz} percibirían efectos desiguales frente a la noticia ('{snippet}'): "
            f"donde un {inf_pct}% carece de empleo formal estable, con arriendos cercanos a ${arr:,} CLP y traslados a {vel} km/h, "
            f"los hogares tienden a sentir mayor presión sobre su presupuesto y el acceso oportuno a servicios.".replace(",", ".")
        ),
        "structural_impacts": {
            "urbano_territorial": f"Con {camps} asentamientos/campamentos estimados y velocidad punta de {vel} km/h en {mz}, los residentes podrían percibir mayor segregación Norte–Sur si no se acompaña de transporte y suelo habilitado.",
            "economico_laboral": f"En {sector}, el segmento formal ({form_pct}%) tiende a sentirse más protegido, mientras el {inf_pct}% informal o desocupado expresa mayor vulnerabilidad frente a alzas de costo de vida.",
            "sociodemografico": f"Para el año {yr}, la población 65+ proyectada hacia {sen_proj}% en el segmento ({age}) apreciaría más servicios de cuidado cercanos y menor exigencia de traslados.",
            "institucional_civico": f"Con {inseg}% de percepción de inseguridad base y brecha educativa (PAES {paes} pts), la ciudadanía tiende a desconfiar de anuncios sin trazabilidad barrial.",
        },
        "focus_group": [
            {
                "round": 1,
                "speaker": f"Participante 1 · Vecina/o de {mz}",
                "segment": f"{mz} · {q} · {age}",
                "stance": "Alerta pragmática",
                "intervention": f"Mirando lo que pasó desde la noticia de 2026 hasta hoy ({yr}), en {mz} lo sentimos directo en el bolsillo y en los tiempos de traslado diarios.",
            },
            {
                "round": 1,
                "speaker": f"Participante 2 · Trabajador/a {sector}",
                "segment": f"{sector} · {q}",
                "stance": "Expectativa condicionada",
                "intervention": f"La noticia generó expectativas altas, pero en {yr} vemos que quienes trabajan sin red formal siguen absorbiendo el costo de la transición.",
            },
            {
                "round": 1,
                "speaker": "Participante 3 · Liderazgo Juvenil / Estudiantil",
                "segment": f"{age} · Antofagasta",
                "stance": "Propositivo-crítico",
                "intervention": f"Para nuestra generación al {yr}, el tema ya no es solo el anuncio original, sino si tenemos oportunidades reales de formación y vivienda en la ciudad.",
            },
            {
                "round": 2,
                "speaker": f"Participante 1 · Vecina/o de {mz}",
                "segment": f"{mz} · {q}",
                "stance": "Demanda de equidad",
                "intervention": f"Coincido con lo que señalan sobre empleo y juventud: sin inversión focalizada en {mz}, la brecha con el borde costero sur se vuelve irreversible.",
            },
            {
                "round": 2,
                "speaker": f"Participante 2 · Trabajador/a {sector}",
                "segment": f"{sector} · {q}",
                "stance": "Búsqueda de acuerdos",
                "intervention": f"Si al {yr} se consolidan mesas locales con metas medibles por barrio, el escenario todavía puede traducirse en bienestar tangible.",
            },
        ],
        "discourse_analysis": {
            "emotional_tone": f"Ambivalencia cautelosa en {yr}: mezcla de expectativa de desarrollo con fatiga frente a promesas no territorializadas (polarización moderada).",
            "dominant_frames": [
                "Marco de equidad territorial: quién gana y quién paga los costos urbanos entre Norte, Centro y Sur.",
                "Marco de costo de vida y estabilidad laboral: traducción concreta de la noticia al presupuesto del hogar.",
                "Marco de credibilidad institucional: distancia entre los anuncios regionales y la vida cotidiana del barrio.",
            ],
            "key_concepts": ["Costo de vida", "Equidad Norte–Sur", "Empleo local", "Plazos reales", "Infraestructura", "Confianza"],
            "opinion_synthesis": (
                f"El análisis discursivo al {target_date.isoformat()} muestra que el público ({q}, {age} en {mz}) evalúa la evolución de la noticia "
                "no por su impacto macroeconómico abstracto, sino por tres pruebas prácticas: alivio en gastos del hogar, acceso cercano a servicios y empleo de calidad."
            ),
            "consensus_and_cleavages": [
                "Consenso: urgencia de transparencia territorial y retorno visible en barrios más allá del eje céntrico.",
                "Clivaje principal: hogares vulnerables (Q1–Q2) exigen protección inmediata; sectores Q4–Q5 priorizan certeza regulatoria y eficiencia urbana.",
            ],
        },
        "osterwalder_empathy_maps": [
            {
                "persona_label": f"Público A · Hogar Vulnerable / Emergente ({mz})",
                "segment_tag": f"{mz} · Q1–Q2 · {age}",
                "thinks_and_feels": [
                    f"Siente incertidumbre sobre si la evolución de la noticia al {yr} encarecerá el arriendo o el transporte.",
                    "Piensa que las grandes transformaciones suelen llegar tarde a su sector.",
                ],
                "sees": [
                    "Alzas graduales en servicios básicos y competencia por empleos locales.",
                    "Obras o proyectos visibles en ejes centrales, pero déficit de equipamiento cercano.",
                ],
                "hears": [
                    "Conversaciones vecinales sobre costo de la vida y promesas de inversión regional.",
                    "Debates en radios locales y redes sociales sobre empleo para residentes.",
                ],
                "says_and_does": [
                    "Ajusta el presupuesto familiar y prioriza redes de apoyo comunitario.",
                    "Exige subsidios focalizados y cupos laborales locales en cabildos.",
                ],
                "pains": [
                    "Pérdida de poder adquisitivo y largos tiempos de desplazamiento.",
                    "Sensación de postergación territorial frente a otras zonas de la comuna.",
                ],
                "gains": [
                    "Estabilidad de ingresos, acceso a servicios cercanos y alivio en gastos mensuales.",
                    "Seguridad habitacional y oportunidades concretas para hijos/jóvenes.",
                ],
            },
            {
                "persona_label": f"Público B · Trabajador / Pyme Local ({sector})",
                "segment_tag": f"{sector} · Q3 · Formal/Mixto",
                "thinks_and_feels": [
                    f"Evalúa al {yr} cómo adaptarse a las nuevas reglas y demanda generadas tras la noticia.",
                    "Siente presión por mantener competitividad y retener talento.",
                ],
                "sees": [
                    "Cambios en proveedores, demanda de servicios y congestión en corredores urbanos.",
                    "Digitalización y nuevas exigencias técnicas en faenas y comercio.",
                ],
                "hears": [
                    "Gremios y cámaras locales pidiendo encadenamiento productivo regional.",
                    "Clientes más exigentes respecto a precios y calidad de atención.",
                ],
                "says_and_does": [
                    "Busca reconversión técnica, financiamiento y alianzas con otros emprendedores.",
                    "Compara costos operativos antes de ampliar o contratar personal.",
                ],
                "pains": [
                    "Burocracia, incertidumbre de plazos y alzas en arriendos comerciales.",
                    "Dificultad para competir con grandes operadores externos.",
                ],
                "gains": [
                    "Reglas claras, contratos locales y capacitación alineada con la economía de Antofagasta.",
                    "Mejor conectividad logística y seguridad en barrios comerciales.",
                ],
            },
            {
                "persona_label": "Público C · Ciudadanía Joven / Profesional Conectada",
                "segment_tag": "15–34 años · Educación Sup. / Digital",
                "thinks_and_feels": [
                    f"Se pregunta al {yr} si Antofagasta ofrece calidad de vida para quedarse o emigrar.",
                    "Valora la sostenibilidad ambiental, el espacio público y la innovación.",
                ],
                "sees": [
                    "Brecha entre el potencial económico de la región y su oferta cultural/urbana.",
                    "Impactos ambientales, estrés hídrico/térmico y debates en redes digitales.",
                ],
                "hears": [
                    "Tendencias globales sobre transición energética, IA y ciudades resilientes.",
                    "Críticas de pares sobre falta de áreas verdes y alto costo de vivienda.",
                ],
                "says_and_does": [
                    "Opina activamente en plataformas digitales y participa en causas urbanas/ambientales.",
                    "Busca empleos flexibles, formación continua y vida en borde costero.",
                ],
                "pains": [
                    "Alto costo de emancipación/arriendo y percepción de estancamiento urbano.",
                    "Desconexión entre instituciones tradicionales y demandas juveniles.",
                ],
                "gains": [
                    "Ciudad moderna, verde y conectada con empleo tecnológico y cultura.",
                    "Participación real y transparencia en datos públicos.",
                ],
            },
        ],
        "behavioral_observatory": _build_behavioral_observatory(
            news_text=news_text,
            target_year=yr,
            mz=mz,
            sector=sector,
            metrics=metrics,
            tctx=tctx,
        ),
        "rrss_video_script": _compose_rrss_script(
            news_text=news_text,
            target_year=yr,
            proj_pop=proj_pop,
            mz=mz,
            age=age,
            q=q,
            sector=sector,
            opinion_synthesis="",
            consensus_and_cleavages=[
                "Consenso: urgencia de transparencia territorial y retorno visible en barrios más allá del eje céntrico."
            ],
            maps=[{"pains": ["pérdida de poder adquisitivo y largos tiempos de desplazamiento"]}],
            metrics=metrics,
            tctx=tctx,
        ),
    }


def simulate_news_future_projection(
    target_date: date,
    news_text: str,
    filters: dict[str, list[str]] | None = None,
    backend: Literal["auto", "gemini", "ollama", "offline"] = "auto",
    db_path: Path = DUCKDB_PATH,
) -> NewsFutureProjection:
    """Project city evolution from a present news item to target_date with Focus Group, Discourse Analysis & Osterwalder Maps."""
    filters = filters or {}
    sub_df, total_pop = filter_synthetic_subgroup(filters, db_path=db_path)

    days_ahead = max(0, (target_date - BASELINE_DATE).days)
    years_ahead = round(days_ahead / 365.25, 2)
    metrics = _compute_temporal_projection_metrics(sub_df, total_pop, years_ahead)
    dom_mz = str(metrics.get("dominant_macrozona", "Centro Histórico"))
    tctx = _load_territorial_context(dom_mz, db_path=db_path)
    days_since_censo = max(0, (target_date - CENSO_2024_DATE).days)
    proj_pop = int(round(CENSO_2024_POP * ((1.0 + ANNUAL_POP_GROWTH) ** (days_since_censo / 365.25))))
    proj_tmax = round(25.4 + 0.035 * max(0.0, (target_date.year - 2026)), 2)

    avail = check_backends()
    chosen = backend
    if backend == "auto":
        if avail["gemini"]:
            chosen = "gemini"
        elif avail["ollama"]:
            chosen = "ollama"
        else:
            chosen = "offline"

    facts = _extract_news_facts(news_text, target_date)

    prompt_base = (
        "Eres un analista de datos urbanos y divulgador científico de IAntofagasta (Antofagasta, Chile).\n"
        f"FECHA OBJETIVO SIMULADA: {target_date.isoformat()} (+{years_ahead} años desde hoy)\n"
        f"ANCLAJE TEMPORAL OBLIGATORIO: {facts['timeline_note']}\n"
        f"CIFRAS CLAVE DE LA NOTICIA: {', '.join(facts['key_figures']) or 'N/A'}\n"
        f"PROYECCIÓN DEMOGRÁFICA DE LA CIUDAD: {proj_pop:,} habitantes · Tmax estival: {proj_tmax} °C\n"
        f"FILTROS SELECCIONADOS: {json.dumps(filters, ensure_ascii=False)}\n"
        f"DATOS EMPÍRICOS DEL SUBGRUPO: {json.dumps(metrics, ensure_ascii=False)}\n"
        f"DATOS TERRITORIALES DE {dom_mz}: {json.dumps(tctx, ensure_ascii=False)}\n"
        f"NOTICIA:\n\"\"\"\n{news_text.strip()}\n\"\"\"\n\n"
        "REGLAS: NO afirmes certezas absolutas (usa 'perciben', 'aprecian', 'tienden a sentir', 'expresan preocupación'). "
        "Respeta los datos reales del subgrupo (si formal_employment_pct > 50%, analiza reconversión y empleo formal, NO inventes alta informalidad). "
        "Nota: 'senior_65_plus_pct' es la proporción actual, NO un crecimiento anual.\n"
    )

    prompt_full = prompt_base + (
        "Responde SOLO en JSON válido con esta estructura exacta:\n"
        "{\n"
        '  "city_evolution_summary": "párrafo analítico de 3-4 frases sobre qué se desprende de los datos al año objetivo",\n'
        '  "structural_impacts": {"urbano_territorial": "frase distinta...", "economico_laboral": "frase distinta...", "sociodemografico": "frase distinta...", "institucional_civico": "frase distinta..."},\n'
        '  "focus_group": [{"round": 1, "speaker": "...", "segment": "...", "stance": "...", "intervention": "..."}, ... (5 turnos ÚNICOS en 2 rondas)],\n'
        '  "discourse_analysis": {"emotional_tone": "tono breve...", "dominant_frames": ["marco completo 8-14 palabras...", "marco completo...", "marco completo..."], "key_concepts": ["...", "...", "...", "..."], "opinion_synthesis": "síntesis analítica distinta al tono emocional...", "consensus_and_cleavages": ["...", "..."]},\n'
        '  "osterwalder_empathy_maps": [\n'
        '    {"persona_label": "...", "segment_tag": "...", "thinks_and_feels": ["frase única 8-16 palabras..."], "sees": ["frase única diferente..."], "hears": ["frase única diferente..."], "says_and_does": ["frase única diferente..."], "pains": ["dolor concreto diferente..."], "gains": ["ganancia esperada diferente..."]},\n'
        '    ... (3 públicos distintos sin repetir frases entre cuadrantes ni personas)\n'
        "  ],\n"
        '  "rrss_video_script": "Guión hablado para video corto (110 a 145 palabras, ~50-58 seg), tono no categórico (perciben, sienten, valorarían), sin jerga técnica (Q1-Q5, quintil, macrozona) ni corchetes. Sigue EXACTAMENTE este esquema: (1) Pregunta inicial gancho sobre el tema; (2) y a partir de la noticia sobre (...), le he preguntado a los habitantes del gemelo digital de Antofagasta qué opinan sobre (...) en el año '
        f'{target_date.year}'
        '.; (3) En ese horizonte observamos que (...): las mayores oportunidades están en (...), y los mayores desafíos están en (...).; (4) Cierra con: ¿Qué opinas? Te leo en los comentarios."\n'
        "}"
    )

    data: dict | None = None
    used_label = chosen
    if chosen == "gemini" and avail["gemini"]:
        try:
            data = _call_gemini(prompt_full)
            used_label = f"gemini:{GEMINI_MODEL}"
        except Exception:
            data = None
    elif chosen == "ollama" and avail["ollama"]:
        # Two focused calls so 3B local model does not collapse or copy-paste across 25 fields
        try:
            p1 = prompt_base + (
                "Responde SOLO en JSON válido con las claves:\n"
                "{\n"
                '  "city_evolution_summary": "párrafo de 3-4 frases interpretando datos y cifras de la noticia al año objetivo",\n'
                '  "structural_impacts": {"urbano_territorial": "impacto urbano...", "economico_laboral": "impacto laboral en el sector...", "sociodemografico": "impacto demográfico...", "institucional_civico": "impacto institucional..."},\n'
                '  "discourse_analysis": {"emotional_tone": "breve descripción del clima emocional", "dominant_frames": ["marco completo de 8-14 palabras", "segundo marco completo", "tercer marco completo"], "key_concepts": ["concepto1", "concepto2", "concepto3", "concepto4"], "opinion_synthesis": "síntesis analítica profunda distinta al tono emocional", "consensus_and_cleavages": ["consenso...", "clivaje..."]},\n'
                '  "rrss_video_script": "Guión fluido de 110 a 145 palabras (~55 seg), tono no categórico, sin Q1-Q5/quintil/macrozona. Esquema obligatorio: (1) Pregunta inicial gancho; (2) y a partir de la noticia sobre (...), le he preguntado a los habitantes del gemelo digital de Antofagasta qué opinan sobre (...) en el año '
                f'{target_date.year}'
                '.; (3) En ese horizonte observamos que (...): las mayores oportunidades están en (...), y los mayores desafíos están en (...).; (4) ¿Qué opinas? Te leo en los comentarios."\n'
                "}"
            )
            p2 = prompt_base + (
                "Responde SOLO en JSON válido con 'focus_group', 'osterwalder_empathy_maps' y 'behavioral_observatory'. "
                "PROHIBIDO usar puntos suspensivos '...', corchetes '[]' o copiar etiquetas del esquema. Cada campo debe ser una oración completa y específica a la noticia:\n"
                "{\n"
                '  "focus_group": [{"round": 1, "speaker": "Nombre y rol", "segment": "sector y perfil", "stance": "postura", "intervention": "opinión concreta de 18 a 28 palabras"}, ... (5 turnos únicos en 2 rondas)],\n'
                '  "osterwalder_empathy_maps": [\n'
                '    {"persona_label": "Público A", "segment_tag": "perfil", "thinks_and_feels": ["oración completa"], "sees": ["oración completa"], "hears": ["oración completa"], "says_and_does": ["oración completa"], "pains": ["oración completa"], "gains": ["oración completa"]},\n'
                '    {"persona_label": "Público B", "segment_tag": "perfil", "thinks_and_feels": ["oración completa"], "sees": ["oración completa"], "hears": ["oración completa"], "says_and_does": ["oración completa"], "pains": ["oración completa"], "gains": ["oración completa"]},\n'
                '    {"persona_label": "Público C", "segment_tag": "perfil", "thinks_and_feels": ["oración completa"], "sees": ["oración completa"], "hears": ["oración completa"], "says_and_does": ["oración completa"], "pains": ["oración completa"], "gains": ["oración completa"]}\n'
                "  ],\n"
                '  "behavioral_observatory": {\n'
                '    "say_do_gaps": [{"declared_attitude": "actitud declarada en el debate", "observed_behavior": "conducta real observada con cifras o fricciones concretas", "comb_barrier": "Capacidad económica u Oportunidad física específica", "gap_magnitude_pct": 28.0}],\n'
                '    "ethnographic_log": [\n'
                '      {"window": "Mañana (07:30–09:30)", "node": "lugar específico de Antofagasta", "observed_conduct": "observación detallada de 20-30 palabras sobre conductas visibles sin entrevistar"},\n'
                '      {"window": "Tarde (13:00–17:00)", "node": "segundo lugar específico", "observed_conduct": "observación detallada de 20-30 palabras sobre conductas visibles"},\n'
                '      {"window": "Noche (19:30–22:30)", "node": "tercer lugar específico", "observed_conduct": "observación detallada de 20-30 palabras sobre conductas visibles"}\n'
                "    ],\n"
                '    "behavioral_synthesis": "síntesis analítica de lo que la gente hace en la práctica"\n'
                "  }\n"
                "}"
            )
            d1 = _call_ollama(p1)
            d2 = _call_ollama(p2)
            if isinstance(d1, dict) and isinstance(d2, dict):
                data = {**d1, **d2}
                used_label = f"ollama:{OLLAMA_MODEL}"
        except Exception:
            data = None

    det_fb = _deterministic_news_projection(
        news_text=news_text,
        target_date=target_date,
        years_ahead=years_ahead,
        proj_pop=proj_pop,
        proj_tmax=proj_tmax,
        metrics=metrics,
        filters=filters,
        tctx=tctx,
    )

    if not isinstance(data, dict) or "discourse_analysis" not in data or "osterwalder_empathy_maps" not in data:
        data = det_fb
        used_label = "offline-statistical-grounded"

    # Gate 1: Focus group deduplication
    fg_raw = data.get("focus_group", [])
    fg_texts = [str(t.get("intervention", "")).strip() for t in fg_raw if isinstance(t, dict)]
    if len(set(fg_texts)) < max(3, len(fg_texts) - 1):
        data["focus_group"] = det_fb["focus_group"]

    # Gate 2: Osterwalder cross-quadrant & cross-persona orthogonality
    maps_raw = data.get("osterwalder_empathy_maps", [])
    all_bullets: list[str] = []
    bad_maps = len(maps_raw) < 2
    for om in maps_raw:
        if not isinstance(om, dict):
            bad_maps = True
            break
        q_vals = []
        for k in ("thinks_and_feels", "sees", "hears", "says_and_does", "pains", "gains"):
            items = om.get(k) or []
            if not items or len(str(items[0]).strip()) < 22:
                bad_maps = True
            q_vals.extend(str(x).strip().lower() for x in items)
        if len(set(q_vals)) < max(3, len(q_vals) - 1):
            bad_maps = True
        all_bullets.extend(q_vals)
    if not bad_maps and len(set(all_bullets)) < len(all_bullets) * 0.65:
        bad_maps = True
    if bad_maps:
        data["osterwalder_empathy_maps"] = det_fb["osterwalder_empathy_maps"]

    # Gate 3: Discourse frames & synthesis distinctness
    da_dict = data.get("discourse_analysis", {})
    frames = da_dict.get("dominant_frames") or []
    if len(frames) < 2 or any(len(str(f).split()) < 4 for f in frames):
        da_dict["dominant_frames"] = det_fb["discourse_analysis"]["dominant_frames"]
    if str(da_dict.get("opinion_synthesis", "")).strip().lower() == str(da_dict.get("emotional_tone", "")).strip().lower():
        da_dict["opinion_synthesis"] = det_fb["discourse_analysis"]["opinion_synthesis"]
    data["discourse_analysis"] = da_dict

    # Gate 4: Structural impacts distinctness
    si_dict = data.get("structural_impacts", {})
    si_vals = [str(v).strip().lower() for v in si_dict.values() if v]
    if len(set(si_vals)) < 3:
        data["structural_impacts"] = det_fb["structural_impacts"]

    # Gate 5: RRSS 60s length (>= 105 words) + anti-jargon + news relevance
    raw_script = (data.get("rrss_video_script") or "").strip()
    raw_low = raw_script.lower()
    has_placeholders = ("[" in raw_script) or ("]" in raw_script) or ("<" in raw_script)
    has_jargon = any(j in raw_script for j in ("Q1", "Q2", "Q3", "Q4", "Q5", "quintil", "macrozona", "tramo"))
    has_bureaucracy = any(b in raw_low for b in ("oficina de partes", "de que,", "con fecha "))
    has_leaked = "ampliación portuaria" in raw_low and "ampliación portuaria" not in news_text.lower()
    news_kw = [w.strip(".,;:¡!¿?\"'()") for w in news_text.lower().split() if len(w.strip(".,;:¡!¿?\"'()")) >= 5]
    mentions_news = (not news_kw) or any(w in raw_low for w in news_kw)
    valid_prefix = (
        raw_script.startswith("¿")
        and "gemelo digital de Antofagasta" in raw_script
        and "las mayores oportunidades" in raw_low
        and "los mayores desafíos" in raw_low
    )
    enough_depth = 75 <= len(raw_script.split()) <= 140
    has_parens = "(" in raw_script or ")" in raw_script
    if not raw_script or not enough_depth or has_parens or has_placeholders or has_jargon or has_bureaucracy or has_leaked or not mentions_news or not valid_prefix:
        da_obj = DiscourseAnalysis(**data.get("discourse_analysis", {}))
        mz_lbl = ", ".join(filters.get("macrozona") or [dom_mz])
        q_lbl = ", ".join(filters.get("quintil") or [metrics.get("dominant_quintil", "todos los quintiles")])
        age_lbl = ", ".join(filters.get("age_group") or ["todos los tramos"])
        sec_lbl = ", ".join(filters.get("economic_sector") or ["servicios, comercio y minería"])
        final_script = _compose_rrss_script(
            news_text=news_text,
            target_year=target_date.year,
            proj_pop=proj_pop,
            mz=mz_lbl,
            age=age_lbl,
            q=q_lbl,
            sector=sec_lbl,
            opinion_synthesis=da_obj.opinion_synthesis,
            consensus_and_cleavages=da_obj.consensus_and_cleavages,
            maps=data.get("osterwalder_empathy_maps", []),
            metrics=metrics,
            tctx=tctx,
        )
    else:
        final_script = raw_script
        if "?" not in final_script and "comentarios" not in final_script.lower():
            final_script = final_script.rstrip(".") + ". ¿Y tú qué opinas sobre este futuro para Antofagasta? Te leo en los comentarios."

    # Gate 6: Behavioral Observatory
    # For local 3B Ollama, always use the domain-adaptive empirical COM-B + Antofagasta Meta-Observer engine
    # to avoid hallucinated Santiago places or echoed schema strings; accept LLM observatory only for Gemini after strict checks.
    bo_det = det_fb["behavioral_observatory"]
    bo_raw = data.get("behavioral_observatory") if used_label.startswith("gemini:") else None
    bad_markers = (
        "...", "lo que declaran", "lo que realmente hacen", "capacidad/oportunidad",
        "nodo urbano", "observación detallada", "lugar específico",
        "actitud declarada", "conducta real observada", "capacidad económica u oportunidad",
    )
    if not isinstance(bo_raw, dict):
        bo_final = bo_det
    else:
        log_raw = bo_raw.get("ethnographic_log") or []
        gaps_raw = bo_raw.get("say_do_gaps") or []
        log_texts = [str(l.get("observed_conduct", "")).strip() for l in log_raw if isinstance(l, dict)]
        log_nodes = [str(l.get("node", "")).strip() for l in log_raw if isinstance(l, dict)]
        valid_log = (
            len(log_raw) == 3
            and len(set(log_texts)) == 3
            and all(len(t) >= 65 and not t.lower().startswith("observo conductas") and not any(m in t.lower() for m in bad_markers) for t in log_texts)
            and all(len(n) >= 6 and not any(m in n.lower() for m in bad_markers) for n in log_nodes)
        )
        valid_gaps = (
            len(gaps_raw) >= 1
            and all(
                isinstance(g, dict)
                and len(str(g.get("declared_attitude", ""))) >= 30
                and len(str(g.get("observed_behavior", ""))) >= 35
                and not any(m in (str(g.get("declared_attitude", "")) + " " + str(g.get("observed_behavior", "")) + " " + str(g.get("comb_barrier", ""))).lower() for m in bad_markers)
                for g in gaps_raw
            )
        )
        syn_raw = str(bo_raw.get("behavioral_synthesis", "")).strip()
        valid_syn = len(syn_raw) >= 50 and not any(m in syn_raw.lower() for m in bad_markers)
        bo_final = {
            "domain_detected": bo_det["domain_detected"],
            "indicators": bo_det["indicators"],
            "say_do_gaps": gaps_raw if valid_gaps else bo_det["say_do_gaps"],
            "ethnographic_log": log_raw if valid_log else bo_det["ethnographic_log"],
            "behavioral_synthesis": syn_raw if valid_syn else bo_det["behavioral_synthesis"],
        }

    return NewsFutureProjection(
        target_date=target_date.isoformat(),
        years_ahead=years_ahead,
        projected_city_pop=proj_pop,
        projected_tmax_c=proj_tmax,
        subgroup_pop=int(metrics.get("subgroup_pop", 0)),
        subgroup_share_pct=float(metrics.get("subgroup_share_pct", 0.0)),
        backend_used=used_label,
        news_excerpt=_extract_news_snippet(news_text),
        city_evolution_summary=data.get("city_evolution_summary", ""),
        structural_impacts=data.get("structural_impacts", {}),
        focus_group=[NewsFocusTurn(**t) for t in data.get("focus_group", [])],
        discourse_analysis=DiscourseAnalysis(**data.get("discourse_analysis", {})),
        osterwalder_empathy_maps=[OsterwalderMap(**m) for m in data.get("osterwalder_empathy_maps", [])],
        behavioral_observatory=BehavioralObservatory(**bo_final),
        rrss_video_script=final_script,
    )
