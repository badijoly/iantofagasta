"""Design Engineering CSS & Plotly Theme for IAntofagasta.

Informed by Emil Kowalski's Design Engineering principles (custom easing,
active press feedback, subtle borders, tabular numerals) and Impeccable's
Operate-mode restraint & hierarchy.
"""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

CUSTOM_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

  :root {
    --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
    --bg-surface: #121826;
    --bg-elevated: #172033;
    --border-subtle: rgba(255, 255, 255, 0.08);
    --border-accent: rgba(34, 211, 238, 0.32);
    --accent-cyan: #22D3EE;
    --accent-amber: #F59E0B;
  }

  html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    -webkit-font-smoothing: antialiased;
  }

  /* Tabular numerals for metrics and tables */
  [data-testid="stMetricValue"],
  [data-testid="stDataFrame"] {
    font-variant-numeric: tabular-nums;
  }

  /* Metric cards with crisp hairline borders */
  [data-testid="stMetric"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 14px 16px;
    transition: border-color 180ms var(--ease-out), transform 180ms var(--ease-out);
  }
  [data-testid="stMetric"]:hover {
    border-color: var(--border-accent);
  }
  [data-testid="stMetricLabel"] {
    font-size: 0.80rem;
    font-weight: 500;
    color: #94A3B8;
    letter-spacing: 0.01em;
  }
  [data-testid="stMetricValue"] {
    font-size: 1.55rem;
    font-weight: 700;
    color: #F8FAFC;
  }

  /* Tactile press feedback + Ink Fill sweep on buttons (Emil Kowalski) */
  .stButton > button {
    position: relative;
    overflow: hidden;
    border-radius: 10px;
    border: 1px solid var(--border-subtle);
    font-weight: 500;
    transition: transform 120ms var(--ease-out), border-color 160ms var(--ease-out), color 160ms var(--ease-out);
  }
  .stButton > button::before {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(110deg, rgba(34,211,238,0.18), rgba(245,158,11,0.12));
    transform: scaleX(0);
    transform-origin: left center;
    transition: transform 240ms var(--ease-out);
    pointer-events: none;
  }
  .stButton > button:hover::before {
    transform: scaleX(1);
  }
  .stButton > button:hover {
    border-color: var(--border-accent);
  }
  .stButton > button:active {
    transform: scale(0.97);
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
    padding: 8px 16px;
    margin-bottom: 12px;
    background: rgba(11, 15, 23, 0.82);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    font-size: 0.82rem;
    color: #CBD5E1;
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
    background: var(--accent-cyan);
    box-shadow: 0 0 8px var(--accent-cyan);
    display: inline-block;
  }
  .ia-sep {
    color: #475569;
  }

  /* Refined tab bar */
  .stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid var(--border-subtle);
    padding-bottom: 4px;
  }
  .stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 500;
    font-size: 0.88rem;
    color: #94A3B8;
    transition: color 150ms var(--ease-out), background-color 150ms var(--ease-out);
  }
  .stTabs [aria-selected="true"] {
    background-color: rgba(34, 211, 238, 0.12) !important;
    color: var(--accent-cyan) !important;
  }

  /* Clean expander and chat containers */
  [data-testid="stExpander"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
  }
  [data-testid="stChatMessage"] {
    background: var(--bg-surface);
    border: 1px solid var(--border-subtle);
    border-radius: 12px;
    padding: 12px 16px;
  }
</style>
"""


def inject_design_system() -> None:
    """Inject custom Design Engineering CSS into the Streamlit app."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def style_plotly_figure(fig: go.Figure) -> go.Figure:
    """Apply consistent dark-mode coastal-tech styling to Plotly figures."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#E2E8F0", size=12),
        title_font=dict(size=15, color="#F8FAFC"),
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.08)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.08)"),
    )
    return fig
