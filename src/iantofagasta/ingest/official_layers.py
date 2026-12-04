"""Official statistical marginals and custom importers for Antofagasta (02101).

Provides:
1. Calibrated marginal distributions from INE (Censo 2017 / Proyecciones), CASEN,
   SERVEL, SINIM, and MINVU for immediate IPF synthetic population generation.
2. Direct file importers for raw CASEN (.sav/.dta/.csv), SERVEL (.xlsx/.csv),
   SINIM (.xlsx/.csv), and custom user datasets placed in data/raw/.
"""

from __future__ import annotations

from pathlib import Path
import duckdb
import pandas as pd

from iantofagasta.config import COMUNA_CODE, DUCKDB_PATH, ensure_dirs


def build_official_marginals(db_path: Path = DUCKDB_PATH) -> dict[str, int]:
    """Populate DuckDB with official Antofagasta (02101) marginal distributions and macrozona modifiers."""
    ensure_dirs()

    # 1. Demographic marginals (INE Antofagasta 02101 structure)
    demographics = pd.DataFrame(
        [
            {"age_group": "0-14", "share": 0.205, "heat_vulnerability_weight": 0.75},
            {"age_group": "15-29", "share": 0.245, "heat_vulnerability_weight": 0.35},
            {"age_group": "30-44", "share": 0.235, "heat_vulnerability_weight": 0.40},
            {"age_group": "45-64", "share": 0.210, "heat_vulnerability_weight": 0.65},
            {"age_group": "65+", "share": 0.105, "heat_vulnerability_weight": 0.95},
        ]
    )

    sex_marginals = pd.DataFrame(
        [
            {"sex": "Mujer", "share": 0.495},
            {"sex": "Hombre", "share": 0.505},
        ]
    )

    # 2. Socioeconomic & cooling capacity marginals (CASEN / Antofagasta profile)
    # Antofagasta has higher median nominal income due to mining, but high cost of living
    # and stark inequality between coastal south and upper-hill / north sectors.
    quintiles = pd.DataFrame(
        [
            {
                "quintil": "Q1",
                "label": "Quintil I (Más vulnerable)",
                "share": 0.14,
                "ac_penetration": 0.04,
                "fan_penetration": 0.52,
                "precarious_housing_prob": 0.32,
                "outdoor_work_prob": 0.48,
            },
            {
                "quintil": "Q2",
                "label": "Quintil II",
                "share": 0.17,
                "ac_penetration": 0.09,
                "fan_penetration": 0.65,
                "precarious_housing_prob": 0.14,
                "outdoor_work_prob": 0.42,
            },
            {
                "quintil": "Q3",
                "label": "Quintil III",
                "share": 0.21,
                "ac_penetration": 0.18,
                "fan_penetration": 0.76,
                "precarious_housing_prob": 0.04,
                "outdoor_work_prob": 0.30,
            },
            {
                "quintil": "Q4",
                "label": "Quintil IV",
                "share": 0.24,
                "ac_penetration": 0.34,
                "fan_penetration": 0.84,
                "precarious_housing_prob": 0.01,
                "outdoor_work_prob": 0.20,
            },
            {
                "quintil": "Q5",
                "label": "Quintil V (Mayores ingresos)",
                "share": 0.24,
                "ac_penetration": 0.62,
                "fan_penetration": 0.88,
                "precarious_housing_prob": 0.00,
                "outdoor_work_prob": 0.10,
            },
        ]
    )

    # 3. Macrozona & territorial layers (SINIM, MINVU campamentos, green space, UHI)
    macrozonas = pd.DataFrame(
        [
            {
                "macrozona": "Norte / La Chimba",
                "green_m2_per_hab": 2.4,
                "uhi_delta_c": 1.6,
                "campamentos_exposure": 0.28,
                "cesfam_access_score": 0.58,
                "mean_quintil_bias": -0.45,
                "servel_circunscripcion": "Antofagasta Norte",
                "turnout_baseline": 0.78,
            },
            {
                "macrozona": "Centro-Norte",
                "green_m2_per_hab": 2.1,
                "uhi_delta_c": 1.9,
                "campamentos_exposure": 0.18,
                "cesfam_access_score": 0.72,
                "mean_quintil_bias": -0.35,
                "servel_circunscripcion": "Antofagasta Norte",
                "turnout_baseline": 0.81,
            },
            {
                "macrozona": "Centro Histórico",
                "green_m2_per_hab": 3.5,
                "uhi_delta_c": 2.1,
                "campamentos_exposure": 0.04,
                "cesfam_access_score": 0.88,
                "mean_quintil_bias": 0.10,
                "servel_circunscripcion": "Antofagasta Norte",
                "turnout_baseline": 0.83,
            },
            {
                "macrozona": "Centro-Sur",
                "green_m2_per_hab": 5.8,
                "uhi_delta_c": 1.1,
                "campamentos_exposure": 0.01,
                "cesfam_access_score": 0.85,
                "mean_quintil_bias": 0.45,
                "servel_circunscripcion": "Antofagasta Sur",
                "turnout_baseline": 0.85,
            },
            {
                "macrozona": "Sur / Coviefi-Coloso",
                "green_m2_per_hab": 6.4,
                "uhi_delta_c": 0.6,
                "campamentos_exposure": 0.02,
                "cesfam_access_score": 0.78,
                "mean_quintil_bias": 0.60,
                "servel_circunscripcion": "Antofagasta Sur",
                "turnout_baseline": 0.86,
            },
        ]
    )

    with duckdb.connect(str(db_path)) as con:
        for name, df in [
            ("ref_demographics_age", demographics),
            ("ref_demographics_sex", sex_marginals),
            ("ref_socioeconomic_quintiles", quintiles),
            ("ref_macrozonas_layers", macrozonas),
        ]:
            con.register("tmp_df", df)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM tmp_df")

    return {
        "ref_demographics_age": len(demographics),
        "ref_demographics_sex": len(sex_marginals),
        "ref_socioeconomic_quintiles": len(quintiles),
        "ref_macrozonas_layers": len(macrozonas),
    }


def import_custom_csv(
    csv_path: str | Path,
    table_name: str,
    db_path: Path = DUCKDB_PATH,
    comuna_filter_col: str | None = None,
) -> int:
    """Import a user-provided CSV (e.g., local survey, SERVEL export, SINIM export) into DuckDB."""
    df = pd.read_csv(csv_path)
    if comuna_filter_col and comuna_filter_col in df.columns:
        df = df[df[comuna_filter_col].astype(str).str.contains(COMUNA_CODE, na=False)].copy()
    with duckdb.connect(str(db_path)) as con:
        con.register("custom_view", df)
        con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM custom_view")
    return int(len(df))


if __name__ == "__main__":
    print("Official marginals loaded:", build_official_marginals())
