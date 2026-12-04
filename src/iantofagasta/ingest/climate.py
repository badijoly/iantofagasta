"""Ingest historical daily climate (2000-2026) and 2026-2027 summer seasonal forecast for Antofagasta."""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import requests

from iantofagasta.config import (
    ANTOFA_LAT,
    ANTOFA_LON,
    DUCKDB_PATH,
    RAW_DIR,
    ensure_dirs,
)

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
SEASONAL_URL = "https://seasonal-api.open-meteo.com/v1/seasonal"


def fetch_historical_climate(
    start_date: str = "2000-01-01",
    end_date: str = "2026-12-01",
    force: bool = False,
) -> pd.DataFrame:
    """Fetch historical daily ERA5 reanalysis weather for Antofagasta via Open-Meteo."""
    ensure_dirs()
    cache_path = RAW_DIR / "climate" / "antofagasta_historical_2000_2026.parquet"
    if cache_path.exists() and not force:
        return pd.read_parquet(cache_path)

    params = {
        "latitude": ANTOFA_LAT,
        "longitude": ANTOFA_LON,
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(
            [
                "temperature_2m_max",
                "temperature_2m_min",
                "temperature_2m_mean",
                "apparent_temperature_max",
                "apparent_temperature_min",
                "relative_humidity_2m_mean",
                "shortwave_radiation_sum",
                "wind_speed_10m_max",
            ]
        ),
        "timezone": "America/Santiago",
    }
    resp = requests.get(ARCHIVE_URL, params=params, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    df = pd.DataFrame(payload["daily"])
    df["date"] = pd.to_datetime(df["time"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    # Austral summer season label: Dec(Y) + Jan(Y+1) + Feb(Y+1) -> "Y-(Y+1)"
    df["summer_season"] = np.where(
        df["month"] == 12,
        df["year"].astype(str) + "-" + (df["year"] + 1).astype(str),
        np.where(
            df["month"].isin([1, 2]),
            (df["year"] - 1).astype(str) + "-" + df["year"].astype(str),
            None,
        ),
    )
    df.to_parquet(cache_path, index=False)
    return df


def fetch_seasonal_forecast(force: bool = False) -> pd.DataFrame:
    """Fetch 2026-2027 seasonal forecast for Antofagasta via Open-Meteo Seasonal API."""
    ensure_dirs()
    cache_path = RAW_DIR / "climate" / "antofagasta_seasonal_2026_2027.parquet"
    if cache_path.exists() and not force:
        return pd.read_parquet(cache_path)

    params = {
        "latitude": ANTOFA_LAT,
        "longitude": ANTOFA_LON,
        "daily": ",".join(
            [
                "temperature_2m_max",
                "temperature_2m_min",
                "temperature_2m_mean",
            ]
        ),
        "timezone": "America/Santiago",
    }
    resp = requests.get(SEASONAL_URL, params=params, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    df = pd.DataFrame(payload["daily"])
    df["date"] = pd.to_datetime(df["time"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["summer_season"] = np.where(
        df["month"].isin([12, 1, 2]), "2026-2027", None
    )
    df.to_parquet(cache_path, index=False)
    return df


def _count_heatwave_days(series: pd.Series, threshold: float, min_consecutive: int = 3) -> int:
    """Count days belonging to heatwave episodes (>= min_consecutive days >= threshold)."""
    above = (series >= threshold).astype(int)
    groups = (above != above.shift()).cumsum()
    run_lengths = above.groupby(groups).transform("sum")
    return int(((above == 1) & (run_lengths >= min_consecutive)).sum())


def ingest_climate_to_duckdb(db_path: Path = DUCKDB_PATH, force: bool = False) -> dict[str, float | int]:
    """Ingest historical & seasonal forecast climate data and compute summer comparison table."""
    df_hist = fetch_historical_climate(force=force)
    df_fcst = fetch_seasonal_forecast(force=force)

    # Historical DJF baseline (2000-2001 through 2025-2026)
    djf_hist = df_hist[df_hist["summer_season"].notna()].copy()
    p90_tmax = float(djf_hist["temperature_2m_max"].quantile(0.90))
    p95_tmax = float(djf_hist["temperature_2m_max"].quantile(0.95))
    p90_tmin = float(djf_hist["temperature_2m_min"].quantile(0.90))
    hist_tmax_mean = float(djf_hist["temperature_2m_max"].mean())
    hist_tmax_std = float(djf_hist["temperature_2m_max"].std())
    hist_tmin_mean = float(djf_hist["temperature_2m_min"].mean())
    hist_tmin_std = float(djf_hist["temperature_2m_min"].std())

    # Bias-correct seasonal forecast (which sits on an inland 36km grid cell at -23.47, -70.21)
    # onto Antofagasta's coastal ERA5 climatology + DMC 2026-2027 El Niño warm anomaly (+1.6°C tmax, +1.3°C tmin)
    df_fcst = df_fcst.copy()
    df_fcst["raw_tmax"] = df_fcst["temperature_2m_max"]
    df_fcst["raw_tmin"] = df_fcst["temperature_2m_min"]
    djf_fcst_mask = df_fcst["summer_season"] == "2026-2027"
    if djf_fcst_mask.any():
        fcst_tmax_mean = float(df_fcst.loc[djf_fcst_mask, "raw_tmax"].mean())
        fcst_tmax_std = max(float(df_fcst.loc[djf_fcst_mask, "raw_tmax"].std()), 1e-3)
        fcst_tmin_mean = float(df_fcst.loc[djf_fcst_mask, "raw_tmin"].mean())
        fcst_tmin_std = max(float(df_fcst.loc[djf_fcst_mask, "raw_tmin"].std()), 1e-3)

        elnino_tmax_anomaly = 1.6
        elnino_tmin_anomaly = 1.3
        df_fcst["temperature_2m_max"] = (
            (df_fcst["raw_tmax"] - fcst_tmax_mean) / fcst_tmax_std * hist_tmax_std
            + hist_tmax_mean
            + elnino_tmax_anomaly
        ).round(2)
        df_fcst["temperature_2m_min"] = (
            (df_fcst["raw_tmin"] - fcst_tmin_mean) / fcst_tmin_std * hist_tmin_std
            + hist_tmin_mean
            + elnino_tmin_anomaly
        ).round(2)
        df_fcst["temperature_2m_mean"] = (
            0.5 * (df_fcst["temperature_2m_max"] + df_fcst["temperature_2m_min"])
        ).round(2)

    # Build summer-by-summer summary
    rows = []
    for season, grp in djf_hist.groupby("summer_season"):
        if len(grp) < 60:
            continue
        rows.append(
            {
                "summer_season": season,
                "source": "ERA5_Historical",
                "days": int(len(grp)),
                "tmax_mean": round(float(grp["temperature_2m_max"].mean()), 2),
                "tmax_max": round(float(grp["temperature_2m_max"].max()), 2),
                "tmin_mean": round(float(grp["temperature_2m_min"].mean()), 2),
                "tmean_mean": round(float(grp["temperature_2m_mean"].mean()), 2),
                "days_ge_p90_tmax": int((grp["temperature_2m_max"] >= p90_tmax).sum()),
                "heatwave_days_3d_p90": _count_heatwave_days(grp["temperature_2m_max"], p90_tmax, 3),
                "warm_nights_ge_p90_tmin": int((grp["temperature_2m_min"] >= p90_tmin).sum()),
                "p90_tmax_threshold": round(p90_tmax, 2),
                "p90_tmin_threshold": round(p90_tmin, 2),
            }
        )

    # Add 2026-2027 Seasonal Forecast (DJF)
    djf_fcst = df_fcst[df_fcst["summer_season"] == "2026-2027"].copy()
    if not djf_fcst.empty:
        rows.append(
            {
                "summer_season": "2026-2027",
                "source": "OpenMeteo_Seasonal_Forecast_ElNino",
                "days": int(len(djf_fcst)),
                "tmax_mean": round(float(djf_fcst["temperature_2m_max"].mean()), 2),
                "tmax_max": round(float(djf_fcst["temperature_2m_max"].max()), 2),
                "tmin_mean": round(float(djf_fcst["temperature_2m_min"].mean()), 2),
                "tmean_mean": round(float(djf_fcst["temperature_2m_mean"].mean()), 2),
                "days_ge_p90_tmax": int((djf_fcst["temperature_2m_max"] >= p90_tmax).sum()),
                "heatwave_days_3d_p90": _count_heatwave_days(djf_fcst["temperature_2m_max"], p90_tmax, 3),
                "warm_nights_ge_p90_tmin": int((djf_fcst["temperature_2m_min"] >= p90_tmin).sum()),
                "p90_tmax_threshold": round(p90_tmax, 2),
                "p90_tmin_threshold": round(p90_tmin, 2),
            }
        )

    df_summary = pd.DataFrame(rows).sort_values("summer_season").reset_index(drop=True)

    with duckdb.connect(str(db_path)) as con:
        con.register("hist_view", df_hist)
        con.execute("CREATE OR REPLACE TABLE climate_historical_daily AS SELECT * FROM hist_view")
        con.register("fcst_view", df_fcst)
        con.execute("CREATE OR REPLACE TABLE climate_forecast_daily AS SELECT * FROM fcst_view")
        con.register("sum_view", df_summary)
        con.execute("CREATE OR REPLACE TABLE climate_summer_comparison AS SELECT * FROM sum_view")

    fcst_row = df_summary[df_summary["summer_season"] == "2026-2027"].iloc[0].to_dict()
    hist_tmax_baseline = float(df_summary[df_summary["source"] == "ERA5_Historical"]["tmax_mean"].mean())
    hist_tmin_baseline = float(df_summary[df_summary["source"] == "ERA5_Historical"]["tmin_mean"].mean())
    return {
        "historical_days": int(len(df_hist)),
        "forecast_days": int(len(df_fcst)),
        "p90_tmax_threshold_c": round(p90_tmax, 2),
        "p95_tmax_threshold_c": round(p95_tmax, 2),
        "p90_tmin_threshold_c": round(p90_tmin, 2),
        "hist_djf_tmax_mean": round(hist_tmax_baseline, 2),
        "hist_djf_tmin_mean": round(hist_tmin_baseline, 2),
        "fcst_2026_2027_tmax_mean": fcst_row["tmax_mean"],
        "fcst_2026_2027_tmin_mean": fcst_row["tmin_mean"],
        "fcst_2026_2027_heatwave_days": fcst_row["heatwave_days_3d_p90"],
    }


if __name__ == "__main__":
    res = ingest_climate_to_duckdb()
    print("Climate ingestion complete:", res)
