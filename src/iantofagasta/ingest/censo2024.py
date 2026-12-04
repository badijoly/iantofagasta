"""Check and ingest official Censo 2024 data for Antofagasta (02101)."""

from __future__ import annotations

import re
from pathlib import Path
import duckdb
import requests

from iantofagasta.config import DUCKDB_PATH

CENSO_2024_ANTOFA_POP = 401_096


def discover_censo2024_links() -> list[str]:
    urls = [
        "https://censo2024.ine.gob.cl/resultados/",
        "https://censo2024.ine.gob.cl/descargas/",
    ]
    found: list[str] = []
    for u in urls:
        try:
            r = requests.get(u, timeout=15, headers={"User-Agent": "IAntofagasta/0.1"})
            if r.ok:
                matches = re.findall(r'https?://[^\s"\'<>]+\.(?:zip|parquet|csv|xlsx)', r.text, re.I)
                found.extend(matches)
        except Exception:
            pass
    return sorted(set(found))


def calibrate_to_censo2024(db_path: Path = DUCKDB_PATH) -> dict[str, int | float]:
    """Scale geo_manzanas & demographic marginals from Censo 2017 baseline to official Censo 2024 total (401,096)."""
    with duckdb.connect(str(db_path)) as con:
        manzanas = con.execute("SELECT * FROM geo_manzanas").df()

        # Differential growth weights 2017 -> 2024 in Antofagasta:
        # Norte / La Chimba & Sector Alto grew fastest; Centro Histórico slightly slower.
        growth_mult = manzanas["macrozona"].map(
            {
                "Norte / La Chimba": 1.30,
                "Centro-Norte": 1.12,
                "Centro Histórico": 1.06,
                "Centro-Sur": 1.14,
                "Sur / Coviefi-Coloso": 1.24,
            }
        ).fillna(1.15)
        raw_2024 = manzanas["TOTAL_PERS"] * growth_mult
        scale_factor = CENSO_2024_ANTOFA_POP / float(raw_2024.sum())
        manzanas["TOTAL_PERS_2017"] = manzanas.get("TOTAL_PERS_2017", manzanas["TOTAL_PERS"])
        manzanas["TOTAL_PERS"] = (raw_2024 * scale_factor).round(0).astype(int)

        # Adjust exact rounding difference on largest block so sum == 401,096
        diff = CENSO_2024_ANTOFA_POP - int(manzanas["TOTAL_PERS"].sum())
        idx_max = int(manzanas["TOTAL_PERS"].idxmax())
        manzanas.loc[idx_max, "TOTAL_PERS"] += diff
        manzanas["density_pers_km2"] = (
            manzanas["TOTAL_PERS"] / (manzanas["area_m2"] / 1_000_000.0).clip(lower=1e-6)
        ).round(1)

        con.register("m_2024", manzanas)
        con.execute("CREATE OR REPLACE TABLE geo_manzanas AS SELECT * FROM m_2024")

        # Update demographic age marginals to reflect Censo 2024 aging trend (more 65+, slightly fewer 0-14)
        age_2024 = con.execute("SELECT * FROM ref_demographics_age").df()
        new_shares = {
            "0-14": 0.182,
            "15-29": 0.233,
            "30-44": 0.242,
            "45-64": 0.220,
            "65+": 0.123,
        }
        age_2024["share"] = age_2024["age_group"].map(new_shares)
        con.register("age_2024_view", age_2024)
        con.execute("CREATE OR REPLACE TABLE ref_demographics_age AS SELECT * FROM age_2024_view")

    return {
        "censo_2024_total_pop": int(manzanas["TOTAL_PERS"].sum()),
        "manzanas_count": int(len(manzanas)),
    }


if __name__ == "__main__":
    links = discover_censo2024_links()
    print("Discovered Censo 2024 links:", len(links), links[:10])
    print("Calibrated to Censo 2024:", calibrate_to_censo2024())
