"""Ingest official INE Censo 2024 manzana/entidad data for Antofagasta (CUT 2101) from Cerebro/."""

from __future__ import annotations

import zipfile
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

from iantofagasta.config import DUCKDB_PATH, ROOT_DIR

CEREBRO_DIR = ROOT_DIR / "Cerebro"
MANZANA_ZIP = CEREBRO_DIR / "Base_manzana_entidad_CPV24.zip"


def ingest_censo2024_manzanas(
    zip_path: Path = MANZANA_ZIP,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, int | float]:
    """Load Base_manzana_entidad_CPV24.csv for Antofagasta (CUT 2101) and enrich geo_manzanas."""
    if not zip_path.exists():
        raise FileNotFoundError(f"No se encontró {zip_path}")

    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("Base_manzana_entidad_CPV24.csv") as f:
            df = pd.read_csv(f, sep=";", low_memory=False)

    # Filter to Comuna Antofagasta (CUT == 2101)
    df["CUT_NUM"] = pd.to_numeric(df["CUT"], errors="coerce")
    ant = df[df["CUT_NUM"] == 2101].copy()
    ant["MANZENT_STR"] = ant["MANZENT"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)

    # Convert all statistical indicator columns (from n_per onwards) to numeric safely
    # INE uses suppressed markers (e.g. '*') for blocks with < threshold residents
    id_cols = set(ant.columns[:23].tolist()) | {"CUT_NUM", "MANZENT_STR"}
    for col in ant.columns:
        if col not in id_cols:
            ant[col] = pd.to_numeric(
                ant[col].astype(str).str.replace(",", ".", regex=False),
                errors="coerce",
            ).fillna(0.0)

    # Exact Censo 2024 totals for Antofagasta
    total_per_2024 = int(ant["n_per"].sum())
    total_hog_2024 = int(ant["n_hog"].sum())
    total_viv_2024 = int(ant["n_vp"].sum())

    # Update geo_manzanas by joining Censo 2024 block indicators via MANZENT_I == MANZENT_STR
    c24_cols = [
        "MANZENT_STR",
        "n_per",
        "n_hombres",
        "n_mujeres",
        "n_edad_0_5",
        "n_edad_6_13",
        "n_edad_14_17",
        "n_edad_18_24",
        "n_edad_25_44",
        "n_edad_45_59",
        "n_edad_60_mas",
        "prom_edad",
        "n_inmigrantes",
        "n_pueblos_orig",
        "n_discapacidad",
        "prom_escolaridad18",
        "n_ocupado",
        "n_desocupado",
        "n_transporte_auto",
        "n_transporte_publico",
        "n_transporte_camina",
        "n_hog",
        "n_hog_60",
        "n_jefatura_mujer",
        "n_vp",
        "n_viv_hacinadas",
        "n_viv_irrecuperables",
        "n_hog_allegados",
        "n_mat_paredes_precarios",
        "n_mat_techo_zinc",
        "n_mat_techo_precarios",
        "n_fuente_agua_camion",
        "n_fuente_elect_no_tiene",
        "n_internet",
    ]
    c24_sub = ant[c24_cols].drop_duplicates(subset=["MANZENT_STR"]).copy()

    with duckdb.connect(str(db_path)) as con:
        con.register("c24_full_view", ant)
        con.execute("CREATE OR REPLACE TABLE censo2024_manzanas AS SELECT * FROM c24_full_view")

        geo = con.execute("SELECT * FROM geo_manzanas").df()
        # Drop old Censo 2024 columns if re-running
        drop_cols = [c for c in c24_cols if c != "MANZENT_STR" and c in geo.columns]
        if drop_cols:
            geo = geo.drop(columns=drop_cols)

        geo["MANZENT_STR"] = geo["MANZENT_I"].astype(str).str.strip()
        geo = geo.merge(c24_sub, on="MANZENT_STR", how="left")
        for c in c24_cols:
            if c != "MANZENT_STR":
                geo[c] = geo[c].fillna(0.0)

        # Use real Censo 2024 n_per / n_vp where matched, fallback to existing TOTAL_PERS for unmatched geometries
        matched_mask = geo["n_per"] > 0
        geo["TOTAL_PERS"] = np.where(matched_mask, geo["n_per"], geo["TOTAL_PERS"]).astype(int)
        geo["TOTAL_VIVI"] = np.where(geo["n_vp"] > 0, geo["n_vp"], geo["TOTAL_VIVI"]).astype(int)
        geo["density_pers_km2"] = (
            geo["TOTAL_PERS"] / (geo["area_m2"] / 1_000_000.0).clip(lower=1e-6)
        ).round(1)

        # Compute real precarious housing & heat vulnerability ratio per block
        vp_safe = geo["n_vp"].clip(lower=1.0)
        geo["c24_precarious_share"] = np.clip(
            (geo["n_viv_irrecuperables"] + geo["n_mat_paredes_precarios"] + geo["n_mat_techo_precarios"]) / vp_safe,
            0.0,
            1.0,
        ).round(3)
        geo["c24_overcrowding_share"] = np.clip(geo["n_viv_hacinadas"] / vp_safe, 0.0, 1.0).round(3)
        geo["c24_senior_share"] = np.clip(
            geo["n_edad_60_mas"] / geo["n_per"].clip(lower=1.0), 0.0, 1.0
        ).round(3)

        con.register("geo_updated", geo)
        con.execute("CREATE OR REPLACE TABLE geo_manzanas AS SELECT * FROM geo_updated")

        # Update real Censo 2024 demographic marginals directly from Base_manzana_entidad_CPV24
        age_sums = {
            "0-14": float(ant["n_edad_0_5"].sum() + ant["n_edad_6_13"].sum()),
            "15-29": float(ant["n_edad_14_17"].sum() + ant["n_edad_18_24"].sum() + 0.25 * ant["n_edad_25_44"].sum()),
            "30-44": float(0.75 * ant["n_edad_25_44"].sum()),
            "45-64": float(ant["n_edad_45_59"].sum() + 0.25 * ant["n_edad_60_mas"].sum()),
            "65+": float(0.75 * ant["n_edad_60_mas"].sum()),
        }
        tot_age = sum(age_sums.values())
        age_df = con.execute("SELECT * FROM ref_demographics_age").df()
        age_df["share"] = age_df["age_group"].map({k: round(v / tot_age, 4) for k, v in age_sums.items()})
        con.register("age_c24", age_df)
        con.execute("CREATE OR REPLACE TABLE ref_demographics_age AS SELECT * FROM age_c24")

        h_sum = float(ant["n_hombres"].sum())
        m_sum = float(ant["n_mujeres"].sum())
        tot_sex = max(h_sum + m_sum, 1.0)
        sex_df = pd.DataFrame(
            [
                {"sex": "Mujer", "share": round(m_sum / tot_sex, 4)},
                {"sex": "Hombre", "share": round(h_sum / tot_sex, 4)},
            ]
        )
        con.register("sex_c24", sex_df)
        con.execute("CREATE OR REPLACE TABLE ref_demographics_sex AS SELECT * FROM sex_c24")

    return {
        "c24_rows_antofagasta": int(len(ant)),
        "c24_matched_geo_blocks": int(matched_mask.sum()),
        "c24_total_personas": total_per_2024,
        "c24_total_hogares": total_hog_2024,
        "c24_total_viviendas": total_viv_2024,
        "c24_inmigrantes": int(ant["n_inmigrantes"].sum()),
        "c24_viv_hacinadas": int(ant["n_viv_hacinadas"].sum()),
        "c24_viv_irrecuperables": int(ant["n_viv_irrecuperables"].sum()),
    }


if __name__ == "__main__":
    print("Censo 2024 real ingestion:", ingest_censo2024_manzanas())
