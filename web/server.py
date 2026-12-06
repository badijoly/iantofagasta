"""FastAPI Web Server for IAntofagasta Digital Twin."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import sys
from typing import Literal

import duckdb
import numpy as np
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from iantofagasta.agents.focus_group import FocusGroupActor, simulate_focus_group_dialogue
from iantofagasta.agents.llm_router import check_backends, generate_empathy_map
from iantofagasta.config import DUCKDB_PATH
from iantofagasta.ingest.city_layers_and_sync import sync_live_environment
from iantofagasta.models.daily_pulse import compute_daily_pulse
from iantofagasta.scenarios.coupled_twin import (
    CoupledScenarioParams,
    compare_coupled_scenarios,
    run_backtest_validation,
    run_coupled_scenario,
)
from iantofagasta.scenarios.electoral_and_policy import simulate_policy_and_electoral_response
from iantofagasta.scenarios.feedforward import STRATEGIC_FRAMEWORKS, run_feedforward_analysis
from iantofagasta.scenarios.futures_chat import run_futures_chat
from iantofagasta.scenarios.heat_2026_2027 import run_heat_simulation
from iantofagasta.scenarios.news_projection import simulate_news_future_projection

STATIC_DIR = Path(__file__).resolve().parent / "static"
ASSETS_DIR = ROOT_DIR / "assets"

app = FastAPI(title="IAntofagasta Digital Twin API", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


class ChatRequest(BaseModel):
    situation: str
    conditions: str = ""
    target_date: str = "2027-06-01"
    filters: dict[str, list[str]] = Field(default_factory=dict)
    backend: Literal["auto", "ollama", "gemini", "offline"] = "auto"


class FeedForwardRequest(BaseModel):
    selected_strategies: list[str] = Field(default_factory=lambda: list(STRATEGIC_FRAMEWORKS.keys()))
    custom_topics: str = ""
    target_date: str = "2035-01-01"
    filters: dict[str, list[str]] = Field(default_factory=dict)
    backend: Literal["auto", "ollama", "gemini", "offline"] = "auto"


class HeatRequest(BaseModel):
    year_start: int = 2026
    year_end: int = 2027
    extra_tmax_anomaly_c: float = 0.0
    bahia_sst_delta_c: float = 0.0
    uv_delta: float = 0.0
    pm10_delta_ugm3: float = 0.0
    wind_delta_kmh: float = 0.0
    policy_cooling_centers: bool = False
    policy_cooling_subsidy_q1_q2: bool = False


class ElectoralRequest(BaseModel):
    policy_name: str = "Plan Sombra, Áreas Verdes y Refugios Climáticos"
    territorial_focus: str = "Todas"
    health_safety_gain: float = 0.75
    household_cost_impact: float = 0.15
    climate_urgency_weight: float = 0.65


class EmpathyRequest(BaseModel):
    macrozona: str | None = None
    quintil: str | None = None
    macrozonas: list[str] = Field(default_factory=lambda: ["Todas"])
    quintiles: list[str] = Field(default_factory=lambda: ["Todos"])
    scenario_context: str = "Transformación urbana, empleo y calidad de vida en Antofagasta"
    backend: Literal["auto", "ollama", "gemini", "offline"] = "auto"


class FocusGroupRequest(BaseModel):
    scenario_context: str = "Transformación urbana, empleo y calidad de vida en Antofagasta"
    actors: list[FocusGroupActor] = Field(default_factory=list)
    rounds: int = 2
    backend: Literal["auto", "ollama", "gemini", "offline"] = "auto"


class CoupledCompareRequest(BaseModel):
    scenario_a: CoupledScenarioParams
    scenario_b: CoupledScenarioParams | None = None


class NewsProjectionRequest(BaseModel):
    target_date: str = "2035-06-01"
    news_text: str
    filters: dict[str, list[str]] = Field(default_factory=dict)
    backend: Literal["auto", "ollama", "gemini", "offline"] = "auto"


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/overview")
def get_overview() -> dict:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        beh = con.execute("SELECT * FROM censo2024_behavior_summary").df().iloc[0].to_dict()
        aq = con.execute("SELECT * FROM env_air_quality_daily ORDER BY date DESC LIMIT 1").df().iloc[0].to_dict()
        bahia = con.execute("SELECT * FROM env_bahia_sanjorge_daily ORDER BY date DESC LIMIT 1").df().iloc[0].to_dict()
        dem = con.execute("SELECT * FROM ref_democracy_civic_health").df().to_dict(orient="records")
        pov = con.execute("SELECT * FROM ref_poverty_multidimensional").df().to_dict(orient="records")
        wb = con.execute("SELECT * FROM ref_wellbeing_indicators").df().to_dict(orient="records")
        clim = con.execute("SELECT * FROM climate_summer_comparison ORDER BY summer_season DESC LIMIT 12").df()
        agents_meta = con.execute(
            """
            SELECT DISTINCT macrozona, age_group, sex, quintil, employment_formality,
                   education_level, household_type, economic_sector, migration_origin, literacy_status
            FROM synthetic_agents
            """
        ).df()

    heat = run_heat_simulation()
    pulse = compute_daily_pulse(
        current_tmax_c=float(heat["base_tmax_c"]),
        current_pm10=float(aq["pm10_mean"]),
    )
    backends = check_backends()

    filter_options = {
        col: sorted(agents_meta[col].dropna().unique().tolist())
        for col in agents_meta.columns
    }
    clim["summer_season"] = clim["summer_season"].astype(str)

    return {
        "pulse": pulse,
        "backends": backends,
        "heat": heat,
        "censo2024_behavior": {k: float(v) if isinstance(v, (np.floating, float)) else int(v) for k, v in beh.items()},
        "air_quality": {k: (str(v) if k == "date" else float(v)) for k, v in aq.items()},
        "bahia_sanjorge": {k: (str(v) if k == "date" else float(v)) for k, v in bahia.items()},
        "democracy_health": dem,
        "poverty_dimensions": pov,
        "wellbeing_indicators": wb,
        "climate_seasons": clim.sort_values("summer_season").to_dict(orient="records"),
        "strategic_frameworks": list(STRATEGIC_FRAMEWORKS.keys()),
        "filter_options": filter_options,
    }


@app.get("/api/city-blocks")
def get_city_blocks() -> dict:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        df = con.execute(
            "SELECT centroid_lat, centroid_lon, macrozona FROM geo_manzanas WHERE TOTAL_PERS > 0"
        ).df()

    lat = df["centroid_lat"].to_numpy(dtype=float)
    lon = df["centroid_lon"].to_numpy(dtype=float)
    lat_min, lat_max = -23.745, -23.425
    lon_min, lon_max = -70.455, -70.362
    nx = np.clip((lon - lon_min) / (lon_max - lon_min), 0.02, 0.98)
    ny = np.clip(1.0 - (lat - lat_min) / (lat_max - lat_min), 0.02, 0.98)

    def _norm(pt_lat: float, pt_lon: float) -> list[float]:
        return [
            round((pt_lon - lon_min) / (lon_max - lon_min), 4),
            round(1.0 - (pt_lat - lat_min) / (lat_max - lat_min), 4),
        ]

    landmarks = [
        {"name": "La Portada", "xy": _norm(-23.506, -70.427)},
        {"name": "La Chimba", "xy": _norm(-23.553, -70.391)},
        {"name": "Hospital Regional", "xy": _norm(-23.619, -70.383)},
        {"name": "Plaza Colón & Reloj", "xy": _norm(-23.646, -70.398)},
        {"name": "Ruinas de Huanchaca", "xy": _norm(-23.681, -70.408)},
        {"name": "Caleta Coloso", "xy": _norm(-23.731, -70.436)},
    ]

    return {
        "blocks": [[round(float(x), 4), round(float(y), 4)] for x, y in zip(nx, ny)],
        "landmarks": landmarks,
    }


@app.post("/api/chat")
def post_chat(req: ChatRequest) -> dict:
    dt = date.fromisoformat(req.target_date)
    ans = run_futures_chat(
        situation=req.situation,
        conditions=req.conditions,
        target_date=dt,
        filters=req.filters,
        backend=req.backend,
    )
    return ans.model_dump()


@app.post("/api/feedforward")
def post_feedforward(req: FeedForwardRequest) -> dict:
    dt = date.fromisoformat(req.target_date)
    rep = run_feedforward_analysis(
        selected_strategies=req.selected_strategies,
        custom_topics=req.custom_topics,
        target_date=dt,
        filters=req.filters,
        backend=req.backend,
    )
    return rep.model_dump()


@app.post("/api/heat")
def post_heat(req: HeatRequest) -> dict:
    return run_heat_simulation(
        extra_tmax_anomaly_c=req.extra_tmax_anomaly_c,
        bahia_sst_delta_c=req.bahia_sst_delta_c,
        year_start=req.year_start,
        year_end=req.year_end,
        uv_delta=req.uv_delta,
        pm10_delta_ugm3=req.pm10_delta_ugm3,
        wind_delta_kmh=req.wind_delta_kmh,
        policy_cooling_centers=req.policy_cooling_centers,
        policy_cooling_subsidy_q1_q2=req.policy_cooling_subsidy_q1_q2,
    )


@app.post("/api/electoral")
def post_electoral(req: ElectoralRequest) -> dict:
    return simulate_policy_and_electoral_response(
        policy_name=req.policy_name,
        territorial_focus=req.territorial_focus,
        health_safety_gain=req.health_safety_gain,
        household_cost_impact=req.household_cost_impact,
        climate_urgency_weight=req.climate_urgency_weight,
    )


@app.post("/api/empathy")
def post_empathy(req: EmpathyRequest) -> dict:
    mzs = [req.macrozona] if req.macrozona else (req.macrozonas or ["Todas"])
    qs = [req.quintil] if req.quintil else (req.quintiles or ["Todos"])
    all_mz = not mzs or "Todas" in mzs
    all_q = not qs or "Todos" in qs

    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        clauses: list[str] = []
        params: list[str] = []
        if not all_mz:
            placeholders = ",".join(["?"] * len(mzs))
            clauses.append(f"macrozona IN ({placeholders})")
            params.extend(mzs)
        if not all_q:
            placeholders = ",".join(["?"] * len(qs))
            clauses.append(f"quintil IN ({placeholders})")
            params.extend(qs)
        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        seg = con.execute(f"SELECT * FROM synthetic_agents {where_sql}", params).df()

    mz_label = "Todas las macrozonas" if all_mz else ", ".join(mzs)
    q_label = "Todos los quintiles" if all_q else ", ".join(qs)

    if seg.empty:
        profile = {
            "macrozona": mz_label,
            "quintil": q_label,
            "ac_pct": 15.0,
            "mean_heat_vuln": 0.25,
            "population_count": 0,
        }
    else:
        profile = {
            "macrozona": mz_label,
            "quintil": q_label,
            "franja_territorial": str(seg["franja_territorial"].mode().iloc[0]),
            "age_group": str(seg["age_group"].mode().iloc[0]),
            "education_level": str(seg["education_level"].mode().iloc[0]),
            "employment_formality": str(seg["employment_formality"].mode().iloc[0]),
            "economic_sector": str(seg["economic_sector"].mode().iloc[0]),
            "housing_type": str(seg["housing_type"].mode().iloc[0]),
            "ac_pct": float(seg["has_ac"].mean() * 100),
            "mean_heat_vuln": float(seg["heat_vulnerability_index"].mean()),
            "population_count": int(len(seg) * 40),
        }
    em = generate_empathy_map(
        profile,
        scenario_context=req.scenario_context.strip() or "Transformación urbana y calidad de vida en Antofagasta",
        backend=req.backend,
    )
    return em.model_dump()


@app.post("/api/focus-group")
def post_focus_group(req: FocusGroupRequest) -> dict:
    res = simulate_focus_group_dialogue(
        scenario_context=req.scenario_context.strip() or "Transformación urbana y calidad de vida en Antofagasta",
        actors=req.actors,
        rounds=max(1, min(req.rounds, 3)),
        backend=req.backend,
    )
    return res.model_dump()


@app.post("/api/sync-live")
def post_sync_live() -> dict:
    return sync_live_environment()


@app.get("/api/map-layers")
def get_map_layers() -> dict:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        mz = con.execute(
            """
            SELECT ROUND(centroid_lon, 5) AS lon,
                   ROUND(centroid_lat, 5) AS lat,
                   macrozona,
                   COALESCE(n_per, 0) AS pop,
                   ROUND(COALESCE(c24_precarious_share, 0) * 100, 1) AS precariedad_pct,
                   ROUND(COALESCE(prom_escolaridad18, 11.5), 1) AS escolaridad,
                   ROUND(COALESCE(dist_health_m, 0), 0) AS dist_salud_m,
                   ROUND(COALESCE(dist_school_m, 0), 0) AS dist_escuela_m,
                   ROUND(COALESCE(dist_police_m, 0), 0) AS dist_policia_m,
                   ROUND(COALESCE(dist_park_m, 0), 0) AS dist_parque_m
            FROM geo_manzanas
            WHERE centroid_lon IS NOT NULL AND centroid_lat IS NOT NULL
            """
        ).df().to_dict(orient="records")
        pub_pois = con.execute(
            "SELECT name, domain, subcategory, macrozona, ROUND(lat, 5) AS lat, ROUND(lon, 5) AS lon FROM public_services_pois"
        ).df().to_dict(orient="records")
        parks = con.execute(
            "SELECT name, 'Áreas Verdes' AS domain, category AS subcategory, '' AS macrozona, ROUND(lat, 5) AS lat, ROUND(lon, 5) AS lon FROM geo_urban_pois WHERE category LIKE '%Parque%'"
        ).df().to_dict(orient="records")
    return {"manzanas": mz, "pois": pub_pois + parks}


@app.get("/api/education")
def get_education() -> dict:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        by_mz = con.execute("SELECT * FROM edu_macrozona_summary ORDER BY matricula_total DESC").df().fillna(0).to_dict(orient="records")
        by_dep = con.execute("SELECT * FROM edu_dependencia_summary ORDER BY matricula_total DESC").df().fillna(0).to_dict(orient="records")
        est = con.execute(
            """
            SELECT name, nivel, dependencia, macrozona, matricula_est,
                   simce_lectura, simce_matematica, paes_lectura, paes_m1, paes_promedio,
                   idps_convivencia, tasa_continuidad_sup_pct
            FROM edu_establecimientos
            ORDER BY matricula_est DESC
            LIMIT 80
            """
        ).df().fillna(0).to_dict(orient="records")
    return {"by_macrozona": by_mz, "by_dependencia": by_dep, "establecimientos": est}


@app.get("/api/city-systems")
def get_city_systems() -> dict:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        housing = con.execute("SELECT * FROM ref_housing_camps_macrozona").df().to_dict(orient="records")
        safety = con.execute("SELECT * FROM ref_safety_health_sinim").df().to_dict(orient="records")
        seia = con.execute("SELECT * FROM ref_seia_projects").df().to_dict(orient="records")
        mobility = con.execute("SELECT * FROM ref_mobility_corridors").df().to_dict(orient="records")
    return {
        "housing": housing,
        "safety_sinim": safety,
        "seia_projects": seia,
        "mobility": mobility,
        "backtest": run_backtest_validation(),
    }


@app.post("/api/coupled-scenario")
def post_coupled_scenario(req: CoupledCompareRequest) -> dict:
    if req.scenario_b is not None:
        return compare_coupled_scenarios(req.scenario_a, req.scenario_b)
    return {"scenario_a": run_coupled_scenario(req.scenario_a)}


@app.post("/api/news-projection")
def post_news_projection(req: NewsProjectionRequest) -> dict:
    try:
        dt = date.fromisoformat(req.target_date)
    except ValueError:
        dt = date(2035, 6, 1)
    res = simulate_news_future_projection(
        target_date=dt,
        news_text=req.news_text,
        filters=req.filters,
        backend=req.backend,
    )
    return res.model_dump()
