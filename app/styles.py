"""Design Engineering CSS & Plotly Theme for IAntofagasta.

Visual tokens inspired by the Figma Sales Dashboard (#242424 canvas, #1C1C1C cards,
Poppins typography, #2EF2B8 mint, #FFE066 gold, #F5A3FF orchid) combined with
Emil Kowalski's Design Engineering micro-interactions and Ink Fill.
"""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

CUSTOM_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Poppins:wght@400;500;600;700&display=swap');

  .ia-editorial-serif {
    font-family: 'Instrument Serif', Georgia, serif;
    letter-spacing: -0.015em;
  }

  :root {
    --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
    --bg-canvas: #242424;
    --bg-surface: #1C1C1C;
    --bg-elevated: #2A2A2A;
    --border-subtle: rgba(255, 255, 255, 0.08);
    --border-accent: rgba(46, 242, 184, 0.40);
    --accent-mint: #2EF2B8;
    --accent-gold: #FFE066;
    --accent-orchid: #F5A3FF;
  }

  html, body, [class*="css"] {
    font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
    -webkit-font-smoothing: antialiased;
  }

  /* Tabular numerals for metrics and tables */
  [data-testid="stMetricValue"],
  [data-testid="stDataFrame"] {
    font-variant-numeric: tabular-nums;
  }

  /* Figma-style #1C1C1C metric cards with 18px radius */
  [data-testid="stMetric"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    padding: 14px 16px;
    transition: border-color 180ms var(--ease-out), transform 180ms var(--ease-out);
  }
  [data-testid="stMetric"]:hover {
    border-color: var(--border-accent);
  }
  [data-testid="stMetricLabel"] {
    font-size: 0.78rem;
    font-weight: 500;
    color: #9E9E9E;
  }
  [data-testid="stMetricValue"] {
    font-size: 1.48rem;
    font-weight: 700;
    color: #FFFFFF;
  }

  /* Tactile press feedback + Ink Fill sweep on buttons */
  .stButton > button {
    position: relative;
    overflow: hidden;
    border-radius: 12px;
    border: 1px solid var(--border-subtle);
    font-weight: 600;
    transition: transform 120ms var(--ease-out), border-color 160ms var(--ease-out);
  }
  .stButton > button[kind="primary"],
  .stButton > button[kind="primary"] * {
    background-color: var(--accent-gold) !important;
    color: #111827 !important;
    border: none !important;
  }
  .stButton > button::before {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(110deg, rgba(46,242,184,0.22), rgba(245,163,255,0.16));
    transform: scaleX(0);
    transform-origin: left center;
    transition: transform 240ms var(--ease-out);
    pointer-events: none;
  }
  .stButton > button:hover::before {
    transform: scaleX(1);
  }
  .stButton > button:active {
    transform: scale(0.97);
  }

  /* Refined Figma-inspired tab bar */
  .stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid var(--border-subtle);
    padding-bottom: 4px;
  }
  .stTabs [data-baseweb="tab"] {
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: 500;
    font-size: 0.85rem;
    color: #9E9E9E;
    transition: color 150ms var(--ease-out), background-color 150ms var(--ease-out);
  }
  .stTabs [aria-selected="true"] {
    background-color: rgba(255, 224, 102, 0.14) !important;
    color: var(--accent-gold) !important;
  }

  /* Pinned Scroll sticky telemetry bar */
  .ia-pinned-bar {
    position: sticky;
    top: 0;
    z-index: 90;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 18px;
    margin-bottom: 12px;
    background: rgba(28, 28, 28, 0.88);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    font-size: 0.82rem;
    color: #E5E5E5;
  }
  .ia-pinned-left, .ia-pinned-metrics {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    font-variant-numeric: tabular-nums;
  }
  .ia-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent-mint);
    box-shadow: 0 0 8px var(--accent-mint);
    display: inline-block;
  }
  .ia-sep {
    color: #525252;
  }

  [data-testid="stExpander"],
  [data-testid="stChatMessage"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
  }

  /* High-contrast multiselect tags (dark surface + gold border & gold text — never white on yellow) */
  [data-testid="stMultiSelect"] [data-baseweb="tag"],
  span[data-baseweb="tag"] {
    background-color: #1E293B !important;
    border: 1px solid #FFE066 !important;
    color: #FFE066 !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
  }
  [data-testid="stMultiSelect"] [data-baseweb="tag"] *,
  span[data-baseweb="tag"] *,
  span[data-baseweb="tag"] span,
  span[data-baseweb="tag"] svg,
  span[data-baseweb="tag"] path {
    color: #FFE066 !important;
    fill: #FFE066 !important;
  }
</style>
"""


def inject_design_system() -> None:
    """Inject custom Design Engineering CSS into the Streamlit app."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def style_plotly_figure(fig: go.Figure) -> go.Figure:
    """Apply consistent Figma-inspired dark styling to Plotly figures."""
    fig.update_layout(
        paper_bgcolor="rgba(28, 28, 28, 0.85)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Poppins, sans-serif", color="#E5E5E5", size=12),
        title_font=dict(size=15, color="#FFFFFF"),
        colorway=["#2EF2B8", "#FFE066", "#F5A3FF", "#8B5CF6", "#FB7185"],
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.08)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.08)"),
    )
    return fig
