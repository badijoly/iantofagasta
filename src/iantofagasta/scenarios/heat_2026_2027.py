"""Multi-Year Environmental, Coastal-Marine (Bahía San Jorge) & Heat Adaptation Simulator for IAntofagasta."""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

from iantofagasta.config import DUCKDB_PATH


def run_heat_simulation(
    extra_tmax_anomaly_c: float = 0.0,
    bahia_sst_delta_c: float = 0.0,
    year_start: int = 2026,
    year_end: int = 2027,
    uv_delta: float = 0.0,
    pm10_delta_ugm3: float = 0.0,
    wind_delta_kmh: float = 0.0,
    policy_cooling_centers: bool = False,
    policy_cooling_subsidy_q1_q2: bool = False,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, object]:
    """Simulate multi-year ambient + Bahía San Jorge SST + air/UV environmental stress across Antofagasta."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        agents = con.execute("SELECT * FROM synthetic_agents").df()
        fcst_row = con.execute(
            """
            SELECT tmax_mean, tmax_max, tmin_mean, heatwave_days_3d_p90
            FROM climate_summer_comparison
            WHERE summer_season = '2026-2027'
            """
        ).df()
        bahia_row = con.execute(
            "SELECT AVG(sst_mean_c) AS sst_90d, MAX(sst_max_c) AS sst_latest FROM env_bahia_sanjorge_daily"
        ).df()

    # Secular climate warming trend relative to 2026-2027 midpoint (+0.035 °C/year)
    mid_year = 0.5 * (year_start + year_end)
    secular_years = max(0.0, mid_year - 2026.5)
    secular_warming_c = round(0.035 * secular_years, 2)

    base_tmax = float(fcst_row["tmax_mean"].iloc[0]) + extra_tmax_anomaly_c + secular_warming_c
    peak_tmax = float(fcst_row["tmax_max"].iloc[0]) + extra_tmax_anomaly_c + secular_warming_c
    base_tmin = float(fcst_row["tmin_mean"].iloc[0]) + 0.7 * (extra_tmax_anomaly_c + secular_warming_c)

    # Bahía San Jorge Sea Surface Temperature (SST) effect:
    # Warmer bay reduces nocturnal marine cooling & raises coastal humidity/bochorno,
    # strongest along Borde Costero (weight 1.0), moderate in Planicie (0.65), lower in Sector Alto (0.35).
    bahia_base_sst = float(bahia_row["sst_latest"].iloc[0]) if not bahia_row.empty else 20.34
    eff_bahia_sst = round(bahia_base_sst + bahia_sst_delta_c + 0.7 * secular_warming_c, 2)
    coastal_weight = np.where(
        agents["franja_territorial"] == "Borde Costero",
        1.0,
        np.where(agents["franja_territorial"] == "Planicie Urbana", 0.65, 0.35),
    )
    sst_night_penalty = 0.55 * bahia_sst_delta_c * coastal_weight
    sst_day_apparent_penalty = 0.30 * bahia_sst_delta_c * coastal_weight

    # Wind cooling relief (-0.08°C apparent per +1 km/h coastal breeze)
    wind_relief_c = 0.08 * wind_delta_kmh

    # Effective microclimate temperature per agent
    eff_tmax_mean = base_tmax + agents["uhi_delta_c"] + sst_day_apparent_penalty - wind_relief_c
    eff_tmax_peak = peak_tmax + agents["uhi_delta_c"] + sst_day_apparent_penalty - wind_relief_c
    eff_tmin_mean = base_tmin + 0.65 * agents["uhi_delta_c"] + sst_night_penalty - 0.5 * wind_relief_c

    # Policy levers
    has_ac_eff = agents["has_ac"].copy()
    if policy_cooling_subsidy_q1_q2:
        rng = np.random.default_rng(42)
        eligible = agents["quintil"].isin(["Q1", "Q2"]) & (~has_ac_eff)
        has_ac_eff = has_ac_eff | (eligible & (rng.random(len(agents)) < 0.25))

    cooling_center_boost = 0.22 if policy_cooling_centers else 0.0

    # Combined Environmental & Thermal Stress [0, 1]
    thermal_load = np.clip((eff_tmax_peak - 25.6) / 6.0, 0.0, 1.0)
    night_load = np.clip((eff_tmin_mean - 18.5) / 4.0, 0.0, 1.0)
    uv_penalty = np.clip(uv_delta * 0.04, -0.08, 0.20)
    pm10_penalty = np.clip(pm10_delta_ugm3 * 0.004, -0.05, 0.20) * np.where(
        agents["is_outdoor_worker"] | agents["age_group"].isin(["0-14", "65+"]), 1.25, 0.85
    )

    raw_stress = 0.60 * thermal_load + 0.35 * night_load + uv_penalty + pm10_penalty

    protection = np.where(
        has_ac_eff,
        0.55,
        np.where(agents["has_fan"], 0.22, 0.05),
    ) + cooling_center_boost * agents["cesfam_access_score"]

    unmitigated_stress = np.clip(
        raw_stress * (0.55 + 0.65 * agents["heat_vulnerability_index"]) - protection * 0.45,
        0.0,
        1.0,
    )

    heat_exposed = (eff_tmax_peak >= 27.5) | (eff_tmin_mean >= 20.0)

    adaptation_strategy = np.where(
        has_ac_eff,
        "Climatización Activa (AC)",
        np.where(
            unmitigated_stress < 0.25,
            "Adaptación Conductual + Ventilador",
            np.where(
                policy_cooling_centers & (agents["cesfam_access_score"] >= 0.7),
                "Uso de Refugio Climático / Sombra",
                np.where(
                    unmitigated_stress < 0.45,
                    "Cambio de Horario + Hidratación",
                    "Estrés Térmico Crítico (Brecha de Adaptación)",
                ),
            ),
        ),
    )

    # Compound population growth over secular years (~1.6%/yr)
    pop_growth_mult = (1.016 ** secular_years)
    sim_df = agents.copy()
    sim_df["expansion_factor_proj"] = (sim_df["expansion_factor"] * pop_growth_mult).round(4)
    sim_df["eff_tmax_mean_c"] = eff_tmax_mean.round(2)
    sim_df["eff_tmax_peak_c"] = eff_tmax_peak.round(2)
    sim_df["eff_tmin_mean_c"] = eff_tmin_mean.round(2)
    sim_df["heat_exposed"] = heat_exposed
    sim_df["unmitigated_stress"] = unmitigated_stress.round(3)
    sim_df["adaptation_strategy"] = adaptation_strategy
    sim_df["adaptation_gap"] = adaptation_strategy == "Estrés Térmico Crítico (Brecha de Adaptación)"

    summary_mz = (
        sim_df.groupby("macrozona", as_index=False)
        .agg(
            represented_pop=("expansion_factor_proj", "sum"),
            mean_peak_c=("eff_tmax_peak_c", "mean"),
            heat_exposed_pct=("heat_exposed", lambda s: round(float(s.mean() * 100), 1)),
            mean_stress=("unmitigated_stress", lambda s: round(float(s.mean()), 3)),
            adaptation_gap_pct=("adaptation_gap", lambda s: round(float(s.mean() * 100), 1)),
            ac_effective_pct=("has_ac", lambda s: round(float(s.mean() * 100), 1)),
        )
        .sort_values("adaptation_gap_pct", ascending=False)
        .reset_index(drop=True)
    )
    summary_mz["represented_pop"] = summary_mz["represented_pop"].round(0).astype(int)
    summary_mz["mean_peak_c"] = summary_mz["mean_peak_c"].round(2)

    try:
        with duckdb.connect(str(db_path)) as con:
            con.register("sim_agents_view", sim_df)
            con.execute("CREATE OR REPLACE TABLE sim_heat_2026_2027_agents AS SELECT * FROM sim_agents_view")
            con.register("sim_sum_view", summary_mz)
            con.execute("CREATE OR REPLACE TABLE sim_heat_2026_2027_summary AS SELECT * FROM sim_sum_view")
    except duckdb.IOException:
        pass

    return {
        "year_range": f"{year_start}–{year_end}" if year_start != year_end else str(year_start),
        "base_tmax_c": round(base_tmax, 2),
        "peak_tmax_c": round(peak_tmax, 2),
        "bahia_sst_c": eff_bahia_sst,
        "heat_exposed_pct": round(float(sim_df["heat_exposed"].mean() * 100), 1),
        "adaptation_gap_pct": round(float(sim_df["adaptation_gap"].mean() * 100), 1),
        "strategy_breakdown_pct": (sim_df["adaptation_strategy"].value_counts(normalize=True) * 100)
        .round(1)
        .to_dict(),
        "macrozona_summary": summary_mz.to_dict(orient="records"),
    }


if __name__ == "__main__":
    print("Environmental simulation:", run_heat_simulation())
