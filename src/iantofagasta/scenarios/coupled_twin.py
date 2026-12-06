"""Coupled System Dynamics Scenario Engine, A/B Comparator, and Historical Backtesting
for IAntofagasta Digital Twin (2026-2050).
"""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
from pydantic import BaseModel, Field

from iantofagasta.config import DUCKDB_PATH


class CoupledScenarioParams(BaseModel):
    label: str = "Escenario Personalizado"
    target_year: int = 2035
    territorial_focus: str = "Todas"
    # Economy & Mining
    copper_lithium_cycle_pct: float = 5.0       # -20 to +30
    mining_automation_pct: float = 15.0         # 0 to 50
    rent_inflation_pct: float = 4.5             # 0 to 15
    # Urban, Housing & Mobility
    social_housing_units_yr: int = 900          # 0 to 3000
    public_transit_improvement: float = 0.45    # 0 to 1
    green_areas_m2_gain: float = 1.2            # 0 to 4
    # Water, Energy & Environment
    desalination_urban_share_pct: float = 82.0  # 40 to 100
    utility_subsidy_q1_q2: bool = True
    pm10_reduction_pct: float = 15.0            # 0 to 50
    tmax_anomaly_c: float = 1.1                 # 0 to 3.5
    # Education, Health & Safety
    edu_investment_boost: float = 0.40          # 0 to 1
    cesfam_capacity_boost: float = 0.35         # 0 to 1
    public_safety_lighting_boost: float = 0.45  # 0 to 1
    participatory_budget_pct: float = 5.0       # 0 to 15


def run_coupled_scenario(
    params: CoupledScenarioParams,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, object]:
    """Simulate coupled cross-domain impacts across wellbeing, democracy, education, health, electoral, and Living City."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        edu_mz = con.execute("SELECT * FROM edu_macrozona_summary").df()
        hou_mz = con.execute("SELECT * FROM ref_housing_camps_macrozona").df()
        saf_mz = con.execute("SELECT * FROM ref_safety_health_sinim").df()
        aq_row = con.execute("SELECT pm10_mean FROM env_air_quality_daily ORDER BY date DESC LIMIT 1").df()

    base_pm10 = float(aq_row["pm10_mean"].iloc[0]) if not aq_row.empty else 24.0
    years_ahead = max(0, params.target_year - 2026)

    # Secular climate & economic forces
    climate_drag = 0.035 * years_ahead + params.tmax_anomaly_c * 0.45
    mining_fiscal_boost = params.copper_lithium_cycle_pct / 25.0  # [-0.8, +1.2]
    automation_labor_shock = (params.mining_automation_pct / 50.0) * (1.0 - params.edu_investment_boost * 0.55)
    housing_relief = min(1.0, params.social_housing_units_yr / 2000.0)
    rent_pressure = params.rent_inflation_pct / 12.0
    subsidy_bonus = 0.35 if params.utility_subsidy_q1_q2 else 0.0
    water_security = min(99.0, 52.0 + params.desalination_urban_share_pct * 0.46)

    # 1. Wellbeing & Poverty
    happiness_10 = float(
        np.clip(
            6.8
            + 0.45 * mining_fiscal_boost
            + 0.40 * params.public_transit_improvement
            + 0.30 * (params.green_areas_m2_gain / 4.0)
            + 0.35 * housing_relief
            + subsidy_bonus
            - 0.65 * rent_pressure
            - 0.45 * automation_labor_shock
            - 0.25 * climate_drag,
            3.5,
            9.2,
        )
    )
    qol_10 = float(
        np.clip(
            6.9
            + 0.50 * params.cesfam_capacity_boost
            + 0.45 * params.public_safety_lighting_boost
            + 0.35 * params.edu_investment_boost
            + 0.30 * (params.pm10_reduction_pct / 50.0)
            - 0.40 * rent_pressure
            - 0.20 * climate_drag,
            3.5,
            9.3,
        )
    )
    poverty_multidim_pct = float(
        np.clip(
            15.4
            - 2.6 * housing_relief
            - 1.8 * params.edu_investment_boost
            - 1.4 * subsidy_bonus
            - 1.2 * max(0.0, mining_fiscal_boost)
            + 2.4 * rent_pressure
            + 2.1 * automation_labor_shock,
            6.0,
            29.0,
        )
    )

    # 2. Democracy & Civic Health
    safety_perception_pct = float(
        np.clip(
            36.2 + 28.0 * params.public_safety_lighting_boost + 8.0 * housing_relief - 9.0 * automation_labor_shock,
            20.0,
            85.0,
        )
    )
    institutional_trust_pct = float(
        np.clip(
            44.8
            + 18.0 * (params.participatory_budget_pct / 15.0)
            + 10.0 * params.cesfam_capacity_boost
            + 8.0 * params.public_safety_lighting_boost
            - 12.0 * rent_pressure,
            20.0,
            82.0,
        )
    )
    civic_cohesion_pct = float(
        np.clip(
            58.6 + 14.0 * (params.participatory_budget_pct / 15.0) + 8.0 * (params.green_areas_m2_gain / 4.0) - 6.0 * rent_pressure,
            30.0,
            88.0,
        )
    )
    democracy_index = float(
        np.clip(
            0.30 * safety_perception_pct + 0.30 * institutional_trust_pct + 0.20 * civic_cohesion_pct + 0.20 * (happiness_10 * 10.0),
            30.0,
            90.0,
        )
    )

    # 3. Education Projection (SIMCE & PAES)
    base_simce_l = float(edu_mz["simce_lectura_prom"].mean())
    base_simce_m = float(edu_mz["simce_matematica_prom"].mean())
    base_paes = float(edu_mz["paes_promedio"].mean())

    edu_gain = params.edu_investment_boost * 18.0 + housing_relief * 5.0 - rent_pressure * 4.0
    simce_lect_proj = round(base_simce_l + edu_gain, 1)
    simce_mat_proj = round(base_simce_m + edu_gain * 1.1, 1)
    paes_proj = round(base_paes + edu_gain * 2.6, 1)
    gap_q1_q5_paes = round(max(65.0, 185.0 - params.edu_investment_boost * 68.0 - housing_relief * 22.0), 1)

    # 4. Health & Environment
    proj_pm10 = round(max(8.0, base_pm10 * (1.0 - params.pm10_reduction_pct / 100.0)), 1)
    proj_tmax = round(25.4 + 0.035 * years_ahead + params.tmax_anomaly_c, 2)
    base_urg = float(saf_mz["urgencias_resp_10k"].mean())
    urgencias_proj = round(
        max(55.0, base_urg * (1.0 - params.pm10_reduction_pct / 130.0 - params.cesfam_capacity_boost * 0.18 + params.tmax_anomaly_c * 0.06)),
        1,
    )

    # 5. Electoral Response
    approval_pct = round(
        float(np.clip(48.0 + (happiness_10 - 6.5) * 14.0 + (democracy_index - 60.0) * 0.45, 22.0, 86.0)),
        1,
    )
    rejection_pct = round(100.0 - approval_pct, 1)
    turnout_pct = round(float(np.clip(82.4 + (params.participatory_budget_pct / 15.0) * 5.0 - 2.0 * rent_pressure, 68.0, 92.0)), 1)

    # 6. Living City Swarm Weights
    feliz_w = float(np.clip(happiness_10 / 10.0, 0.35, 0.85))
    estres_w = float(np.clip((10.0 - qol_10) / 22.0 + rent_pressure * 0.06, 0.04, 0.25))
    demanda_w = float(np.clip((100.0 - institutional_trust_pct) / 280.0, 0.05, 0.28))
    civica_w = max(0.05, 1.0 - feliz_w - estres_w - demanda_w)
    total_w = feliz_w + civica_w + demanda_w + estres_w
    mood_weights = {
        "feliz": round(feliz_w / total_w, 3),
        "civica": round(civica_w / total_w, 3),
        "demanda": round(demanda_w / total_w, 3),
        "estres": round(estres_w / total_w, 3),
        "speed_factor": round(float(np.clip(1.0 + 0.25 * (1.0 - params.public_transit_improvement), 0.75, 1.35)), 2),
    }

    # 7. Macrozona Breakdown
    merged = edu_mz.merge(hou_mz, on="macrozona").merge(saf_mz, on="macrozona")
    by_mz = []
    for _, r in merged.iterrows():
        mz = r["macrozona"]
        focus_mult = 1.25 if (params.territorial_focus == "Todas" or params.territorial_focus == mz) else 0.70
        mz_qol = round(float(np.clip(qol_10 + (r["simce_lectura_prom"] - base_simce_l) * 0.02 + (focus_mult - 1.0) * 0.4, 3.0, 9.6)), 2)
        mz_paes = round(float(r["paes_promedio"] + edu_gain * 2.6 * focus_mult), 1)
        mz_safety = round(float(np.clip(100.0 - r["percepcion_inseguridad_pct"] + 26.0 * params.public_safety_lighting_boost * focus_mult, 18.0, 88.0)), 1)
        by_mz.append(
            {
                "macrozona": mz,
                "qol_10": mz_qol,
                "paes_proj": mz_paes,
                "safety_pct": mz_safety,
                "campamentos_est": int(r["campamentos_est"]),
                "arriendo_clp": int(r["arriendo_prom_clp"] * (1.0 + 0.02 * years_ahead * rent_pressure)),
            }
        )

    return {
        "label": params.label,
        "target_year": params.target_year,
        "territorial_focus": params.territorial_focus,
        "kpis": {
            "happiness_10": round(happiness_10, 2),
            "qol_10": round(qol_10, 2),
            "poverty_multidim_pct": round(poverty_multidim_pct, 1),
            "democracy_index": round(democracy_index, 1),
            "safety_perception_pct": round(safety_perception_pct, 1),
            "institutional_trust_pct": round(institutional_trust_pct, 1),
            "simce_lectura_proj": simce_lect_proj,
            "simce_matematica_proj": simce_mat_proj,
            "paes_promedio_proj": paes_proj,
            "gap_q1_q5_paes": gap_q1_q5_paes,
            "pm10_ugm3": proj_pm10,
            "tmax_summer_c": proj_tmax,
            "urgencias_resp_10k": urgencias_proj,
            "water_security_pct": round(water_security, 1),
            "approval_pct": approval_pct,
            "rejection_pct": rejection_pct,
            "turnout_pct": turnout_pct,
        },
        "mood_weights": mood_weights,
        "by_macrozona": by_mz,
    }


def compare_coupled_scenarios(
    scenario_a: CoupledScenarioParams,
    scenario_b: CoupledScenarioParams,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, object]:
    """Compare Scenario A (baseline/tendencial) vs Scenario B (intervention) side-by-side."""
    res_a = run_coupled_scenario(scenario_a, db_path=db_path)
    res_b = run_coupled_scenario(scenario_b, db_path=db_path)
    deltas = {
        k: round(float(res_b["kpis"][k]) - float(res_a["kpis"][k]), 2)
        for k in res_a["kpis"]
    }
    return {"scenario_a": res_a, "scenario_b": res_b, "deltas": deltas}


def run_backtest_validation(db_path: Path = DUCKDB_PATH) -> dict[str, object]:
    """Historical backtesting: Censo 2017->2024 population trajectory & ERA5 summer climate."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        pop_bt = con.execute(
            """
            SELECT macrozona,
                   SUM(TOTAL_PERS_2017) AS pop_2017,
                   SUM(TOTAL_PERS) AS pop_2024,
                   ROUND((SUM(TOTAL_PERS) - SUM(TOTAL_PERS_2017)) * 100.0 / NULLIF(SUM(TOTAL_PERS_2017), 0), 1) AS crecimiento_real_pct
            FROM geo_manzanas
            GROUP BY macrozona
            ORDER BY pop_2024 DESC
            """
        ).df().to_dict(orient="records")

        clim_bt = con.execute(
            """
            SELECT summer_season, ROUND(tmax_mean, 2) AS tmax_mean, ROUND(tmin_mean, 2) AS tmin_mean
            FROM climate_summer_comparison
            WHERE summer_season != '2026-2027'
            ORDER BY summer_season DESC
            LIMIT 8
            """
        ).df().to_dict(orient="records")

    return {"population_2017_2024": pop_bt, "climate_era5_recent": clim_bt}
