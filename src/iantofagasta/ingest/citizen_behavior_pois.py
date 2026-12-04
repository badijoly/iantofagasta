"""Ingest Citizen Behavior & Mobility POIs (transit, commerce, police/fire, beaches/sports)
for Antofagasta via OpenStreetMap Overpass API and compute block-level proximity.
"""

from __future__ import annotations

from pathlib import Path
import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from scipy.spatial import cKDTree

from iantofagasta.config import DUCKDB_PATH, RAW_DIR, ensure_dirs

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
ANTOFA_BBOX = "(-23.78,-70.45,-23.48,-70.34)"


def fetch_behavior_pois(force: bool = False) -> pd.DataFrame:
    """Fetch transit stops, supermarkets/malls, police/fire, sports/beaches in Antofagasta."""
    ensure_dirs()
    cache_path = RAW_DIR / "geo" / "antofagasta_behavior_pois.parquet"
    if cache_path.exists() and not force:
        return pd.read_parquet(cache_path)

    query = f"""
    [out:json][timeout:60];
    (
      node["highway"="bus_stop"]{ANTOFA_BBOX};
      node["amenity"="bus_station"]{ANTOFA_BBOX};
      node["shop"~"supermarket|mall"]{ANTOFA_BBOX};
      way["shop"~"supermarket|mall"]{ANTOFA_BBOX};
      node["amenity"~"marketplace|bank"]{ANTOFA_BBOX};
      node["amenity"~"police|fire_station"]{ANTOFA_BBOX};
      way["amenity"~"police|fire_station"]{ANTOFA_BBOX};
      node["natural"="beach"]{ANTOFA_BBOX};
      way["natural"="beach"]{ANTOFA_BBOX};
      way["leisure"~"sports_centre|stadium"]{ANTOFA_BBOX};
    );
    out center;
    """
    resp = requests.post(
        OVERPASS_URL,
        data={"data": query},
        headers={"User-Agent": "IAntofagasta-DigitalTwin/0.1", "Accept": "application/json"},
        timeout=75,
    )
    resp.raise_for_status()
    elements = resp.json().get("elements", [])

    rows = []
    for el in elements:
        tags = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue

        highway = tags.get("highway", "")
        amenity = tags.get("amenity", "")
        shop = tags.get("shop", "")
        natural = tags.get("natural", "")
        leisure = tags.get("leisure", "")

        if highway == "bus_stop" or amenity == "bus_station":
            cat = "Transporte Público (Paradero / Terminal)"
        elif shop in ("supermarket", "mall") or amenity in ("marketplace", "bank"):
            cat = "Comercio y Servicios (Supermercado / Feria / Banco)"
        elif amenity in ("police", "fire_station"):
            cat = "Seguridad y Emergencia (Carabineros / Bomberos)"
        elif natural == "beach" or leisure in ("sports_centre", "stadium"):
            cat = "Recreación y Borde Costero (Playa / Deporte)"
        else:
            continue

        rows.append(
            {
                "osm_id": f"{el.get('type')}_{el.get('id')}",
                "name": tags.get("name") or cat,
                "category": cat,
                "lat": float(lat),
                "lon": float(lon),
            }
        )

    df = pd.DataFrame(rows).drop_duplicates(subset=["osm_id"]).reset_index(drop=True)
    df.to_parquet(cache_path, index=False)
    return df


def _nearest_m(src_xy: np.ndarray, dst_xy: np.ndarray) -> np.ndarray:
    if len(dst_xy) == 0:
        return np.full(len(src_xy), 2500.0)
    dists, _ = cKDTree(dst_xy).query(src_xy, k=1)
    return np.round(dists, 1)


def enrich_behavior_accessibility(db_path: Path = DUCKDB_PATH, force: bool = False) -> dict[str, int | float]:
    """Load citizen behavior POIs and compute block-level proximity distances in DuckDB."""
    pois_df = fetch_behavior_pois(force=force)

    with duckdb.connect(str(db_path)) as con:
        manzanas_df = con.execute("SELECT * FROM geo_manzanas").df()

    gdf_m = gpd.GeoDataFrame(
        manzanas_df,
        geometry=gpd.points_from_xy(manzanas_df["centroid_lon"], manzanas_df["centroid_lat"]),
        crs="EPSG:4326",
    ).to_crs("EPSG:32719")
    gdf_p = gpd.GeoDataFrame(
        pois_df,
        geometry=gpd.points_from_xy(pois_df["lon"], pois_df["lat"]),
        crs="EPSG:4326",
    ).to_crs("EPSG:32719")

    src_xy = np.column_stack([gdf_m.geometry.x, gdf_m.geometry.y])
    for col, cat in [
        ("dist_transit_m", "Transporte Público (Paradero / Terminal)"),
        ("dist_commerce_m", "Comercio y Servicios (Supermercado / Feria / Banco)"),
        ("dist_police_m", "Seguridad y Emergencia (Carabineros / Bomberos)"),
        ("dist_coast_rec_m", "Recreación y Borde Costero (Playa / Deporte)"),
    ]:
        sub = gdf_p[gdf_p["category"] == cat]
        dst_xy = np.column_stack([sub.geometry.x, sub.geometry.y]) if len(sub) > 0 else np.empty((0, 2))
        manzanas_df[col] = _nearest_m(src_xy, dst_xy)

    with duckdb.connect(str(db_path)) as con:
        con.register("b_pois_view", pois_df)
        con.execute("CREATE OR REPLACE TABLE geo_behavior_pois AS SELECT * FROM b_pois_view")
        con.register("m_beh_view", manzanas_df)
        con.execute("CREATE OR REPLACE TABLE geo_manzanas AS SELECT * FROM m_beh_view")

    return {
        "total_behavior_pois": int(len(pois_df)),
        "median_dist_transit_m": round(float(manzanas_df["dist_transit_m"].median()), 1),
        "median_dist_commerce_m": round(float(manzanas_df["dist_commerce_m"].median()), 1),
        "median_dist_police_m": round(float(manzanas_df["dist_police_m"].median()), 1),
        "median_dist_coast_rec_m": round(float(manzanas_df["dist_coast_rec_m"].median()), 1),
    }


if __name__ == "__main__":
    print("Citizen behavior POIs:", enrich_behavior_accessibility())
