"""IAntofagasta Digital Twin — Interactive Dashboard (Streamlit)."""

from __future__ import annotations

from datetime import date
import os
from pathlib import Path
import sys

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components import (
    render_editorial_bento_home,
    render_living_antofagasta_city,
    render_pinned_scroll_bar,
)
from styles import inject_design_system, style_plotly_figure
from iantofagasta.agents.focus_group import run_synthetic_focus_group
from iantofagasta.agents.llm_router import check_backends, generate_empathy_map
from iantofagasta.config import DUCKDB_PATH, ROOT_DIR
from iantofagasta.models.daily_pulse import compute_daily_pulse
from iantofagasta.scenarios.electoral_and_policy import simulate_policy_and_electoral_response
from iantofagasta.scenarios.feedforward import STRATEGIC_FRAMEWORKS, run_feedforward_analysis
from iantofagasta.scenarios.futures_chat import filter_synthetic_subgroup, run_futures_chat
from iantofagasta.scenarios.heat_2026_2027 import run_heat_simulation

LOGO_PATH = ROOT_DIR / "assets" / "iantofagasta_logo.png"
ICON_PATH = ROOT_DIR / "assets" / "iantofagasta_icon.png"

st.set_page_config(
    page_title="IAntofagasta | Gemelo Digital",
    page_icon=str(ICON_PATH) if ICON_PATH.exists() else "🌵",
    layout="wide",
)
inject_design_system()

# Propagate Streamlit Cloud Secrets to environment if configured
try:
    if "GEMINI_API_KEY" in st.secrets and not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = str(st.secrets["GEMINI_API_KEY"])
except Exception:
    pass

if LOGO_PATH.exists():
    st.logo(str(LOGO_PATH), size="large")


def add_source_footer(fig: go.Figure, source_text: str) -> go.Figure:
    """Add a clean data source attribution footer inside a Plotly figure."""
    style_plotly_figure(fig)
    fig.add_annotation(
        text=f"Fuente: {source_text}",
        xref="paper",
        yref="paper",
        x=0,
        y=-0.18,
        showarrow=False,
        font=dict(size=10, color="#94A3B8"),
        align="left",
    )
    fig.update_layout(margin=dict(b=65))
    return fig

if LOGO_PATH.exists():
    st.image(str(LOGO_PATH), width=360)
else:
    st.title("🌵 IAntofagasta — Gemelo Digital Urbano & Social")


@st.cache_data(ttl=300)
def load_base_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        manzanas = con.execute(
            """
            SELECT MANZENT_I, DISTRITO, TOTAL_PERS, TOTAL_VIVI,
                   centroid_lat, centroid_lon, macrozona, franja_territorial, density_pers_km2
            FROM geo_manzanas
            WHERE TOTAL_PERS > 0
            """
        ).df()
        climate_sum = con.execute("SELECT * FROM climate_summer_comparison ORDER BY summer_season").df()
        climate_fcst = con.execute("SELECT * FROM climate_forecast_daily ORDER BY date").df()
        agents = con.execute("SELECT * FROM synthetic_agents").df()
        beh_sum = con.execute("SELECT * FROM censo2024_behavior_summary").df()
        aq_daily = con.execute("SELECT * FROM env_air_quality_daily ORDER BY date").df()
        pov_dim = con.execute("SELECT * FROM ref_poverty_multidimensional").df()
        wb_ind = con.execute("SELECT * FROM ref_wellbeing_indicators").df()
        dem_df = con.execute("SELECT * FROM ref_democracy_civic_health").df()
    return manzanas, climate_sum, climate_fcst, agents, beh_sum, aq_daily, pov_dim, wb_ind, dem_df


manzanas_df, climate_sum_df, climate_fcst_df, agents_df, beh_sum_df, aq_daily_df, pov_dim_df, wb_ind_df, dem_df = load_base_tables()
backends = check_backends()

with st.sidebar:
    st.header("⚙️ Motor de Simulación")
    st.markdown(
        f"- **Manzanas censales:** `{len(manzanas_df):,}`\n"
        f"- **Población Censo 2024:** `{int(manzanas_df['TOTAL_PERS'].sum()):,}`\n"
        f"- **Agentes sintéticos IPF:** `{len(agents_df):,}`\n"
        f"- **Gemini API:** {'🟢 Activa' if backends['gemini'] else '⚪ Sin API Key (fallback)'}\n"
        f"- **Ollama local:** {'🟢 Activo' if backends['ollama'] else '⚪ No detectado'}"
    )
    st.divider()
    st.subheader("🌍 Escenario Ambiental y Climático")
    year_range = st.slider(
        "Año o rango de años a simular",
        min_value=2026,
        max_value=2050,
        value=(2026, 2027),
        step=1,
        help="Define el año o período futuro a simular hasta el horizonte 2050 (aplica tendencia climática secular y crecimiento poblacional Censo 2024).",
    )
    extra_anom = st.slider(
        "Variación Temp. Ambiente (°C)",
        min_value=-1.0,
        max_value=3.5,
        value=0.0,
        step=0.2,
        help="Anomalía adicional en la temperatura del aire urbano respecto al pronóstico base.",
    )
    bahia_delta = st.slider(
        "Variación Temp. Bahía San Jorge (°C)",
        min_value=-1.5,
        max_value=3.5,
        value=0.0,
        step=0.2,
        help="Variación de la temperatura superficial del mar en Bahía San Jorge (reduce enfriamiento nocturno y aumenta bochorno en Borde Costero).",
    )
    with st.expander("Otros criterios ambientales", expanded=False):
        uv_delta = st.slider(
            "Variación Índice UV",
            min_value=-2.0,
            max_value=4.0,
            value=0.0,
            step=0.5,
            help="Incremento o reducción en radiación UV extrema (media actual Antofagasta: 10,6).",
        )
        pm10_delta = st.slider(
            "Variación PM10 / Polvo (µg/m³)",
            min_value=-10.0,
            max_value=40.0,
            value=0.0,
            step=2.0,
            help="Variación en material particulado respirable (media actual: 15,7 µg/m³).",
        )
        wind_delta = st.slider(
            "Variación Brisa Costera (km/h)",
            min_value=-5.0,
            max_value=10.0,
            value=0.0,
            step=1.0,
            help="Cambio en velocidad de ventilación marina natural desde la bahía.",
        )

    pol_refugios = st.checkbox("Política: Red de Refugios Climáticos (CESFAM / Juntas Vecinales)", value=False)
    pol_subsidio = st.checkbox("Política: Subsidio Climatización Q1–Q2 (+25% cobertura)", value=False)

sim_res = run_heat_simulation(
    extra_tmax_anomaly_c=extra_anom,
    bahia_sst_delta_c=bahia_delta,
    year_start=year_range[0],
    year_end=year_range[1],
    uv_delta=uv_delta,
    pm10_delta_ugm3=pm10_delta,
    wind_delta_kmh=wind_delta,
    policy_cooling_centers=pol_refugios,
    policy_cooling_subsidy_q1_q2=pol_subsidio,
)

with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
    sim_agents = con.execute("SELECT * FROM sim_heat_2026_2027_agents").df()
    sim_mz = con.execute("SELECT * FROM sim_heat_2026_2027_summary").df()

daily_pulse = compute_daily_pulse(
    current_tmax_c=float(sim_res["base_tmax_c"]),
    current_pm10=float(aq_daily_df["pm10_mean"].mean()) + pm10_delta,
)

render_pinned_scroll_bar(
    year_range=str(sim_res["year_range"]),
    pop_total=int(beh_sum_df["total_personas"].iloc[0]),
    bahia_sst=float(sim_res["bahia_sst_c"]),
    tmax_c=float(sim_res["base_tmax_c"]),
    ollama_active=backends["ollama"],
    gemini_active=backends["gemini"],
)
render_editorial_bento_home(
    date_str=str(daily_pulse["date_str"]),
    pop_today=int(daily_pulse["pop_today"]),
    pop_2024=int(beh_sum_df["total_personas"].iloc[0]),
    bahia_sst=float(sim_res["bahia_sst_c"]),
    tmax_c=float(sim_res["base_tmax_c"]),
    uv_max=round(float(aq_daily_df["uv_index_max"].mean()) + uv_delta, 1),
    adaptation_gap_pct=float(sim_res["adaptation_gap_pct"]),
    happiness_10=float(daily_pulse["happiness_10"]),
    happiness_pct=float(daily_pulse["happiness_pct"]),
    democracy_score=float(dem_df["value"].iloc[0]),
    qol_score=float(dem_df[dem_df["indicator"].str.contains("Calidad de Vida")]["value"].iloc[0]),
)

st.subheader(f"📡 Pulso Diario Predictivo de Antofagasta — {daily_pulse['date_str']}")
st.info(daily_pulse["narrative"])
dp1, dp2, dp3, dp4, dp5, dp6 = st.columns(6)
dp1.metric(
    "Población Hoy",
    f"{daily_pulse['pop_today']:,}",
    help="Proyección diaria desde Censo 2024 (401.096 hab. al 30/06/2024) con tasa de crecimiento comunal INE (+1,58%/año).",
)
dp2.metric(
    "Nacen / Mueren Hoy",
    f"+{daily_pulse['births_today']} / -{daily_pulse['deaths_today']}",
    help="Estimación diaria de nacimientos (~12,1‰ anual) y defunciones (~5,5‰ anual) ajustada por estacionalidad (Estadísticas Vitales INE).",
)
dp3.metric(
    "Graduados Hoy",
    f"~{daily_pulse['graduates_today']}",
    help="Tasa diaria de egresados de 4° Medio y titulados de educación superior en Antofagasta (MINEDUC / SIES; pico en nov-dic).",
)
dp4.metric(
    "Empresas Región",
    f"+{daily_pulse['companies_created_today']} / -{daily_pulse['companies_closed_today']}",
    help="Creación diaria estimada ('Tu Empresa en un Día' / Registro de Empresas) vs cierres/término de giro (SII Región de Antofagasta).",
)
dp5.metric(
    "Felicidad Ciudadana",
    f"{daily_pulse['happiness_10']}/10",
    delta=f"{daily_pulse['happiness_pct']}% feliz",
    help="Índice de bienestar subjetivo (0–10) y % de población feliz/muy feliz (ENBIEN/IPSOS/PNUD) modulado por confort térmico y aire.",
)
dp6.metric(
    "Pobreza Multidim.",
    f"{daily_pulse['multidimensional_poverty_pct']}%",
    delta=f"Ingresos: {daily_pulse['income_poverty_pct']}%",
    delta_color="off",
    help="Pobreza multidimensional en 5 dimensiones (CASEN MDSF) frente a pobreza solo por ingresos en Antofagasta.",
)
st.caption(
    "📌 **Fuentes:** Censo 2024 INE (`401.096` hab.) · Estadísticas Vitales INE · MINEDUC/SIES · "
    "Registro de Empresas / SII Región de Antofagasta · ENBIEN / CASEN MDSF · Open-Meteo."
)

st.divider()

# Module Navbar (each module as a dedicated button — no hidden/truncated tabs)
MODULES = [
    ("consultor", "💬 Consultor General", "Preguntas abiertas, segmentación multi-criterio, condiciones y futurología hasta 2050."),
    ("feedforward", "🔭 FeedForward Estratégico", "Cruce prospectivo con ERI, EMRA, ERD, ECLP 2050 y Corredor Bioceánico de Capricornio."),
    ("ciudad_viva", "🏙️ Ciudad Viva & Democracia", "Simulación animada sobre 3.171 manzanas reales y termómetro democrático de Antofagasta."),
    ("territorio", "🗺️ Territorio & Manzanas", "Distribución espacial de agentes sintéticos, manzanas censales y equipamiento urbano."),
    ("clima", "🌡️ Clima & Bahía San Jorge", "Histórico ERA5 (2000–2026) vs pronóstico Verano 2026–2027 y temperatura del mar."),
    ("adaptacion", "👥 Adaptación Ambiental", "Brechas de adaptación térmica, estrés ambiental y palancas de política pública."),
    ("empatia", "🧠 Agentes IA & Empatía", "Mapas de empatía por macrozona/quintil y Focus Group sintético multi-macrozona."),
    ("electoral", "🗳️ Electoral & Políticas", "Proyección de aprobación, rechazo y participación por circunscripción SERVEL."),
    ("perfil", "🧬 Perfil Ciudadano & Bienestar", "Microdatos Censo 2024, calidad del aire/UV, felicidad y pobreza multisistémica."),
]

if "active_module" not in st.session_state:
    st.session_state["active_module"] = "consultor"

st.markdown("#### 🧭 Módulos de Exploración y Simulación")
nav_row1 = st.columns(5)
for idx, (mod_id, mod_label, _) in enumerate(MODULES[:5]):
    is_sel = st.session_state["active_module"] == mod_id
    if nav_row1[idx].button(mod_label, key=f"nav_{mod_id}", type="primary" if is_sel else "secondary", width="stretch"):
        st.session_state["active_module"] = mod_id
        st.rerun()

nav_row2 = st.columns(4)
for idx, (mod_id, mod_label, _) in enumerate(MODULES[5:]):
    is_sel = st.session_state["active_module"] == mod_id
    if nav_row2[idx].button(mod_label, key=f"nav_{mod_id}", type="primary" if is_sel else "secondary", width="stretch"):
        st.session_state["active_module"] = mod_id
        st.rerun()

active_mod = st.session_state["active_module"]
active_meta = next(m for m in MODULES if m[0] == active_mod)
st.markdown(
    f"""
    <div style="background:#1C1C1C;border:1px solid rgba(255,255,255,0.08);border-radius:16px;padding:16px 22px;margin:12px 0 16px 0;">
      <div style="font-size:11px;font-weight:600;letter-spacing:0.10em;text-transform:uppercase;color:#2EF2B8;">Módulo Activo</div>
      <div style="font-family:'Instrument Serif',Georgia,serif;font-size:28px;color:#FFFFFF;line-height:1.15;margin-top:2px;">{active_meta[1]}</div>
      <div style="font-size:13px;color:#A3A3A3;margin-top:4px;">{active_meta[2]}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if active_mod == "consultor":
    st.subheader("💬 Consultor General de Comportamiento Colectivo y Futurología (IAntofagasta)")
    st.caption(
        "Describe cualquier situación política, económica, comunitaria, sociológica o urbana. "
        "Opcionalmente segmenta subgrupos, fija condiciones/excepciones y elige una fecha futura de evaluación."
    )

    with st.expander("🎛️ Segmentación Multi-Criterio de Subgrupos (opcional)", expanded=False):
        f1, f2, f3, f4, f5 = st.columns(5)
        f_mz = f1.multiselect("Macrozona", sorted(agents_df["macrozona"].unique()), help="Sector urbano de Antofagasta.")
        f_age = f2.multiselect("Tramo Etario", sorted(agents_df["age_group"].unique()), help="Grupo de edad según Censo 2024.")
        f_sex = f3.multiselect("Género", sorted(agents_df["sex"].unique()), help="Distribución por sexo/género.")
        f_q = f4.multiselect("Quintil de Ingresos", ["Q1", "Q2", "Q3", "Q4", "Q5"], help="Quintil socioeconómico (Q1 más vulnerable a Q5 mayores ingresos).")
        f_lit = f5.multiselect("Alfabetización", sorted(agents_df["literacy_status"].unique()), help="Condición de alfabetización (Censo 2024).")

        f6, f7, f8, f9, f10 = st.columns(5)
        f_edu = f6.multiselect("Nivel Educacional", sorted(agents_df["education_level"].unique()), help="Nivel educativo alcanzado (CINE-11).")
        f_emp = f7.multiselect("Formalidad Laboral", sorted(agents_df["employment_formality"].unique()), help="Formalidad e inserción laboral (Censo 2024).")
        f_sec = f8.multiselect("Sector Económico", sorted(agents_df["economic_sector"].unique()), help="Rama productiva principal en Antofagasta.")
        f_hh = f9.multiselect("Composición Familiar", sorted(agents_df["household_type"].unique()), help="Tipología de hogar (Censo 2024).")
        f_mig = f10.multiselect("Origen Migratorio", sorted(agents_df["migration_origin"].unique()), help="Nacido en Chile vs Inmigrante.")

    active_filters = {
        "macrozona": f_mz,
        "age_group": f_age,
        "sex": f_sex,
        "quintil": f_q,
        "literacy_status": f_lit,
        "education_level": f_edu,
        "employment_formality": f_emp,
        "economic_sector": f_sec,
        "household_type": f_hh,
        "migration_origin": f_mig,
    }
    sub_df, total_pop_ref = filter_synthetic_subgroup(active_filters)
    sub_pop_val = int(round(sub_df["expansion_factor"].sum())) if not sub_df.empty else 0

    c_cfg1, c_cfg2, c_cfg3 = st.columns([1, 2, 1])
    target_dt = c_cfg1.date_input(
        "📅 Fecha futura a evaluar",
        value=date(2027, 6, 1),
        min_value=date(2026, 12, 2),
        max_value=date(2050, 12, 31),
        help="Define la distancia en el tiempo para proyectar cambios demográficos, urbanos y conductuales.",
    )
    conditions_txt = c_cfg2.text_input(
        "⚖️ Condiciones o excepciones (opcional — puedes dejarlo vacío)",
        placeholder="Ej: Excluir hogares con aire acondicionado; asumir alza del 15% en transporte...",
        help="Opcional: fija restricciones, excepciones o supuestos específicos para la simulación.",
    )
    chat_backend = c_cfg3.selectbox(
        "🤖 Motor IA",
        ["auto", "ollama", "gemini", "offline"],
        help="Selecciona 'ollama' (local gratuito), 'gemini', o 'auto'.",
    )

    st.info(
        f"**Subgrupo activo:** `{sub_pop_val:,}` habitantes representados "
        f"(`{round(sub_pop_val / max(total_pop_ref, 1) * 100, 1)}%` del total urbano) · "
        f"**Horizonte:** `{target_dt.isoformat()}`"
    )

    if "futures_chat_history" not in st.session_state:
        st.session_state["futures_chat_history"] = []

    for msg in st.session_state["futures_chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_situation = st.chat_input(
        "Describe una situación o haz una pregunta sobre Antofagasta (política, economía, comunidad, futuro...)"
    )
    if user_situation:
        st.session_state["futures_chat_history"].append({"role": "user", "content": user_situation})
        with st.chat_message("user"):
            st.markdown(user_situation)

        with st.chat_message("assistant"):
            with st.spinner("Simulando comportamiento colectivo y prospectiva en IAntofagasta..."):
                ans = run_futures_chat(
                    situation=user_situation,
                    conditions=conditions_txt,
                    target_date=target_dt,
                    filters=active_filters,
                    backend=chat_backend,
                )
            formatted = (
                f"**Motor:** `{ans.backend_used}` · **Subgrupo:** `{ans.subgroup_pop:,} hab.` (`{ans.subgroup_share_pct}%`) · "
                f"**Fecha objetivo:** `{ans.target_date}` (`+{ans.years_ahead} años`)\n\n"
                f"### 📌 Síntesis Directa\n{ans.direct_answer}\n\n"
                f"- **🧠 Ciencias del Comportamiento:** {ans.behavioral_science_lens}\n"
                f"- **🏘️ Sociología & Dinámica Comunitaria:** {ans.sociological_community_lens}\n"
                f"- **💼 Economía & Mercado Laboral:** {ans.economic_labor_lens}\n"
                f"- **🗳️ Comportamiento Político & Ciudadano:** {ans.political_civic_lens}\n"
                f"- **🔭 Proyección al {ans.target_date}:** {ans.futures_projection}\n\n"
                f"*Fuentes: Microdatos Censo 2024 (401.096 hab.), parámetros CASEN/SERVEL, OSM (1.131 POIs) y Open-Meteo.*"
            )
            st.markdown(formatted)
            st.session_state["futures_chat_history"].append({"role": "assistant", "content": formatted})

elif active_mod == "feedforward":
    st.subheader("🔭 FeedForward Estratégico — Prospectiva de Antofagasta")
    st.caption(
        "Cruza los datos reales del gemelo digital con la Estrategia Regional de Innovación (ERI), "
        "EMRA, ERD, Estrategia Climática de Largo Plazo de Chile (ECLP 2050) y el Corredor Bioceánico de Capricornio."
    )

    with st.expander("🎛️ Filtros Demográficos del Subgrupo para FeedForward (opcional)", expanded=False):
        ff1, ff2, ff3, ff4 = st.columns(4)
        ff_mz = ff1.multiselect("Macrozona (FF)", sorted(agents_df["macrozona"].unique()), key="ff_mz")
        ff_age = ff2.multiselect("Tramo Etario (FF)", sorted(agents_df["age_group"].unique()), key="ff_age")
        ff_sex = ff3.multiselect("Género (FF)", sorted(agents_df["sex"].unique()), key="ff_sex")
        ff_q = ff4.multiselect("Quintil (FF)", ["Q1", "Q2", "Q3", "Q4", "Q5"], key="ff_q")
        ff5, ff6, ff7 = st.columns(3)
        ff_emp = ff5.multiselect("Formalidad Laboral (FF)", sorted(agents_df["employment_formality"].unique()), key="ff_emp")
        ff_edu = ff6.multiselect("Nivel Educacional (FF)", sorted(agents_df["education_level"].unique()), key="ff_edu")
        ff_hh = ff7.multiselect("Composición Familiar (FF)", sorted(agents_df["household_type"].unique()), key="ff_hh")

    ff_filters = {
        "macrozona": ff_mz,
        "age_group": ff_age,
        "sex": ff_sex,
        "quintil": ff_q,
        "employment_formality": ff_emp,
        "education_level": ff_edu,
        "household_type": ff_hh,
    }

    sel_strategies = st.multiselect(
        "📜 Estrategias a cruzar",
        options=list(STRATEGIC_FRAMEWORKS.keys()),
        default=list(STRATEGIC_FRAMEWORKS.keys()),
        help="Selecciona una o más estrategias oficiales para evaluar alineamiento, sinergias y fricción ciudadana.",
    )
    ff_c1, ff_c2, ff_c3 = st.columns([2, 1, 1])
    ff_topics = ff_c1.text_input(
        "📝 Tópicos adicionales a incorporar (opcional)",
        placeholder="Ej: Hidrógeno verde, congestión portuaria, reconversión de pymes, vivienda en altura...",
        help="Agrega temas específicos para cruzarlos con las estrategias seleccionadas.",
    )
    ff_date = ff_c2.date_input(
        "📅 Fecha prospectiva objetivo",
        value=date(2035, 1, 1),
        min_value=date(2026, 12, 3),
        max_value=date(2050, 12, 31),
        key="ff_date",
    )
    ff_backend = ff_c3.selectbox("🤖 Motor IA (FF)", ["auto", "ollama", "gemini", "offline"], key="ff_backend")

    if st.button("Ejecutar Análisis FeedForward", type="primary"):
        with st.spinner("Cruzando estrategias regionales/nacionales con población sintética IPF..."):
            ff_rep = run_feedforward_analysis(
                selected_strategies=sel_strategies,
                custom_topics=ff_topics,
                target_date=ff_date,
                filters=ff_filters,
                backend=ff_backend,
            )

        st.info(
            f"**Motor:** `{ff_rep.backend_used}` · **Fecha objetivo:** `{ff_rep.target_date}` (`+{ff_rep.years_ahead} años`) · "
            f"**Subgrupo:** `{ff_rep.subgroup_pop:,} hab.` (`{ff_rep.subgroup_share_pct}%`)"
        )
        fm1, fm2, fm3 = st.columns(3)
        fm1.metric("Alineamiento Estratégico", f"{ff_rep.alignment_score}%", help="Preparación estructural del subgrupo frente a las estrategias.")
        fm2.metric("Riesgo de Fricción Social", f"{ff_rep.social_friction_risk_pct}%", help="Probabilidad de tensión territorial o brecha de adopción.")
        fm3.metric("Estrategias Cruzadas", f"{len(ff_rep.selected_strategies)}", help="Marcos estratégicos evaluados simultáneamente.")

        st.markdown(f"**Diagnóstico Prospectivo FeedForward:** {ff_rep.strategic_diagnosis}")

        if ff_rep.strategy_scores:
            df_ff = pd.DataFrame(ff_rep.strategy_scores)
            fig_ff = px.bar(
                df_ff,
                x="strategy",
                y=["readiness_pct", "friction_risk_pct"],
                barmode="group",
                title=f"Preparación vs Riesgo de Fricción por Estrategia ({ff_rep.target_date})",
                labels={"value": "Porcentaje (%)", "strategy": "Estrategia", "variable": "Indicador"},
            )
            add_source_footer(fig_ff, "ERI · EMRA · ERD · ECLP 2050 · Corredor Bioceánico + Censo 2024 / CASEN.")
            st.plotly_chart(fig_ff, width="stretch")

        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            st.markdown("**🤝 Sinergias**")
            for s_item in ff_rep.synergies:
                st.write(f"- {s_item}")
        with fc2:
            st.markdown("**⚠️ Tensiones y Brechas**")
            for t_item in ff_rep.tensions_and_gaps:
                st.write(f"- {t_item}")
        with fc3:
            st.markdown("**🧭 Acciones Anticipatorias**")
            for a_item in ff_rep.feedforward_actions:
                st.write(f"- {a_item}")

elif active_mod == "ciudad_viva":
    st.subheader("🏙️ Ciudad Viva & Salud Democrática de Antofagasta")
    render_living_antofagasta_city(
        manzanas_df=manzanas_df,
        happiness_pct=float(daily_pulse["happiness_pct"]),
        democracy_score=float(dem_df["value"].iloc[0]),
        bahia_sst=float(sim_res["bahia_sst_c"]),
        tmax_c=float(sim_res["base_tmax_c"]),
    )
    dc1, dc2, dc3, dc4 = st.columns(4)
    dc1.metric("Salud Democrática", f"{dem_df['value'].iloc[0]}/100", help="Índice compuesto de participación electoral, confianza institucional y cohesión vecinal.")
    dc2.metric("Calidad de Vida Percibida", f"{dem_df['value'].iloc[2]}/10", help="Evaluación ciudadana de servicios urbanos, entorno y bienestar (ICVU / Barómetro Regional).")
    dc3.metric("Confianza Institucional", f"{dem_df['value'].iloc[3]}%", help="Nivel de confianza ciudadana en instituciones municipales y regionales.")
    dc4.metric("Cohesión Vecinal", f"{dem_df['value'].iloc[4]}%", help="Porcentaje de hogares con redes de apoyo y participación comunitaria activa (CASEN / ENUSC).")

    st.dataframe(
        dem_df,
        width="stretch",
        hide_index=True,
        column_config={
            "indicator": st.column_config.TextColumn("Indicador Democrático y Cívico", help="Métrica clave de salud democrática y calidad de vida."),
            "value": st.column_config.NumberColumn("Antofagasta", help="Valor estimado actual para la comuna.", format="%.1f"),
            "benchmark_chile": st.column_config.NumberColumn("Promedio Chile", help="Referencia nacional.", format="%.1f"),
            "status": st.column_config.TextColumn("Diagnóstico", help="Estado cualitativo actual."),
            "source": st.column_config.TextColumn("Fuente", help="Institución o encuesta de referencia."),
        },
    )

elif active_mod == "territorio":
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Manzanas con Población",
        f"{len(manzanas_df):,}",
        help="Total de manzanas censales únicas (MANZENT_I) con residentes en la comuna de Antofagasta (CUT 02101).",
    )
    c2.metric(
        "Población Censo 2024",
        f"{int(manzanas_df['TOTAL_PERS'].sum()):,}",
        help="Población residente oficial del Censo 2024 (INE: 401.096 hab.) distribuida espacialmente sobre la cartografía de manzanas.",
    )
    c3.metric(
        "Viviendas Censales",
        f"{int(manzanas_df['TOTAL_VIVI'].sum()):,}",
        help="Total de viviendas georreferenciadas en las manzanas urbanas y rurales de Antofagasta.",
    )
    c4.metric(
        "Macrozonas Urbanas",
        f"{manzanas_df['macrozona'].nunique()}",
        help="Agrupación territorial en 5 ejes (Norte/La Chimba, Centro-Norte, Centro Histórico, Centro-Sur y Sur/Coviefi-Coloso).",
    )

    fig_map = px.scatter_map(
        sim_agents.sample(min(2500, len(sim_agents)), random_state=1),
        lat="centroid_lat",
        lon="centroid_lon",
        color="unmitigated_stress",
        hover_data=["macrozona", "franja_territorial", "quintil", "housing_type", "adaptation_strategy"],
        color_continuous_scale="YlOrRd",
        center={"lat": -23.6509, "lon": -70.3975},
        zoom=11.3,
        height=540,
        title="Distribución Espacial de Estrés Térmico Simulado (Muestra de 2,500 Agentes)",
    )
    fig_map.update_layout(
        map_style="carto-positron",
        map_center={"lat": -23.6509, "lon": -70.3975},
        map_zoom=11.3,
        margin={"r": 0, "t": 40, "l": 0, "b": 0},
    )
    st.plotly_chart(fig_map, width="stretch")
    st.caption(
        "📌 **Fuentes:** Censo 2024 (INE: 401.096 hab., CUT 02101) sobre cartografía de manzanas INE · "
        "Equipamiento urbano (salud, áreas verdes y refugios) OpenStreetMap Overpass API · Microsimulación espacial IPF IAntofagasta."
    )

elif active_mod == "clima":
    st.subheader("Comparación Histórica de Veranos (DJF 2000–2026) vs Pronóstico 2026–2027 (El Niño)")
    fig_clim = go.Figure()
    hist_only = climate_sum_df[climate_sum_df["source"] == "ERA5_Historical"]
    fcst_only = climate_sum_df[climate_sum_df["source"] != "ERA5_Historical"]

    fig_clim.add_trace(
        go.Scatter(
            x=hist_only["summer_season"],
            y=hist_only["tmax_mean"],
            mode="lines+markers",
            name="Tmax media DJF histórica (ERA5)",
        )
    )
    fig_clim.add_trace(
        go.Scatter(
            x=fcst_only["summer_season"],
            y=fcst_only["tmax_mean"],
            mode="markers",
            marker=dict(size=14, color="crimson"),
            name="Pronóstico 2026–2027 (El Niño)",
        )
    )
    fig_clim.update_layout(height=380, xaxis_title="Temporada Estival", yaxis_title="Temperatura (°C)")
    add_source_footer(
        fig_clim,
        "ERA5 Reanalysis (Open-Meteo Archive 2000–2026) + Open-Meteo Seasonal Forecast 2026–2027 (sesgo costero corregido + anomalía El Niño DMC).",
    )
    st.plotly_chart(fig_clim, width="stretch")

    st.dataframe(
        climate_sum_df.tail(10),
        width="stretch",
        hide_index=True,
        column_config={
            "summer_season": st.column_config.TextColumn(
                "Temporada Estival",
                help="Trimestre verano austral (Diciembre-Enero-Febrero). Ej: 2026-2027 cubre Dic 2026 a Feb 2027.",
            ),
            "source": st.column_config.TextColumn(
                "Fuente de Datos",
                help="ERA5_Historical: reanálisis histórico diario. OpenMeteo_Seasonal_Forecast_ElNino: pronóstico estacional corregido.",
            ),
            "days": st.column_config.NumberColumn(
                "Días Analizados",
                help="Número de días considerados en el trimestre estival (90 o 91 días en años bisiestos).",
                format="%d",
            ),
            "tmax_mean": st.column_config.NumberColumn(
                "Temp. Máx. Media (°C)",
                help="Promedio de la temperatura máxima diaria del verano en Antofagasta.",
                format="%.2f °C",
            ),
            "tmax_max": st.column_config.NumberColumn(
                "Temp. Máx. Extrema (°C)",
                help="Temperatura máxima absoluta registrada o proyectada en la temporada.",
                format="%.1f °C",
            ),
            "tmin_mean": st.column_config.NumberColumn(
                "Temp. Mín. Media (°C)",
                help="Promedio de la temperatura mínima nocturna/madrugada. Mide incomodidad térmica al dormir.",
                format="%.2f °C",
            ),
            "tmean_mean": st.column_config.NumberColumn(
                "Temp. Media Diaria (°C)",
                help="Promedio térmico de las 24 horas durante la temporada estival.",
                format="%.2f °C",
            ),
            "days_ge_p90_tmax": st.column_config.NumberColumn(
                "Días Calurosos (≥ P90)",
                help="Cantidad de días cuya máxima supera el percentil 90 histórico (25,6 °C).",
                format="%d",
            ),
            "heatwave_days_3d_p90": st.column_config.NumberColumn(
                "Días en Ola de Calor",
                help="Días pertenecientes a episodios de ≥3 días consecutivos sobre el P90 diurno (criterio DMC).",
                format="%d",
            ),
            "warm_nights_ge_p90_tmin": st.column_config.NumberColumn(
                "Noches Cálidas (≥ P90)",
                help="Noches donde la mínima supera el P90 histórico nocturno (19,5 °C), dificultando la recuperación térmica.",
                format="%d",
            ),
            "p90_tmax_threshold": st.column_config.NumberColumn(
                "Umbral P90 Diurno (°C)",
                help="Percentil 90 histórico (2000–2026) de temperatura máxima estival en Antofagasta.",
                format="%.1f °C",
            ),
            "p90_tmin_threshold": st.column_config.NumberColumn(
                "Umbral P90 Nocturno (°C)",
                help="Percentil 90 histórico (2000–2026) de temperatura mínima estival en Antofagasta.",
                format="%.1f °C",
            ),
        },
    )
    st.caption(
        "📌 **Fuentes:** Serie histórica diaria ERA5 (2000–2026, Open-Meteo Archive) · Pronóstico estacional Verano 2026–2027 "
        "(Open-Meteo Seasonal API con corrección de sesgo costero y anomalía El Niño según Dirección Meteorológica de Chile - DMC)."
    )

elif active_mod == "adaptacion":
    k0, k1, k2, k3, k4 = st.columns(5)
    k0.metric(
        "Período Simulado",
        f"{sim_res['year_range']}",
        help="Año o rango de años evaluado en la simulación ambiental y demográfica.",
    )
    k1.metric(
        "Temp. Ambiente Media",
        f"{sim_res['base_tmax_c']} °C",
        help="Promedio proyectado de máxima diaria del aire urbano en Antofagasta.",
    )
    k2.metric(
        "Temp. Bahía San Jorge",
        f"{sim_res['bahia_sst_c']} °C",
        help="Temperatura superficial del mar en Bahía San Jorge (Open-Meteo Marine API + variación simulada).",
    )
    k3.metric(
        "Pico Máximo Estimado",
        f"{sim_res['peak_tmax_c']} °C",
        help="Temperatura máxima extrema proyectada (en sectores altos/centro sube por isla de calor urbana).",
    )
    k4.metric(
        "Brecha Crítica de Adaptación",
        f"{sim_res['adaptation_gap_pct']}%",
        help="Porcentaje de población en estrés ambiental/térmico alto sin climatización ni acceso suficiente a refugios/áreas verdes.",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        fig_mz = px.bar(
            sim_mz,
            x="macrozona",
            y="adaptation_gap_pct",
            color="mean_peak_c",
            title="Brecha de Adaptación al Calor por Macrozona (%)",
            labels={"adaptation_gap_pct": "% Brecha Crítica", "macrozona": "Macrozona", "mean_peak_c": "Pico Medio (°C)"},
        )
        add_source_footer(
            fig_mz,
            "Población sintética IPF (INE Censo 2024 + CASEN/MINVU) + OSM (CESFAM/Parques) + Clima ERA5/DMC 2026–2027.",
        )
        st.plotly_chart(fig_mz, width="stretch")
    with col_b:
        strat_df = (
            sim_agents["adaptation_strategy"]
            .value_counts(normalize=True)
            .mul(100)
            .round(1)
            .reset_index()
        )
        strat_df.columns = ["Estrategia", "Porcentaje"]
        fig_strat = px.pie(
            strat_df,
            names="Estrategia",
            values="Porcentaje",
            title="Distribución de Respuestas Adaptativas en la Población",
        )
        add_source_footer(
            fig_strat,
            "Simulación de agentes IAntofagasta (n=10,000; N=401,096 hab.) · INE Censo 2024, CASEN, OSM y Open-Meteo/DMC.",
        )
        st.plotly_chart(fig_strat, width="stretch")

    st.dataframe(
        sim_mz,
        width="stretch",
        hide_index=True,
        column_config={
            "macrozona": st.column_config.TextColumn(
                "Macrozona Urbana",
                help="Subdivisión territorial de la ciudad de Antofagasta.",
            ),
            "represented_pop": st.column_config.NumberColumn(
                "Población Representada (Hab.)",
                help="Habitantes proyectados según Censo 2024 (401.096 total comunal) ponderados por factor de expansión IPF.",
                format="%d",
            ),
            "mean_peak_c": st.column_config.NumberColumn(
                "Pico Térmico Local (°C)",
                help="Temperatura máxima extrema proyectada sumando el efecto de Isla de Calor Urbana (UHI) de la macrozona.",
                format="%.2f °C",
            ),
            "heat_exposed_pct": st.column_config.NumberColumn(
                "Población Expuesta (%)",
                help="Porcentaje de residentes expuestos a estrés térmico diurno o nocturno.",
                format="%.1f%%",
            ),
            "mean_stress": st.column_config.NumberColumn(
                "Índice de Estrés Térmico (0–1)",
                help="Estrés neto promedio tras descontar protección por aire acondicionado, ventilación o cercanía a refugios.",
                format="%.3f",
            ),
            "adaptation_gap_pct": st.column_config.NumberColumn(
                "Brecha Crítica (%)",
                help="Porcentaje de población en estrés térmico crítico sin medidas de adaptación suficientes. Útil para focalizar políticas.",
                format="%.1f%%",
            ),
            "ac_effective_pct": st.column_config.NumberColumn(
                "Cobertura Climatización AC (%)",
                help="Porcentaje de hogares con acceso efectivo a aire acondicionado (base CASEN + subsidios simulados).",
                format="%.1f%%",
            ),
        },
    )
    st.caption(
        "📌 **Fuentes:** Población sintética IPF calibrada con INE (Censo 2024: 401.096 hab., CUT 02101) y parámetros CASEN/MINVU · "
        "Accesibilidad espacial a salud y áreas verdes vía OpenStreetMap · Clima histórico ERA5 y pronóstico Verano 2026–2027 (Open-Meteo / DMC)."
    )

elif active_mod == "empatia":
    st.subheader("Generador de Mapas de Empatía por Segmento Territorial")
    c_sel1, c_sel2, c_sel3 = st.columns(3)
    sel_mz = c_sel1.selectbox("Macrozona", sorted(sim_agents["macrozona"].unique()))
    sel_q = c_sel2.selectbox("Quintil", ["Q1", "Q2", "Q3", "Q4", "Q5"])
    sel_backend = c_sel3.selectbox("Backend LLM", ["auto", "gemini", "ollama", "offline"])

    seg = sim_agents[(sim_agents["macrozona"] == sel_mz) & (sim_agents["quintil"] == sel_q)]
    if seg.empty:
        st.warning("No hay agentes en esa combinación exacta.")
    else:
        seg_profile = {
            "macrozona": sel_mz,
            "quintil": sel_q,
            "franja_territorial": seg["franja_territorial"].mode().iloc[0],
            "age_group": seg["age_group"].mode().iloc[0],
            "housing_type": seg["housing_type"].mode().iloc[0],
            "ac_pct": float(seg["has_ac"].mean() * 100),
            "mean_heat_vuln": float(seg["heat_vulnerability_index"].mean()),
        }
        if st.button("Generar Mapa de Empatía", type="primary"):
            em = generate_empathy_map(
                seg_profile,
                scenario_context=f"Verano 2026-2027 en Antofagasta (Tmax media {sim_res['base_tmax_c']}°C, pico {sim_res['peak_tmax_c']}°C)",
                backend=sel_backend,
            )
            st.info(f"**Persona:** {em.persona_label} · **Motor:** `{em.backend_used}`")
            g1, g2 = st.columns(2)
            with g1:
                st.markdown("**💭 Qué piensa y siente**")
                for x in em.thinks_and_feels:
                    st.write(f"- {x}")
                st.markdown("**👀 Qué ve**")
                for x in em.sees:
                    st.write(f"- {x}")
                st.markdown("**👂 Qué escucha**")
                for x in em.hears:
                    st.write(f"- {x}")
            with g2:
                st.markdown("**🗣️ Qué dice y hace**")
                for x in em.says_and_does:
                    st.write(f"- {x}")
                st.markdown("**😣 Dolores**")
                for x in em.pains:
                    st.write(f"- {x}")
                st.markdown("**🎯 Necesidades / Ganancias**")
                for x in em.gains_and_needs:
                    st.write(f"- {x}")
            st.success(f"**Reacción ante política pública:** {em.policy_reaction}")

    st.divider()
    st.subheader("Focus Group Sintético Multi-Macrozona")
    if st.button("Ejecutar Focus Group Completo (5 Macrozonas)"):
        fg = run_synthetic_focus_group(
            scenario_context=f"Verano 2026-2027 en Antofagasta (Tmax media {sim_res['base_tmax_c']}°C)",
            backend=sel_backend,
        )
        fg_rows = [
            {
                "Macrozona": m.macrozona,
                "Quintil Modal": m.quintil,
                "Motor": m.backend_used,
                "Dolor Principal": m.pains[0] if m.pains else "",
                "Necesidad Clave": m.gains_and_needs[0] if m.gains_and_needs else "",
                "Reacción Política": m.policy_reaction,
            }
            for m in fg
        ]
        st.dataframe(pd.DataFrame(fg_rows), use_container_width=True)

elif active_mod == "electoral":
    st.subheader("🗳️ Simulación Electoral y Respuesta a Políticas Públicas (SERVEL + IPF)")
    p_col1, p_col2 = st.columns(2)
    pol_name = p_col1.text_input(
        "Nombre de la Política Pública / Propuesta",
        value="Plan Sombra, Áreas Verdes y Refugios Climáticos Antofagasta",
    )
    pol_focus = p_col2.selectbox(
        "Foco Territorial",
        ["Todas"] + sorted(sim_agents["macrozona"].unique().tolist()),
    )
    s1, s2, s3 = st.columns(3)
    gain_val = s1.slider("Beneficio en Salud / Seguridad / Calidad de Vida", 0.0, 1.0, 0.75, 0.05)
    cost_val = s2.slider("Costo / Impacto en Presupuesto Familiar", 0.0, 1.0, 0.15, 0.05)
    urg_val = s3.slider("Urgencia Climática / Social Percibida", 0.0, 1.0, 0.65, 0.05)

    pol_res = simulate_policy_and_electoral_response(
        policy_name=pol_name,
        territorial_focus=pol_focus,
        health_safety_gain=gain_val,
        household_cost_impact=cost_val,
        climate_urgency_weight=urg_val,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Aprobación Adultos",
        f"{pol_res['adult_approval_pct']}%",
        help="Porcentaje de población ≥15 años cuya utilidad neta frente a la política es favorable.",
    )
    m2.metric(
        "Rechazo Adultos",
        f"{pol_res['adult_rejection_pct']}%",
        help="Porcentaje de población ≥15 años que rechaza la medida por costo familiar o baja pertinencia territorial.",
    )
    m3.metric(
        "Participación Electoral Estimada",
        f"{pol_res['turnout_pct']}%",
        help="Propensión a votar ponderada por circunscripción SERVEL, edad y quintil socioeconómico.",
    )
    m4.metric(
        "Aprobación en Votantes Activos",
        f"{pol_res['active_voter_approval_pct']}%",
        help="Apoyo proyectado únicamente entre quienes efectivamente asisten a votar (clave para viabilidad electoral).",
    )

    c_p1, c_p2 = st.columns(2)
    with c_p1:
        df_mz_pol = pd.DataFrame(pol_res["by_macrozona"])
        fig_pol = px.bar(
            df_mz_pol,
            x="macrozona",
            y=["approval_pct", "rejection_pct"],
            barmode="group",
            title="Aprobación vs Rechazo por Macrozona (%)",
            labels={"value": "Porcentaje (%)", "macrozona": "Macrozona"},
        )
        add_source_footer(
            fig_pol,
            "SERVEL (Circunscripciones Antofagasta Norte/Sur) + Población sintética IPF (INE Censo 2024 + CASEN).",
        )
        st.plotly_chart(fig_pol, width="stretch")
    with c_p2:
        df_circ = pd.DataFrame(pol_res["by_circunscripcion"])
        st.markdown("**Proyección por Circunscripción SERVEL**")
        st.dataframe(
            df_circ,
            width="stretch",
            hide_index=True,
            column_config={
                "servel_circunscripcion": st.column_config.TextColumn(
                    "Circunscripción SERVEL",
                    help="Circunscripción electoral oficial de Antofagasta (Norte o Sur).",
                ),
                "active_voters_sample": st.column_config.NumberColumn(
                    "Muestra Votantes Activos",
                    help="Número de agentes sintéticos votantes en la circunscripción.",
                    format="%d",
                ),
                "approval_pct": st.column_config.NumberColumn(
                    "Aprobación (%)",
                    help="Porcentaje de votantes activos que aprueba la propuesta.",
                    format="%.1f%%",
                ),
                "rejection_pct": st.column_config.NumberColumn(
                    "Rechazo (%)",
                    help="Porcentaje de votantes activos que rechaza la propuesta.",
                    format="%.1f%%",
                ),
            },
        )
        st.dataframe(
            df_mz_pol,
            width="stretch",
            hide_index=True,
            column_config={
                "macrozona": st.column_config.TextColumn("Macrozona", help="Sector urbano de Antofagasta."),
                "approval_pct": st.column_config.NumberColumn("Aprobación (%)", help="Adultos que aprueban.", format="%.1f%%"),
                "rejection_pct": st.column_config.NumberColumn("Rechazo (%)", help="Adultos que rechazan.", format="%.1f%%"),
                "neutral_pct": st.column_config.NumberColumn("Indecisos (%)", help="Adultos en postura neutra o indecisa.", format="%.1f%%"),
                "turnout_pct": st.column_config.NumberColumn("Participación (%)", help="Tasa estimada de participación electoral.", format="%.1f%%"),
            },
        )
    st.caption(
        "📌 **Fuentes:** Circunscripciones y participación base SERVEL (Antofagasta Norte y Sur) · "
        "Población sintética IPF (INE Censo 2024 + CASEN) · Modelo de utilidad y saliencia territorial IAntofagasta."
    )

elif active_mod == "perfil":
    st.subheader("🧬 Comportamiento Ciudadano, Movilidad, Conectividad y Calidad del Aire")
    b = beh_sum_df.iloc[0]
    b1, b2, b3, b4 = st.columns(4)
    b1.metric(
        "Edad Promedio (Censo 2024)",
        f"{b['edad_promedio']} años",
        help="Edad promedio real calculada sobre los 401.096 registros de personas del Censo 2024 en Antofagasta.",
    )
    b2.metric(
        "Escolaridad ≥18 años",
        f"{b['escolaridad_18_prom']} años",
        help="Años promedio de escolaridad formal en población adulta (microdato personas Censo 2024).",
    )
    b3.metric(
        "Hogares con Internet",
        f"{round(float(b['hogares_con_internet']) / float(b['total_hogares']) * 100, 1)}%",
        help="Porcentaje de los 135.023 hogares de Antofagasta con acceso a internet fija o móvil (Censo 2024).",
    )
    b4.metric(
        "Fuerza Ocupada",
        f"{int(b['ocupados']):,}",
        help="Personas ocupadas laboralmente en la comuna según microdato Censo 2024 (clave para patrones de movilidad y consumo).",
    )

    col_env1, col_env2 = st.columns(2)
    with col_env1:
        fig_aq = px.line(
            aq_daily_df,
            x="date",
            y=["pm10_mean", "pm2_5_mean", "uv_index_max"],
            title="Calidad del Aire (PM10 / PM2.5) e Índice UV Máximo Diario (90 días)",
            labels={"value": "Concentración (µg/m³) / Índice UV", "date": "Fecha", "variable": "Indicador"},
        )
        add_source_footer(fig_aq, "Open-Meteo Air Quality API (CAMS Copernicus) para Antofagasta (-23.65, -70.40).")
        st.plotly_chart(fig_aq, width="stretch")

    with col_env2:
        acc_mz = (
            agents_df.groupby("macrozona", as_index=False)
            .agg(
                dist_salud_m=("dist_health_m", "median"),
                dist_parque_m=("dist_park_m", "median"),
                dist_transporte_m=("dist_transit_m", "median"),
                dist_comercio_m=("dist_commerce_m", "median"),
                dist_seguridad_m=("dist_police_m", "median"),
            )
            .round(0)
        )
        st.markdown("**Accesibilidad Urbana Mediana por Macrozona (metros)**")
        st.dataframe(
            acc_mz,
            width="stretch",
            hide_index=True,
            column_config={
                "macrozona": st.column_config.TextColumn("Macrozona", help="Sector urbano de Antofagasta."),
                "dist_salud_m": st.column_config.NumberColumn("Salud (m)", help="Distancia mediana a CESFAM/Hospital/Clínica más cercano.", format="%d m"),
                "dist_parque_m": st.column_config.NumberColumn("Área Verde (m)", help="Distancia mediana a plaza o parque más cercano.", format="%d m"),
                "dist_transporte_m": st.column_config.NumberColumn("Transporte (m)", help="Distancia mediana a paradero o terminal de transporte público.", format="%d m"),
                "dist_comercio_m": st.column_config.NumberColumn("Comercio (m)", help="Distancia mediana a supermercado, feria o banco.", format="%d m"),
                "dist_seguridad_m": st.column_config.NumberColumn("Seguridad (m)", help="Distancia mediana a cuartel de Carabineros o Bomberos.", format="%d m"),
            },
        )
    st.caption(
        "📌 **Fuentes:** Microdatos individuales INE Censo 2024 (401.096 personas y 135.023 hogares, CUT 2101) · "
        "Equipamiento urbano OpenStreetMap Overpass API (1.131 POIs totales) · Calidad del Aire e Índice UV Open-Meteo / CAMS."
    )

    st.divider()
    st.subheader("😊 Felicidad, Bienestar Subjetivo y Pobreza Multisistémica (5 Dimensiones)")
    wb_c1, wb_c2 = st.columns(2)
    with wb_c1:
        fig_pov = px.bar(
            pov_dim_df,
            x="deprivation_pct",
            y="dimension",
            orientation="h",
            color="deprivation_pct",
            color_continuous_scale="ylorbr",
            title="Carencias por Dimensión de Pobreza Multisistémica (%)",
            labels={"deprivation_pct": "% Hogares con Carencia", "dimension": "Dimensión CASEN"},
        )
        add_source_footer(fig_pov, "CASEN MDSF · MINVU · Censo 2024 (Antofagasta).")
        st.plotly_chart(fig_pov, width="stretch")

    with wb_c2:
        st.markdown("**Indicadores de Bienestar, Felicidad y Pobreza (Antofagasta vs Chile)**")
        st.dataframe(
            wb_ind_df,
            width="stretch",
            hide_index=True,
            column_config={
                "indicator": st.column_config.TextColumn("Indicador", help="Métrica de bienestar subjetivo o pobreza."),
                "value": st.column_config.NumberColumn("Antofagasta", help="Valor estimado para la comuna/región.", format="%.1f"),
                "benchmark_chile": st.column_config.NumberColumn("Promedio Chile", help="Referencia nacional para comparación.", format="%.1f"),
                "source": st.column_config.TextColumn("Fuente", help="Encuesta o institución de origen."),
            },
        )
        st.dataframe(
            pov_dim_df[["dimension", "deprivation_pct", "key_driver"]],
            width="stretch",
            hide_index=True,
            column_config={
                "dimension": st.column_config.TextColumn("Dimensión", help="Dimensión oficial de pobreza multidimensional."),
                "deprivation_pct": st.column_config.NumberColumn("% Carencia", help="Porcentaje de hogares con privación en esta dimensión.", format="%.1f%%"),
                "key_driver": st.column_config.TextColumn("Factor Crítico Local", help="Principal causa territorial en Antofagasta."),
            },
        )
