"""News-to-Future City Evolution, Future Focus Group, Discourse Analysis,
and Alexander Osterwalder Empathy Maps for IAntofagasta Digital Twin (2026-2050).
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from typing import Literal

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
    rrss_video_script: str = ""


def _extract_news_snippet(news_text: str, max_len: int = 180) -> str:
    clean = " ".join(news_text.strip().split())
    return clean if len(clean) <= max_len else clean[: max_len - 3] + "..."


def _summarize_news_for_speech(news_text: str) -> str:
    """Turn raw news headline/body into a natural spoken clause without quotes or ellipses."""
    clean = " ".join(news_text.strip().split()).rstrip(".,;:")
    first_sent = clean.split(".")[0].strip()
    words = first_sent.split()
    if len(words) > 15:
        first_sent = " ".join(words[:15])
    if first_sent:
        first_sent = first_sent[0].lower() + first_sent[1:]
    return f"de que {first_sent}"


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
) -> str:
    """Redact a fluent <40s RRSS spoken script synthesized from the generated simulation data."""
    news_clause = _summarize_news_for_speech(news_text)
    pop_k = f"{round(proj_pop / 1000):,} mil".replace(",", ".")
    who_plain, mz_plain, sec_plain = _humanize_audience(mz, age, q, sector)
    tema = f"cómo cambia su costo de vida, {sec_plain} y los servicios en {mz_plain}"

    pain_hint = ""
    if maps and isinstance(maps[0], dict) and maps[0].get("pains"):
        pain_hint = str(maps[0]["pains"][0]).rstrip(".").lower()
    cons_hint = ""
    if consensus_and_cleavages:
        cons_hint = str(consensus_and_cleavages[0]).replace("Consenso:", "").strip().rstrip(".").lower()

    if pain_hint and cons_hint:
        hallazgo = (
            f"en una ciudad que ya supera los {pop_k} habitantes, {who_plain} temen {pain_hint}, "
            f"y piden {cons_hint} para que el cambio se note en la vida diaria"
        )
    elif opinion_synthesis:
        clean_syn = opinion_synthesis.strip().rstrip(".")
        hallazgo = clean_syn[0].lower() + clean_syn[1:]
    else:
        hallazgo = (
            f"en una ciudad que supera los {pop_k} habitantes, los vecinos piden aliviar el presupuesto familiar "
            f"y que las mejoras lleguen por igual a todos los barrios"
        )

    return (
        f"He construido un gemelo digital de Antofagasta y a partir de la noticia {news_clause}, "
        f"le he consultado a los habitantes de la ciudad el año {target_year} sobre {tema}. "
        f"A partir de esto sabemos que {hallazgo}."
    )


def _deterministic_news_projection(
    news_text: str,
    target_date: date,
    years_ahead: float,
    proj_pop: int,
    proj_tmax: float,
    metrics: dict,
    filters: dict[str, list[str]],
) -> dict:
    snippet = _extract_news_snippet(news_text, 140)
    mz = ", ".join(filters.get("macrozona") or [metrics.get("top_macrozona", "Antofagasta")])
    q = ", ".join(filters.get("quintil") or [metrics.get("top_quintil", "Mixto")])
    age = ", ".join(filters.get("age_group") or ["Todos los tramos"])
    sector = ", ".join(filters.get("economic_sector") or ["Servicios, Comercio y Minería"])
    yr = target_date.year

    return {
        "city_evolution_summary": (
            f"Al {target_date.isoformat()} (+{years_ahead:.1f} años), Antofagasta proyecta {proj_pop:,} habitantes "
            f"y una temperatura estival media de {proj_tmax:.1f} °C. A partir de la noticia planteada ('{snippet}'), "
            f"la ciudad reorganiza sus dinámicas en {mz}, presionando la infraestructura urbana, el mercado laboral en "
            f"{sector} y la capacidad de respuesta municipal frente al segmento {q} ({age})."
        ).replace(",", "."),
        "structural_impacts": {
            "urbano_territorial": f"Reconfiguración de flujos y demanda de suelo/servicios en {mz} al {yr}, con foco en conectividad Norte–Sur y equipamiento barrial.",
            "economico_laboral": f"Ajuste en ingresos y empleabilidad dentro de {sector} para el segmento {q}, ampliando la brecha entre empleo formal e informal.",
            "sociodemografico": f"Con {proj_pop:,} hab. al {yr}, el tramo {age} redefine expectativas sobre vivienda, educación, cuidados y costo de vida.",
            "institucional_civico": "Mayor exigencia ciudadana por trazabilidad presupuestaria, participación temprana y cumplimiento de plazos comprometidos.",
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
    if not sub_df.empty:
        metrics["top_macrozona"] = str(sub_df["macrozona"].mode().iloc[0])
        metrics["top_quintil"] = str(sub_df["quintil"].mode().iloc[0])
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

    prompt = (
        "Eres el motor de prospectiva socioterritorial, análisis de discurso y diseño estratégico de IAntofagasta (Antofagasta, Chile).\n"
        f"FECHA OBJETIVO SIMULADA: {target_date.isoformat()} (+{years_ahead} años desde hoy)\n"
        f"PROYECCIÓN DEMOGRÁFICA DE LA CIUDAD A ESA FECHA: {proj_pop:,} habitantes · Tmax estival proyectada: {proj_tmax} °C\n"
        f"FILTROS DE POBLACIÓN SELECCIONADOS: {json.dumps(filters, ensure_ascii=False)}\n"
        f"MÉTRICAS DEL SUBGRUPO FILTRADO: {json.dumps(metrics, ensure_ascii=False)}\n"
        f"NOTICIA / HECHO ACTUAL A PROYECTAR EN EL TIEMPO:\n\"\"\"\n{news_text.strip()}\n\"\"\"\n\n"
        "Simula cómo evoluciona Antofagasta desde esa noticia hasta la FECHA OBJETIVO y responde SOLO en JSON válido con esta estructura exacta:\n"
        "{\n"
        '  "city_evolution_summary": "párrafo de 3-4 frases explicando la evolución de la ciudad al año objetivo",\n'
        '  "structural_impacts": {"urbano_territorial": "...", "economico_laboral": "...", "sociodemografico": "...", "institucional_civico": "..."},\n'
        '  "focus_group": [{"round": 1, "speaker": "...", "segment": "...", "stance": "...", "intervention": "..."}, ... (5 turnos en 2 rondas opinando desde esa fecha futura)],\n'
        '  "discourse_analysis": {"emotional_tone": "...", "dominant_frames": ["...", "...", "..."], "key_concepts": ["...", "...", "...", "..."], "opinion_synthesis": "...", "consensus_and_cleavages": ["...", "..."]},\n'
        '  "osterwalder_empathy_maps": [\n'
        '    {"persona_label": "...", "segment_tag": "...", "thinks_and_feels": ["...", "..."], "sees": ["...", "..."], "hears": ["...", "..."], "says_and_does": ["...", "..."], "pains": ["...", "..."], "gains": ["...", "..."]},\n'
        '    ... (3 públicos distintos relevantes para la noticia y filtros)\n'
        "  ],\n"
        '  "rrss_video_script": "Redacta un guión de divulgación para video corto (< 40 seg, 65-85 palabras) basado EXCLUSIVAMENTE en la NOTICIA ingresada y en los hallazgos que acabas de generar arriba. Usa lenguaje sencillo y cercano, SIN jerga técnica (no digas Q1-Q5, quintil, macrozona ni tramos), SIN corchetes [] ni comillas. Estructura obligatoria: comienza con \'He construido un gemelo digital de Antofagasta y a partir de la noticia de que...\', continúa con \'le he consultado a los habitantes de la ciudad el año '
        f'{target_date.year}'
        ' sobre...\', y cierra con \'A partir de esto sabemos que...\'"\n'
        "}"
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

    if not isinstance(data, dict) or "discourse_analysis" not in data or "osterwalder_empathy_maps" not in data:
        data = _deterministic_news_projection(
            news_text=news_text,
            target_date=target_date,
            years_ahead=years_ahead,
            proj_pop=proj_pop,
            proj_tmax=proj_tmax,
            metrics=metrics,
            filters=filters,
        )
        used_label = "offline-statistical-grounded"

    fallback_script = _deterministic_news_projection(
        news_text=news_text,
        target_date=target_date,
        years_ahead=years_ahead,
        proj_pop=proj_pop,
        proj_tmax=proj_tmax,
        metrics=metrics,
        filters=filters,
    )["rrss_video_script"]

    raw_script = (data.get("rrss_video_script") or "").strip()
    raw_low = raw_script.lower()
    has_placeholders = ("[" in raw_script) or ("]" in raw_script) or ("<" in raw_script)
    has_jargon = any(j in raw_script for j in ("Q1", "Q2", "Q3", "Q4", "Q5", "quintil", "macrozona", "tramo"))
    has_leaked = "ampliación portuaria" in raw_low and "ampliación portuaria" not in news_text.lower()
    news_kw = [w.strip(".,;:¡!¿?\"'()") for w in news_text.lower().split() if len(w.strip(".,;:¡!¿?\"'()")) >= 5]
    mentions_news = (not news_kw) or any(w in raw_low for w in news_kw)
    valid_prefix = raw_script.startswith("He construido un gemelo digital de Antofagasta")
    if not raw_script or has_placeholders or has_jargon or has_leaked or not mentions_news or not valid_prefix or len(raw_script) < 90:
        da_obj = DiscourseAnalysis(**data.get("discourse_analysis", {}))
        mz_lbl = ", ".join(filters.get("macrozona") or [metrics.get("top_macrozona", "Antofagasta")])
        q_lbl = ", ".join(filters.get("quintil") or [metrics.get("top_quintil", "todos los quintiles")])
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
        )
    else:
        final_script = raw_script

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
        rrss_video_script=final_script,
    )
