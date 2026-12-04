"""Central configuration for IAntofagasta Digital Twin."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DUCKDB_PATH = PROCESSED_DIR / "iantofagasta.duckdb"

# Official territorial identifiers for Antofagasta, Chile
REGION_CODE = "2"
REGION_CODE_PAD = "02"
COMUNA_CODE = "2101"
COMUNA_CODE_PAD = "02101"
COMUNA_NAME = "ANTOFAGASTA"

# Representative coordinates for Antofagasta urban center (Plaza Colón)
ANTOFA_LAT = -23.6509
ANTOFA_LON = -70.3975

# LLM Hybrid Configuration (Gemini API + Ollama Local)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("IANTOFAGASTA_GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("IANTOFAGASTA_OLLAMA_MODEL", "qwen2.5-3b")


def ensure_dirs() -> None:
    """Ensure all required data directories exist."""
    for sub in ("ine", "casen", "servel", "sinim", "climate", "geo", "custom"):
        (RAW_DIR / sub).mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
