"""Ingest real Antofagasta urban POIs (health centers, parks, shelters) via OpenStreetMap Overpass API
and compute true block-level spatial accessibility in meters (EPSG:32719).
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


def fetch_antofagasta_pois(force: bool = False) -> pd.DataFrame:
    """Fetch health centers, parks, and schools/community centers in Antofagasta from Overpass API."""
    ensure_dirs()
    cache_path = RAW_DIR / "geo" / "antofagasta_pois.parquet"
    if cache_path.exists() and not force:
        return pd.read_parquet(cache_path)

    query = f"""
    [out:json][timeout:45];
    (
      node["amenity"~"clinic|hospital"]{ANTOFA_BBOX};
      way["amenity"~"clinic|hospital"]{ANTOFA_BBOX};
      node["healthcare"~"centre|clinic|hospital"]{ANTOFA_BBOX};
      way["leisure"="park"]{ANTOFA_BBOX};
      node["leisure"="park"]{ANTOFA_BBOX};
      node["amenity"~"school|community_centre"]{ANTOFA_BBOX};
      way["amenity"~"school|community_centre"]{ANTOFA_BBOX};
    );
    out center;
    """
    resp = requests.post(
        OVERPASS_URL,
        data={"data": query},
        headers={
            "User-Agent": "IAntofagasta-DigitalTwin/0.1 (research)",
            "Accept": "application/json",
        },
        timeout=60,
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

        amenity = tags.get("amenity", "")
        healthcare = tags.get("healthcare", "")
        leisure = tags.get("leisure", "")

        if amenity in ("clinic", "hospital") or healthcare in ("centre", "clinic", "hospital"):
            category = "Salud (CESFAM / Hospital / Clínica)"
        elif leisure == "park":
            category = "Área Verde / Parque"
        elif amenity in ("school", "community_centre"):
            category = "Equipamiento / Refugio Potencial"
        else:
            continue

        rows.append(
            {
                "osm_id": f"{el.get('type')}_{el.get('id')}",
                "name": tags.get("name") or f"{category} (sin nombre)",
                "category": category,
                "lat": float(lat),
                "lon": float(lon),
            }
        )

    df = pd.DataFrame(rows).drop_duplicates(subset=["osm_id"]).reset_index(drop=True)
    df.to_parquet(cache_path, index=False)
    return df


def _nearest_distance_m(
    src_xy: np.ndarray,
    dst_xy: np.ndarray,
) -> np.ndarray:
    if len(dst_xy) == 0:
        return np.full(len(src_xy), 2500.0)
    tree = cKDTree(dst_xy)
    dists, _ = tree.query(src_xy, k=1)
    return np.round(dists, 1)


def enrich_manzanas_with_pois(db_path: Path = DUCKDB_PATH, force: bool = False) -> dict[str, int | float]:
    """Load urban POIs into DuckDB and compute block-level proximity distances (meters)."""
    pois_df = fetch_antofagasta_pois(force=force)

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

    for col_name, cat_name in [
        ("dist_health_m", "Salud (CESFAM / Hospital / Clínica)"),
        ("dist_park_m", "Área Verde / Parque"),
        ("dist_shelter_m", "Equipamiento / Refugio Potencial"),
    ]:
        sub = gdf_p[gdf_p["category"] == cat_name]
        dst_xy = np.column_stack([sub.geometry.x, sub.geometry.y]) if len(sub) > 0 else np.empty((0, 2))
        manzanas_df[col_name] = _nearest_distance_m(src_xy, dst_xy)

    # Spatial health & cooling accessibility score [0, 1] (1 = <300m, 0 = >2500m)
    manzanas_df["spatial_health_access"] = np.clip(
        1.0 - (manzanas_df["dist_health_m"] - 300.0) / 2200.0, 0.1, 1.0
    ).round(3)
    manzanas_df["spatial_park_access"] = np.clip(
        1.0 - (manzanas_df["dist_park_m"] - 200.0) / 1800.0, 0.1, 1.0
    ).round(3)

    with duckdb.connect(str(db_path)) as con:
        con.register("pois_view", pois_df)
        con.execute("CREATE OR REPLACE TABLE geo_urban_pois AS SELECT * FROM pois_view")
        con.register("manzanas_view", manzanas_df)
        con.execute("CREATE OR REPLACE TABLE geo_manzanas AS SELECT * FROM manzanas_view")

    return {
        "total_pois": int(len(pois_df)),
        "health_pois": int((pois_df["category"] == "Salud (CESFAM / Hospital / Clínica)").sum()),
        "park_pois": int((pois_df["category"] == "Área Verde / Parque").sum()),
        "shelter_pois": int((pois_df["category"] == "Equipamiento / Refugio Potencial").sum()),
        "median_dist_health_m": round(float(manzanas_df["dist_health_m"].median()), 1),
        "median_dist_park_m": round(float(manzanas_df["dist_park_m"].median()), 1),
    }


if __name__ == "__main__":
    print("Urban POIs & spatial accessibility:", enrich_manzanas_with_pois())
