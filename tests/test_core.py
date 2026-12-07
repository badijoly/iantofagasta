"""Core verification tests for IAntofagasta Digital Twin."""

from __future__ import annotations

from datetime import date
import duckdb
from iantofagasta.agents.focus_group import run_synthetic_focus_group
from iantofagasta.agents.llm_router import generate_empathy_map
from iantofagasta.config import DUCKDB_PATH
from iantofagasta.models.daily_pulse import compute_daily_pulse
from iantofagasta.scenarios.custom_scenario import run_custom_scenario
from iantofagasta.scenarios.electoral_and_policy import simulate_policy_and_electoral_response
from iantofagasta.scenarios.feedforward import STRATEGIC_FRAMEWORKS, run_feedforward_analysis
from iantofagasta.scenarios.futures_chat import run_futures_chat
from iantofagasta.scenarios.heat_2026_2027 import run_heat_simulation


def test_duckdb_tables_populated() -> None:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        expected = {
            "geo_manzanas",
            "geo_zonas",
            "climate_historical_daily",
            "climate_forecast_daily",
            "climate_summer_comparison",
            "ref_demographics_age",
            "ref_demographics_sex",
            "ref_socioeconomic_quintiles",
            "ref_macrozonas_layers",
            "synthetic_agents",
            "geo_urban_pois",
            "censo2024_manzanas",
            "censo2024_personas",
            "censo2024_hogares",
            "censo2024_viviendas",
            "censo2024_behavior_summary",
            "env_air_quality_daily",
            "env_bahia_sanjorge_daily",
            "geo_behavior_pois",
            "ref_poverty_multidimensional",
            "ref_wellbeing_indicators",
            "ref_democracy_civic_health",
        }
        assert expected.issubset(tables)

        n_manzanas = con.execute("SELECT COUNT(*), COUNT(DISTINCT MANZENT_I) FROM geo_manzanas").fetchone()
        assert n_manzanas[0] == n_manzanas[1] == 3184

        c24_pop = con.execute("SELECT SUM(n_per) FROM censo2024_manzanas").fetchone()[0]
        assert int(c24_pop) == 401096

        pop_sum = con.execute("SELECT SUM(expansion_factor) FROM synthetic_agents").fetchone()[0]
        assert pop_sum >= 380000


def test_heat_simulation_and_policy_impact() -> None:
    baseline = run_heat_simulation(policy_cooling_centers=False, policy_cooling_subsidy_q1_q2=False)
    with_policy = run_heat_simulation(policy_cooling_centers=True, policy_cooling_subsidy_q1_q2=True)

    assert baseline["adaptation_gap_pct"] > with_policy["adaptation_gap_pct"]
    assert baseline["base_tmax_c"] > 24.0


def test_empathy_map_offline_fallback() -> None:
    em = generate_empathy_map(
        {
            "macrozona": "Centro-Norte",
            "quintil": "Q1",
            "housing_type": "Ligera / Campamento",
            "ac_pct": 4.0,
            "mean_heat_vuln": 0.55,
        },
        backend="offline",
    )
    assert len(em.thinks_and_feels) >= 2
    assert len(em.pains) >= 2
    assert em.policy_reaction


def test_electoral_policy_and_focus_group() -> None:
    res = simulate_policy_and_electoral_response(health_safety_gain=0.8, household_cost_impact=0.1)
    assert res["adult_approval_pct"] > res["adult_rejection_pct"]
    assert len(res["by_circunscripcion"]) == 2

    fg = run_synthetic_focus_group(backend="offline")
    assert len(fg) == 5


def test_custom_scenario_simulator() -> None:
    rep = run_custom_scenario(
        topic="Electrocorredor Av. Pedro Aguirre Cerda",
        problem_statement="Congestión vial y alza de costo de traslado en sector norte",
        time_horizon="Mediano plazo (2027–2029)",
        backend="offline",
    )
    assert rep.overall_support_pct + rep.overall_concern_pct <= 105.0
    assert len(rep.macrozona_breakdown) == 5
    assert len(rep.key_risks) >= 2


def test_futures_chat_multicriteria() -> None:
    ans = run_futures_chat(
        situation="Impacto de automatización minera y reconversión laboral en Antofagasta",
        conditions="",
        target_date=date(2030, 6, 1),
        filters={"employment_formality": ["Dependiente Formal", "Independiente / Cuenta Propia"]},
        backend="offline",
    )
    assert ans.subgroup_pop > 0
    assert ans.years_ahead > 3.0
    assert ans.behavioral_science_lens and ans.futures_projection


def test_bahia_sanjorge_and_multiyear_env() -> None:
    res_2035 = run_heat_simulation(
        year_start=2034,
        year_end=2035,
        bahia_sst_delta_c=1.5,
        pm10_delta_ugm3=15.0,
    )
    assert res_2035["year_range"] == "2034–2035"
    assert res_2035["bahia_sst_c"] > 21.0


def test_daily_pulse_and_wellbeing() -> None:
    pulse = compute_daily_pulse()
    assert pulse["pop_today"] >= 401_096
    assert pulse["births_today"] > pulse["deaths_today"]
    assert pulse["companies_created_today"] > 0
    assert 0 < pulse["happiness_10"] <= 10.0


def test_feedforward_strategic_analysis() -> None:
    rep = run_feedforward_analysis(
        selected_strategies=list(STRATEGIC_FRAMEWORKS.keys()),
        custom_topics="Hidrógeno verde y puertos",
        target_date=date(2040, 1, 1),
        backend="offline",
    )
    assert rep.subgroup_pop > 0
    assert len(rep.strategy_scores) == 5
    assert len(rep.feedforward_actions) >= 2


def test_fastapi_web_endpoints() -> None:
    import sys
    from pathlib import Path

    root_dir = str(Path(__file__).resolve().parents[1])
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)

    from fastapi.testclient import TestClient
    from web.server import app

    client = TestClient(app)

    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "IAntofagasta" in r_home.text

    r_ov = client.get("/api/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert ov["pulse"]["pop_today"] >= 401_096
    assert "democracy_health" in ov
    assert "strategic_frameworks" in ov

    r_blocks = client.get("/api/city-blocks")
    assert r_blocks.status_code == 200
    blocks_data = r_blocks.json()
    assert len(blocks_data["blocks"]) > 2000
    assert len(blocks_data["landmarks"]) >= 4

    r_ff = client.post(
        "/api/feedforward",
        json={
            "selected_strategies": ["ERD Antofagasta", "ECLP 2050"],
            "custom_topics": "Corredor Bioceánico",
            "target_date": "2035-06-01",
            "filters": {},
            "backend": "offline",
        },
    )
    assert r_ff.status_code == 200
    ff = r_ff.json()
    assert ff["subgroup_pop"] > 0
    assert len(ff["strategy_scores"]) == 2

    r_em = client.post(
        "/api/empathy",
        json={
            "macrozonas": ["Todas"],
            "quintiles": ["Todos"],
            "scenario_context": "Alza del transporte público y teletrabajo en 2030",
            "backend": "offline",
        },
    )
    assert r_em.status_code == 200
    em = r_em.json()
    assert "Todas las macrozonas" in em["macrozona"]
    assert "Todos los quintiles" in em["quintil"]
    assert "transporte" in em["policy_reaction"].lower() or "alza" in em["policy_reaction"].lower()
    assert "el niño" not in em["policy_reaction"].lower()

    r_fg = client.post(
        "/api/focus-group",
        json={
            "scenario_context": "Alza del transporte público en Antofagasta 2030",
            "actors": [
                {"name": "Dirigenta Norte", "macrozona": "Norte", "quintil": "Q1", "role_note": "Junta de vecinos"},
                {"name": "Comerciante Centro", "macrozona": "Centro-Norte", "quintil": "Q3", "role_note": "Pyme"},
            ],
            "rounds": 2,
            "backend": "offline",
        },
    )
    assert r_fg.status_code == 200
    fg = r_fg.json()
    assert len(fg["dialogue"]) == 4
    assert fg["systematization"]["executive_summary"]
    assert len(fg["systematization"]["consensus_points"]) >= 2

    r_map = client.get("/api/map-layers")
    assert r_map.status_code == 200
    mdata = r_map.json()
    assert len(mdata["manzanas"]) > 2500
    assert len(mdata["pois"]) >= 100

    r_edu = client.get("/api/education")
    assert r_edu.status_code == 200
    edu = r_edu.json()
    assert len(edu["by_macrozona"]) == 5
    assert len(edu["by_dependencia"]) >= 3
    assert len(edu["establecimientos"]) > 20

    r_sys = client.get("/api/city-systems")
    assert r_sys.status_code == 200
    sys_data = r_sys.json()
    assert len(sys_data["housing"]) == 5
    assert len(sys_data["seia_projects"]) >= 5
    assert len(sys_data["backtest"]["population_2017_2024"]) == 5

    r_cpl = client.post(
        "/api/coupled-scenario",
        json={
            "scenario_a": {"label": "Base", "target_year": 2035},
            "scenario_b": {"label": "Intervención", "target_year": 2035, "edu_investment_boost": 0.9, "social_housing_units_yr": 2000},
        },
    )
    assert r_cpl.status_code == 200
    cpl = r_cpl.json()
    assert cpl["deltas"]["paes_promedio_proj"] > 0
    assert "mood_weights" in cpl["scenario_b"]

    r_nf = client.post(
        "/api/news-projection",
        json={
            "target_date": "2034-08-15",
            "news_text": "Se aprueba nueva planta desaladora y electrocorredor en sector norte de Antofagasta.",
            "filters": {"macrozona": ["Norte / La Chimba"], "quintil": ["Q1"]},
            "backend": "offline",
        },
    )
    assert r_nf.status_code == 200
    nf = r_nf.json()
    assert nf["target_date"] == "2034-08-15"
    assert nf["projected_city_pop"] > 450_000
    assert len(nf["focus_group"]) >= 4
    assert len(nf["osterwalder_empathy_maps"]) == 3
    assert nf["discourse_analysis"]["opinion_synthesis"]
    assert nf["rrss_video_script"].startswith("¿")
    assert "gemelo digital de Antofagasta" in nf["rrss_video_script"]
    assert "las mayores oportunidades" in nf["rrss_video_script"]
    assert "los mayores desafíos" in nf["rrss_video_script"]
    assert "[" not in nf["rrss_video_script"] and "]" not in nf["rrss_video_script"]
    bo = nf["behavioral_observatory"]
    assert bo is not None
    assert len(bo["indicators"]) == 5
    assert len(bo["say_do_gaps"]) >= 2
    assert len(bo["ethnographic_log"]) == 3
