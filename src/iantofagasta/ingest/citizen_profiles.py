"""Compute real Censo 2024 citizen behavior, mobility, labor, and connectivity summaries for Antofagasta."""

from __future__ import annotations

from pathlib import Path
import duckdb
import pandas as pd

from iantofagasta.config import DUCKDB_PATH


def build_censo2024_behavior_summary(db_path: Path = DUCKDB_PATH) -> dict[str, float | int]:
    """Aggregate key behavioral indicators from the 401,096 Censo 2024 person & 135,023 household records."""
    with duckdb.connect(str(db_path)) as con:
        per_stats = con.execute(
            """
            SELECT
                COUNT(*) AS total_personas,
                ROUND(AVG(CASE WHEN edad BETWEEN 0 AND 120 THEN edad END), 1) AS edad_promedio,
                ROUND(AVG(CASE WHEN edad >= 18 AND escolaridad BETWEEN 0 AND 30 THEN escolaridad END), 1) AS escolaridad_18_prom,
                SUM(CASE WHEN sit_fuerza_trabajo = 1 THEN 1 ELSE 0 END) AS ocupados,
                SUM(CASE WHEN sit_fuerza_trabajo = 2 THEN 1 ELSE 0 END) AS desocupados,
                SUM(CASE WHEN sit_fuerza_trabajo = 3 THEN 1 ELSE 0 END) AS fuera_fuerza_trabajo,
                SUM(CASE WHEN p44_lug_trab = 2 THEN 1 ELSE 0 END) AS trabaja_otra_comuna,
                SUM(CASE WHEN p45_medio_transporte = 1 THEN 1 ELSE 0 END) AS transp_auto,
                SUM(CASE WHEN p45_medio_transporte IN (2, 3, 4, 5) THEN 1 ELSE 0 END) AS transp_publico,
                SUM(CASE WHEN p45_medio_transporte = 6 THEN 1 ELSE 0 END) AS transp_camina,
                SUM(CASE WHEN p45_medio_transporte = 7 THEN 1 ELSE 0 END) AS transp_bicicleta,
                SUM(CASE WHEN discapacidad = 1 THEN 1 ELSE 0 END) AS personas_discapacidad
            FROM censo2024_personas
            """
        ).df()

        hog_stats = con.execute(
            """
            SELECT
                COUNT(*) AS total_hogares,
                SUM(CASE WHEN p15d_serv_internet_fija = 1 OR p15e_serv_internet_movil = 1 THEN 1 ELSE 0 END) AS hogares_con_internet,
                SUM(CASE WHEN p15b_serv_compu = 1 THEN 1 ELSE 0 END) AS hogares_con_computador,
                SUM(CASE WHEN p12_tenencia_viv IN (1, 2) THEN 1 ELSE 0 END) AS hogares_propietarios,
                SUM(CASE WHEN p12_tenencia_viv IN (3, 4) THEN 1 ELSE 0 END) AS hogares_arrendatarios
            FROM censo2024_hogares
            """
        ).df()

        summary = pd.concat([per_stats, hog_stats], axis=1)
        con.register("beh_sum_view", summary)
        con.execute("CREATE OR REPLACE TABLE censo2024_behavior_summary AS SELECT * FROM beh_sum_view")

    return summary.iloc[0].to_dict()


if __name__ == "__main__":
    print("Censo 2024 Behavior Summary:", build_censo2024_behavior_summary())
