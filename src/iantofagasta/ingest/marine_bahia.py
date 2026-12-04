"""Ingest Bahía San Jorge (Antofagasta) Sea Surface Temperature (SST) & wave height via Open-Meteo Marine API."""

from __future__ import annotations

from pathlib import Path
import duckdb
import pandas as pd
import requests

from iantofagasta.config import DUCKDB_PATH, RAW_DIR, ensure_dirs

MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
BAHIA_LAT = -23.65
BAHIA_LON = -70.48


def ingest_bahia_sanjorge(db_path: Path = DUCKDB_PATH, force: bool = False) -> dict[str, float | int]:
    """Fetch 90-day historical + 5-day forecast SST & wave height for Bahía San Jorge."""
    ensure_dirs()
    cache_path = RAW_DIR / "climate" / "bahia_sanjorge_marine.parquet"
    if cache_path.exists() and not force:
        df_h = pd.read_parquet(cache_path)
    else:
        params = {
            "latitude": BAHIA_LAT,
            "longitude": BAHIA_LON,
            "hourly": "sea_surface_temperature,wave_height",
            "past_days": 90,
            "forecast_days": 5,
            "timezone": "America/Santiago",
        }
        resp = requests.get(MARINE_URL, params=params, timeout=45)
        resp.raise_for_status()
        df_h = pd.DataFrame(resp.json()["hourly"])
        df_h["datetime"] = pd.to_datetime(df_h["time"])
        df_h["date"] = df_h["datetime"].dt.date
        df_h.to_parquet(cache_path, index=False)

    df_d = (
        df_h.groupby("date", as_index=False)
        .agg(
            sst_mean_c=("sea_surface_temperature", "mean"),
            sst_max_c=("sea_surface_temperature", "max"),
            wave_height_mean_m=("wave_height", "mean"),
        )
        .round(2)
    )

    with duckdb.connect(str(db_path)) as con:
        con.register("bahia_d", df_d)
        con.execute("CREATE OR REPLACE TABLE env_bahia_sanjorge_daily AS SELECT * FROM bahia_d")

    return {
        "daily_rows": int(len(df_d)),
        "latest_sst_c": float(df_d["sst_mean_c"].iloc[-1]),
        "mean_sst_90d_c": round(float(df_d["sst_mean_c"].mean()), 2),
        "mean_wave_m": round(float(df_d["wave_height_mean_m"].mean()), 2),
    }


if __name__ == "__main__":
    print("Bahía San Jorge marine data:", ingest_bahia_sanjorge())
