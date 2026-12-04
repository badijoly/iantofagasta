# IAntofagasta — Gemelo Digital Urbano & Social (CUT 02101)

Gemelo digital urbano, demográfico, climático y conductual de la comuna de **Antofagasta, Chile**, con horizonte de proyección hasta **2050**. Combina microsimulación estadística (*Iterative Proportional Fitting* — IPF sobre DuckDB + GeoPandas) con agentes híbridos (**Gemini API** online + **Ollama** local).

## Capas de Datos Integradas (`data/processed/iantofagasta.duckdb`)
- **Censo 2024 (INE, CUT 2101):** 401.096 personas, 135.023 hogares, 140.680 viviendas y 3.301 manzanas/entidades (`censo2024_personas`, `censo2024_hogares`, `censo2024_viviendas`, `censo2024_manzanas`).
- **Clima Histórico y Pronóstico (Open-Meteo + DMC):** Serie diaria ERA5 (2000–2026) y pronóstico estacional Verano 2026–2027 con corrección de sesgo costero y anomalía El Niño.
- **Bahía San Jorge (Open-Meteo Marine API):** Temperatura superficial del mar (SST) y altura de oleaje.
- **Calidad del Aire e Índice UV (Open-Meteo / CAMS):** PM10, PM2.5, polvo y radiación UV.
- **Equipamiento Urbano (OpenStreetMap):** 1.131 POIs (salud, parques, refugios, transporte, comercio, seguridad y borde costero) con accesibilidad en metros por manzana.
- **Población Sintética IPF:** 10.000 agentes calibrados con segmentación por edad, género, alfabetización, educación, ingresos (quintiles Q1–Q5), formalidad laboral, sector económico, composición familiar, migración y movilidad.

## Ejecutar en Local
```powershell
uv run pytest -v
uv run uvicorn web.server:app --host 0.0.0.0 --port 8000
```
Abre [http://localhost:8000](http://localhost:8000) para el entorno web editorial sin barra lateral (landing de 8 marcos + Pulso Diario + Ciudad Viva + Consultor/FeedForward).

*(Alternativa legacy en Streamlit: `uv run streamlit run app/dashboard.py`)*

## Despliegue Online en Render (FastAPI + Gemini)
El repositorio incluye el Blueprint [`render.yaml`](render.yaml) listo para desplegar la aplicación web completa:
1. Entra a [dashboard.render.com](https://dashboard.render.com), haz clic en **New → Blueprint** y conecta tu repositorio `badijoly/iantofagasta` (rama `main`).
2. Render detectará automáticamente `render.yaml` (`pip install -r requirements.txt` y `uvicorn web.server:app --host 0.0.0.0 --port $PORT`).
3. Cuando te solicite la variable `GEMINI_API_KEY`, pega tu API key de Google AI Studio (opcional: si la dejas vacía, funcionará con el motor estadístico offline de DuckDB).

## Despliegue Online Legacy (GitHub + Streamlit Community Cloud)
1. Sube este repositorio a GitHub (`iantofagasta.duckdb` pesa ~36,5 MB y cumple el límite de 100 MB de GitHub).
2. Entra a [share.streamlit.io](https://share.streamlit.io), conecta tu repositorio y selecciona:
   - **Main file path:** `app/dashboard.py`
   - **Python version:** `3.12`
3. En **App Settings → Secrets** agrega tu clave de Gemini para que la versión online tenga IA generativa activa:
   ```toml
   GEMINI_API_KEY = "tu_api_key_de_google_ai_studio"
   ```
   *(En ejecución local también puedes usar Ollama gratuito con `qwen2.5-3b`.)*
