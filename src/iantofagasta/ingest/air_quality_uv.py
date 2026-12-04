"""Ingest Air Quality (PM10, PM2.5, Dust, Ozone) and UV Index for Antofagasta into DuckDB."""

from __future__ import annotations

from pathlib import Path
import duckdb
import pandas as pd
import requests

from iantofagasta.config import ANTOFA_LAT, ANTOFA_LON, DUCKDB_PATH, RAW_DIR, ensure_dirs

AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def ingest_air_quality_uv(db_path: Path = DUCKDB_PATH, force: bool = False) -> dict[str, float | int]:
    """Fetch 90-day historical + 5-day forecast PM10, PM2.5, dust, and UV Index for Antofagasta."""
    ensure_dirs()
    cache_path = RAW_DIR / "climate" / "antofagasta_air_quality_uv.parquet"
    if cache_path.exists() and not force:
        df_h = pd.read_parquet(cache_path)
    else:
        params = {
            "latitude": ANTOFA_LAT,
            "longitude": ANTOFA_LON,
            "hourly": "pm10,pm2_5,dust,ozone,uv_index",
            "past_days": 90,
            "forecast_days": 5,
            "timezone": "America/Santiago",
        }
        resp = requests.get(AQ_URL, params=params, timeout=45)
        resp.raise_for_status()
        df_h = pd.DataFrame(resp.json()["hourly"])
        df_h["datetime"] = pd.to_datetime(df_h["time"])
        df_h["date"] = df_h["datetime"].dt.date
        df_h.to_parquet(cache_path, index=False)

    df_d = (
        df_h.groupby("date", as_index=False)
        .agg(
            pm10_mean=("pm10", "mean"),
            pm10_max=("pm10", "max"),
            pm2_5_mean=("pm2_5", "mean"),
            pm2_5_max=("pm2_5", "max"),
            dust_mean=("dust", "mean"),
            uv_index_max=("uv_index", "max"),
        )
        .round(2)
    )

    with duckdb.connect(str(db_path)) as con:
        con.register("aq_h", df_h)
        con.execute("CREATE OR REPLACE TABLE env_air_quality_hourly AS SELECT * FROM aq_h")
        con.register("aq_d", df_d)
        con.execute("CREATE OR REPLACE TABLE env_air_quality_daily AS SELECT * FROM aq_d")

    return {
        "hourly_rows": int(len(df_h)),
        "daily_rows": int(len(df_d)),
        "mean_pm10": round(float(df_d["pm10_mean"].mean()), 2),
        "mean_pm2_5": round(float(df_d["pm2_5_mean"].mean()), 2),
        "mean_uv_max": round(float(df_d["uv_index_max"].mean()), 2),
    }


if __name__ == "__main__":
    print("Air Quality & UV ingested:", ingest_air_quality_uv())
