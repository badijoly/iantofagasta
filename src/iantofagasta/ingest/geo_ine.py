"""Ingest and clean INE Censo 2017 census blocks (manzanas) and zones for Antofagasta (02101)."""

from __future__ import annotations

from pathlib import Path
import duckdb
import geopandas as gpd
import requests

from iantofagasta.config import (
    COMUNA_CODE,
    DUCKDB_PATH,
    RAW_DIR,
    PROCESSED_DIR,
    ensure_dirs,
)

MANZANAS_URL = (
    "https://raw.githubusercontent.com/robsalasco/censo_2017_geojson_chile/master/Manzanas/R02.geojson"
)
ZONAS_URL = (
    "https://raw.githubusercontent.com/robsalasco/censo_2017_geojson_chile/master/Zonas/R02.geojson"
)


def _download_if_missing(url: str, dest: Path) -> Path:
    if not dest.exists() or dest.stat().st_size == 0:
        resp = requests.get(url, timeout=90)
        resp.raise_for_status()
        dest.write_bytes(resp.content)
    return dest


def classify_macrozona(lat: float) -> str:
    """Classify Antofagasta census block into urban macrozones by latitude."""
    if lat > -23.58:
        return "Norte / La Chimba"
    if lat > -23.62:
        return "Centro-Norte"
    if lat > -23.66:
        return "Centro Histórico"
    if lat > -23.70:
        return "Centro-Sur"
    return "Sur / Coviefi-Coloso"


def classify_franja(lon: float, lat: float) -> str:
    """Approximate coastal vs mid-slope vs upper-hill/campamento belt in Antofagasta."""
    # Antofagasta coastline runs roughly NNE-SSW; eastern hills rise sharply east of -70.385..-70.405
    coast_ref = -70.405 if lat < -23.68 else (-70.398 if lat < -23.62 else -70.392)
    delta = lon - coast_ref
    if delta < 0.008:
        return "Borde Costero"
    if delta < 0.020:
        return "Planicie Urbana"
    return "Sector Alto / Ladera"


def ingest_antofagasta_geo(db_path: Path = DUCKDB_PATH) -> dict[str, int | float]:
    """Download, deduplicate, enrich, and load Antofagasta manzanas & zonas into DuckDB."""
    ensure_dirs()
    manzanas_raw = _download_if_missing(MANZANAS_URL, RAW_DIR / "ine" / "manzanas_r02.geojson")
    zonas_raw = _download_if_missing(ZONAS_URL, RAW_DIR / "ine" / "zonas_r02.geojson")

    # Load and filter manzanas for Comuna 2101 (Antofagasta)
    gdf_m = gpd.read_file(manzanas_raw)
    gdf_m = gdf_m[gdf_m["COMUNA"].astype(str) == COMUNA_CODE].copy()

    # Deduplicate by MANZENT_I (source file contains duplicate geometry rows per MANZENT_I)
    gdf_m = gdf_m.drop_duplicates(subset=["MANZENT_I"]).reset_index(drop=True)

    # Compute accurate area in UTM 19S (EPSG:32719)
    gdf_utm = gdf_m.to_crs("EPSG:32719")
    gdf_m["area_m2"] = gdf_utm.geometry.area
    centroids_wgs84 = gpd.GeoSeries(gdf_utm.geometry.centroid, crs="EPSG:32719").to_crs("EPSG:4326")
    gdf_m["centroid_lon"] = centroids_wgs84.x
    gdf_m["centroid_lat"] = centroids_wgs84.y
    gdf_m["density_pers_km2"] = (
        gdf_m["TOTAL_PERS"] / (gdf_m["area_m2"] / 1_000_000.0).clip(lower=1e-6)
    ).round(1)
    gdf_m["macrozona"] = gdf_m["centroid_lat"].apply(classify_macrozona)
    gdf_m["franja_territorial"] = [
        classify_franja(lon, lat)
        for lon, lat in zip(gdf_m["centroid_lon"], gdf_m["centroid_lat"])
    ]
    gdf_m["geometry_wkt"] = gdf_m.geometry.to_wkt()

    # Save clean GeoJSON for fast map rendering
    clean_geojson = PROCESSED_DIR / "antofagasta_manzanas.geojson"
    gdf_m.to_file(clean_geojson, driver="GeoJSON")

    # Load zonas
    gdf_z = gpd.read_file(zonas_raw)
    gdf_z = gdf_z[gdf_z["COMUNA"].astype(str) == COMUNA_CODE].copy()
    if "GEOCODIGO" in gdf_z.columns:
        gdf_z = gdf_z.drop_duplicates(subset=["GEOCODIGO"]).reset_index(drop=True)
    gdf_z["geometry_wkt"] = gdf_z.geometry.to_wkt()

    df_m = gdf_m.drop(columns=["geometry"]).copy()
    df_z = gdf_z.drop(columns=["geometry"]).copy()

    with duckdb.connect(str(db_path)) as con:
        con.register("df_m_view", df_m)
        con.execute("CREATE OR REPLACE TABLE geo_manzanas AS SELECT * FROM df_m_view")
        con.register("df_z_view", df_z)
        con.execute("CREATE OR REPLACE TABLE geo_zonas AS SELECT * FROM df_z_view")

    return {
        "manzanas_count": int(len(df_m)),
        "zonas_count": int(len(df_z)),
        "total_personas_censo2017_manzanas": int(df_m["TOTAL_PERS"].sum()),
        "total_viviendas_censo2017_manzanas": int(df_m["TOTAL_VIVI"].sum()),
    }


if __name__ == "__main__":
    stats = ingest_antofagasta_geo()
    print("Geo ingestion complete:", stats)
