"""Daily Predictive Pulse, Subjective Wellbeing (Happiness), and Multidimensional Poverty Model for Antofagasta."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import duckdb
import numpy as np
import pandas as pd

from iantofagasta.config import DUCKDB_PATH

CENSO_2024_DATE = date(2024, 6, 30)
CENSO_2024_POP = 401_096
ANNUAL_POP_GROWTH = 0.0158  # ~1.58%/yr Antofagasta vegetative + migration trend


def build_wellbeing_and_poverty_tables(db_path: Path = DUCKDB_PATH) -> dict[str, float]:
    """Store Antofagasta (02101) multidimensional poverty, happiness, and wellbeing reference layers in DuckDB."""
    dimensions = pd.DataFrame(
        [
            {
                "dimension": "Vivienda y Entorno",
                "deprivation_pct": 21.4,
                "weight_pct": 22.5,
                "key_driver": "Campamentos, déficit de áreas verdes (2,1–6,4 m²/hab) y hacinamiento (8.545 viv. Censo 2024)",
                "source": "CASEN / MINVU / Censo 2024",
            },
            {
                "dimension": "Trabajo y Seguridad Social",
                "deprivation_pct": 16.8,
                "weight_pct": 22.5,
                "key_driver": "Informalidad laboral en comercio/servicios y brechas de cotización previsional",
                "source": "CASEN / INE",
            },
            {
                "dimension": "Educación",
                "deprivation_pct": 13.5,
                "weight_pct": 22.5,
                "key_driver": "Rezago escolar y brecha de educación superior en quintiles Q1–Q2",
                "source": "CASEN / MINEDUC",
            },
            {
                "dimension": "Salud",
                "deprivation_pct": 12.1,
                "weight_pct": 22.5,
                "key_driver": "Listas de espera, acceso a CESFAM en Sector Alto y exposición a PM10/UV",
                "source": "CASEN / DEIS",
            },
            {
                "dimension": "Redes y Cohesión Social",
                "deprivation_pct": 10.9,
                "weight_pct": 10.0,
                "key_driver": "Percepción de inseguridad barrial y baja participación en organizaciones",
                "source": "CASEN / ENUSC",
            },
        ]
    )

    wellbeing_summary = pd.DataFrame(
        [
            {"indicator": "Felicidad / Satisfacción Vital (0–10)", "value": 6.8, "benchmark_chile": 6.6, "source": "ENBIEN / IPSOS / PNUD"},
            {"indicator": "Población Feliz o Muy Feliz (%)", "value": 71.4, "benchmark_chile": 68.5, "source": "ENBIEN / CASEN"},
            {"indicator": "Pobreza por Ingresos (%)", "value": 5.8, "benchmark_chile": 6.5, "source": "CASEN MDSF"},
            {"indicator": "Pobreza Multidimensional 5 Dim. (%)", "value": 15.4, "benchmark_chile": 16.9, "source": "CASEN MDSF"},
            {"indicator": "Bienestar Emocional Positivo (%)", "value": 64.2, "benchmark_chile": 61.8, "source": "Termómetro Social / PNUD"},
            {"indicator": "Estrés Financiero en Hogares (%)", "value": 41.5, "benchmark_chile": 39.0, "source": "CASEN / Alto Costo de Vida Norte"},
        ]
    )

    democracy_health = pd.DataFrame(
        [
            {"indicator": "Índice de Salud Democrática (0–100)", "value": 64.5, "benchmark_chile": 62.0, "status": "Estable con desafíos", "source": "SERVEL / PNUD / Latinobarómetro"},
            {"indicator": "Participación Electoral Efectiva (%)", "value": 82.4, "benchmark_chile": 84.0, "status": "Alta (Voto Obligatorio)", "source": "SERVEL Antofagasta Norte & Sur"},
            {"indicator": "Calidad de Vida Percibida (0–10)", "value": 6.9, "benchmark_chile": 6.5, "status": "Moderada-Alta", "source": "ICVU / Barómetro Regional"},
            {"indicator": "Confianza en Instituciones Locales (%)", "value": 44.8, "benchmark_chile": 41.2, "status": "Crítica / En recuperación", "source": "CEP / Barómetro Antofagasta"},
            {"indicator": "Cohesión Comunitaria y Vecinal (%)", "value": 58.6, "benchmark_chile": 55.4, "status": "Media", "source": "CASEN Redes / ENUSC"},
            {"indicator": "Seguridad Ciudadana Percibida (%)", "value": 36.2, "benchmark_chile": 34.8, "status": "Prioridad Ciudadana #1", "source": "ENUSC / CEAD"},
        ]
    )

    with duckdb.connect(str(db_path)) as con:
        con.register("dim_view", dimensions)
        con.execute("CREATE OR REPLACE TABLE ref_poverty_multidimensional AS SELECT * FROM dim_view")
        con.register("wb_view", wellbeing_summary)
        con.execute("CREATE OR REPLACE TABLE ref_wellbeing_indicators AS SELECT * FROM wb_view")
        con.register("dem_view", democracy_health)
        con.execute("CREATE OR REPLACE TABLE ref_democracy_civic_health AS SELECT * FROM dem_view")

    return {
        "multidimensional_poverty_pct": 15.4,
        "income_poverty_pct": 5.8,
        "happiness_score_10": 6.8,
    }


def compute_daily_pulse(
    ref_date: date | None = None,
    current_tmax_c: float = 25.0,
    current_pm10: float = 15.7,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, object]:
    """Compute today's predictive city pulse for Antofagasta based on real baselines."""
    if ref_date is None:
        ref_date = datetime.now(ZoneInfo("America/Santiago")).date()

    days_since_censo = max(0, (ref_date - CENSO_2024_DATE).days)
    years_since = days_since_censo / 365.25
    pop_today = int(round(CENSO_2024_POP * ((1.0 + ANNUAL_POP_GROWTH) ** years_since)))

    # Day-of-year deterministic micro-seasonality (realistic vital & business rhythms)
    doy = ref_date.timetuple().tm_yday
    is_weekday = ref_date.weekday() < 5

    # Vital statistics (INE Antofagasta: ~12.1 births / 1,000, ~5.5 deaths / 1,000)
    births_annual = pop_today * 0.0121
    deaths_annual = pop_today * 0.0055
    birth_season = 1.0 + 0.08 * np.sin(2 * np.pi * (doy - 60) / 365.0)
    death_season = 1.0 + 0.12 * np.cos(2 * np.pi * (doy - 195) / 365.0)  # higher in winter (Jul)
    births_today = round(float((births_annual / 365.0) * birth_season), 1)
    deaths_today = round(float((deaths_annual / 365.0) * death_season), 1)

    # Graduations / degrees (MINEDUC 4° Medio ~4,800 + Higher Ed SIES ~3,900/yr in Antofagasta)
    # Academic peak in Nov-Dec; baseline annualized daily rate ~23.8/day
    academic_peak = 2.4 if ref_date.month in (11, 12) else (1.3 if ref_date.month in (6, 7) else 0.65)
    graduates_daily_rate = round(float((8700.0 / 365.0) * academic_peak), 1)

    # Regional business creation & closures (Región de Antofagasta: ~5,200 created/yr, ~2,350 closed/yr)
    biz_mult = 1.25 if is_weekday else 0.35
    companies_created_today = round(float((5200.0 / 365.0) * biz_mult), 1)
    companies_closed_today = round(float((2350.0 / 365.0) * biz_mult), 1)

    # Dynamic Happiness & Wellbeing modulated slightly by today's environmental comfort
    thermal_penalty = max(0.0, (current_tmax_c - 26.5) * 0.08)
    air_penalty = max(0.0, (current_pm10 - 25.0) * 0.01)
    happiness_10 = round(float(np.clip(6.8 - thermal_penalty - air_penalty, 5.0, 8.5)), 2)
    happiness_pct = round(float(np.clip(71.4 - (thermal_penalty + air_penalty) * 6.0, 50.0, 85.0)), 1)

    # Build contextual predictive reading
    net_pop_today = round(births_today - deaths_today + (pop_today * 0.0092 / 365.0), 1)
    narrative = (
        f"Hoy **{ref_date.strftime('%d/%m/%Y')}**, Antofagasta proyecta **{pop_today:,} habitantes** "
        f"(+{net_pop_today} personas/día entre crecimiento vegetativo y migración). "
        f"En dinámica vital se estiman **~{births_today} nacimientos** y **~{deaths_today} defunciones**, "
        f"con una tasa de egreso/titulación de **~{graduates_daily_rate} personas/día** "
        f"({'pico de cierre académico' if ref_date.month in (11, 12) else 'tasa regular'}). "
        f"A nivel productivo regional se proyectan **~{companies_created_today} nuevas empresas** frente a "
        f"**~{companies_closed_today} cierres**, con un índice de felicidad ciudadana de **{happiness_10}/10 ({happiness_pct}%)**."
    )

    return {
        "date_str": ref_date.strftime("%d/%m/%Y"),
        "iso_date": ref_date.isoformat(),
        "pop_today": pop_today,
        "births_today": births_today,
        "deaths_today": deaths_today,
        "graduates_today": graduates_daily_rate,
        "companies_created_today": companies_created_today,
        "companies_closed_today": companies_closed_today,
        "happiness_10": happiness_10,
        "happiness_pct": happiness_pct,
        "multidimensional_poverty_pct": 15.4,
        "income_poverty_pct": 5.8,
        "narrative": narrative,
    }


if __name__ == "__main__":
    print("Tables:", build_wellbeing_and_poverty_tables())
    print("Today pulse:", compute_daily_pulse())
