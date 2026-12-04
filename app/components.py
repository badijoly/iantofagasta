"""Modern interactive visual components for IAntofagasta:
- Pinned Scroll Header (sticky backdrop-blurred telemetry bar)
- Editorial Bento Grid Home (Instrument Serif + Poppins, Gooey Blob, 58-Citizen Swarm,
  Democracy Pulse Card, and 4 Draggable Antofagasta Landmark Cards with Ink Fill)
- Living Animated Antofagasta City Simulation (120 citizens moving across coastal arteries
  between Bahía San Jorge and Cordillera de la Costa, colored by happiness & civic mood)
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

SVG_ANCLA = """
<svg viewBox="0 0 90 90" width="74" height="74" fill="none" xmlns="http://www.w3.org/2000/svg">
  <circle cx="45" cy="18" r="7" stroke="#0F172A" stroke-width="4.5" fill="rgba(255,255,255,0.35)"/>
  <path d="M45 25V72" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/>
  <path d="M29 36H61" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/>
  <path d="M20 53C22 66 32 74 45 74C58 74 68 66 70 53" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/>
  <path d="M16 57L20 50L27 55" stroke="#0F172A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M74 57L70 50L63 55" stroke="#0F172A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

SVG_RELOJ = """
<svg viewBox="0 0 90 90" width="74" height="74" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M35 20L45 8L55 20H35Z" fill="#0F172A"/>
  <rect x="31" y="20" width="28" height="58" rx="4" fill="rgba(255,255,255,0.45)" stroke="#0F172A" stroke-width="3.5"/>
  <circle cx="45" cy="39" r="10" fill="#FFFBEB" stroke="#0F172A" stroke-width="3"/>
  <path d="M45 39L41 33M45 39L51 42" stroke="#D97706" stroke-width="2.8" stroke-linecap="round"/>
  <rect x="39" y="56" width="12" height="22" rx="6" fill="#0F172A" opacity="0.8"/>
</svg>
"""

SVG_PORTADA = """
<svg viewBox="0 0 96 90" width="78" height="74" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 72C26 67 68 67 86 72" stroke="#0F172A" stroke-width="3.5" stroke-linecap="round"/>
  <path d="M16 70L24 24L42 18L76 22L82 70H62C60 50 53 42 46 42C39 42 33 50 32 70H16Z"
        fill="rgba(255,255,255,0.42)" stroke="#0F172A" stroke-width="3.5" stroke-linejoin="round"/>
  <path d="M22 79C36 75 60 75 78 79" stroke="#0F172A" stroke-width="2.5" stroke-linecap="round" opacity="0.65"/>
</svg>
"""

SVG_HUANCHACA = """
<svg viewBox="0 0 96 90" width="78" height="74" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 74H84" stroke="#0F172A" stroke-width="4" stroke-linecap="round"/>
  <path d="M16 74V46H30V74M35 74V34H53V74M58 74V44H80V74"
        fill="rgba(255,255,255,0.42)" stroke="#0F172A" stroke-width="3.2" stroke-linejoin="round"/>
  <path d="M40 74V57C40 53 48 53 48 57V74" fill="#0F172A" opacity="0.8"/>
  <path d="M65 74V58C65 55 73 55 73 58V74" fill="#0F172A" opacity="0.8"/>
</svg>
"""


def render_pinned_scroll_bar(
    year_range: str,
    pop_total: int,
    bahia_sst: float,
    tmax_c: float,
    ollama_active: bool,
    gemini_active: bool,
) -> None:
    """Render a sticky Pinned Scroll telemetry bar at the top of the viewport."""
    ai_badge = (
        "🟢 Ollama qwen2.5-3b"
        if ollama_active
        else ("🟢 Gemini API" if gemini_active else "⚪ Motor Estadístico")
    )
    st.markdown(
        f"""
        <div class="ia-pinned-bar">
          <div class="ia-pinned-left">
            <span class="ia-dot"></span>
            <strong>IAntofagasta</strong>
            <span class="ia-sep">·</span>
            <span>Horizonte <code>{year_range}</code></span>
          </div>
          <div class="ia-pinned-metrics">
            <span>👥 <strong>{pop_total:,}</strong> hab. (Censo 2024)</span>
            <span>🌊 Bahía San Jorge <strong>{bahia_sst} °C</strong></span>
            <span>🌡️ Aire <strong>{tmax_c} °C</strong></span>
            <span>🤖 {ai_badge}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_frames_in_motion_landing(
    logo_path,
    date_str: str,
    pop_today: int,
    pop_2024: int,
    bahia_sst: float,
    tmax_c: float,
    adaptation_gap_pct: float,
    happiness_10: float,
    democracy_score: float = 64.5,
) -> None:
    """Render an 8-frame 'Frames in Motion' editorial landing hero with the IAntofagasta logo centered."""
    import base64
    from pathlib import Path

    logo_b64 = ""
    lp = Path(logo_path)
    if lp.exists():
        logo_b64 = base64.b64encode(lp.read_bytes()).decode("ascii")

    logo_html = (
        f'<img src="data:image/png;base64,{logo_b64}" alt="IAntofagasta" class="center-logo-img" />'
        if logo_b64
        else '<div class="center-logo-fallback">IAntofagasta</div>'
    )

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Poppins:wght@400;500;600;700&display=swap');
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: transparent;
          font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
          color: #FFFFFF;
        }}
        .landing-stage {{
          position: relative;
          width: 100%;
          min-height: 440px;
          border-radius: 24px;
          background: radial-gradient(circle at 50% 50%, rgba(46,242,184,0.10), rgba(20,20,20,0.98) 66%);
          border: 1px solid rgba(255,255,255,0.08);
          padding: 20px;
          overflow: hidden;
          display: flex;
          align-items: center;
          justify-content: center;
        }}
        #swarm-canvas {{
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
        }}
        .frames-grid {{
          position: relative;
          z-index: 2;
          width: 100%;
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          grid-template-rows: repeat(2, 186px);
          gap: 14px;
        }}
        .frame-card {{
          position: relative;
          overflow: hidden;
          border-radius: 18px;
          background: rgba(28, 28, 28, 0.78);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(255,255,255,0.08);
          padding: 16px 18px;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          transition: transform 280ms cubic-bezier(0.23, 1, 0.32, 1), border-color 220ms cubic-bezier(0.23, 1, 0.32, 1);
          will-change: transform;
        }}
        .frame-card:nth-child(odd) {{
          animation: floatA 7.5s ease-in-out infinite alternate;
        }}
        .frame-card:nth-child(even) {{
          animation: floatB 8.2s ease-in-out infinite alternate;
        }}
        @keyframes floatA {{
          0% {{ transform: translateY(0px); }}
          100% {{ transform: translateY(-5px); }}
        }}
        @keyframes floatB {{
          0% {{ transform: translateY(0px); }}
          100% {{ transform: translateY(5px); }}
        }}
        /* Ink Fill hover */
        .frame-card::before {{
          content: "";
          position: absolute;
          inset: 0;
          background: linear-gradient(120deg, rgba(46,242,184,0.12), rgba(255,224,102,0.08));
          transform: scaleX(0);
          transform-origin: left center;
          transition: transform 260ms cubic-bezier(0.23, 1, 0.32, 1);
          pointer-events: none;
        }}
        .frame-card:hover::before {{ transform: scaleX(1); }}
        .frame-card:hover {{
          border-color: rgba(255, 224, 102, 0.45);
          transform: translateY(-4px) scale(1.01) !important;
        }}
        .f-num {{
          font-size: 10.5px;
          font-weight: 600;
          letter-spacing: 0.12em;
          color: #2EF2B8;
        }}
        .f-title {{
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: 22px;
          line-height: 1.1;
          color: #FFFFFF;
          margin-top: 4px;
        }}
        .f-stat {{
          font-size: 13px;
          font-weight: 600;
          color: #FFE066;
          font-variant-numeric: tabular-nums;
        }}
        .f-desc {{
          font-size: 11px;
          color: #9E9E9E;
          line-height: 1.35;
        }}

        /* Central Logo Focal Overlay */
        .center-emblem {{
          position: absolute;
          z-index: 5;
          left: 50%;
          top: 50%;
          transform: translate(-50%, -50%);
          background: rgba(16, 18, 24, 0.88);
          backdrop-filter: blur(14px);
          -webkit-backdrop-filter: blur(14px);
          border: 1px solid rgba(255, 224, 102, 0.35);
          border-radius: 22px;
          padding: 18px 34px;
          text-align: center;
          box-shadow: 0 24px 60px rgba(0, 0, 0, 0.65);
          pointer-events: none;
        }}
        .center-logo-img {{
          width: 285px;
          max-width: 70vw;
          height: auto;
          display: block;
          margin: 0 auto;
        }}
        .center-logo-fallback {{
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: 44px;
          color: #FFFFFF;
        }}
        .center-caption {{
          margin-top: 8px;
          font-size: 11px;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          color: #CBD5E1;
        }}
        .center-caption span {{
          color: #2EF2B8;
          font-weight: 600;
        }}

        @media (prefers-reduced-motion: reduce) {{
          .frame-card {{ animation: none !important; }}
        }}
      </style>
    </head>
    <body>
      <div class="landing-stage" id="hero-wrap">
        <canvas id="swarm-canvas"></canvas>

        <div class="center-emblem">
          {logo_html}
          <div class="center-caption">Gemelo Digital Urbano · Horizonte <span>2050</span> · {date_str}</div>
        </div>

        <div class="frames-grid">
          <div class="frame-card">
            <div>
              <div class="f-num">01 · PULSO DIARIO</div>
              <div class="f-title">Dinámica Vital Hoy</div>
            </div>
            <div>
              <div class="f-stat">{pop_today:,} hab.</div>
              <div class="f-desc">Proyección diaria INE + nacimientos, defunciones, graduados y empresas.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">02 · CONSULTOR GENERAL</div>
              <div class="f-title">Chat & Futurología</div>
            </div>
            <div>
              <div class="f-stat">10 Criterios · 2050</div>
              <div class="f-desc">Simulación abierta con Ollama + Gemini sobre subgrupos y condiciones.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">03 · FEEDFORWARD</div>
              <div class="f-title">Estrategias 2050</div>
            </div>
            <div>
              <div class="f-stat">ERI · EMRA · ERD · ECLP</div>
              <div class="f-desc">Cruce prospectivo incluyendo Corredor Bioceánico de Capricornio.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">04 · CIUDAD VIVA</div>
              <div class="f-title">Salud Democrática</div>
            </div>
            <div>
              <div class="f-stat">{democracy_score}/100 · Feliz {happiness_10}/10</div>
              <div class="f-desc">180 ciudadanos en movimiento sobre 3.171 manzanas reales.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">05 · TERRITORIO</div>
              <div class="f-title">Censo 2024 & OSM</div>
            </div>
            <div>
              <div class="f-stat">{pop_2024:,} hab. · 1.131 POIs</div>
              <div class="f-desc">Microdatos reales de personas, hogares, viviendas y accesibilidad.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">06 · CLIMA & MAR</div>
              <div class="f-title">Bahía San Jorge</div>
            </div>
            <div>
              <div class="f-stat">Aire {tmax_c}°C · Mar {bahia_sst}°C</div>
              <div class="f-desc">Serie ERA5 2000–2026, El Niño, oleaje, PM10/PM2.5 e Índice UV.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">07 · BIENESTAR</div>
              <div class="f-title">Pobreza Multisistémica</div>
            </div>
            <div>
              <div class="f-stat">15,4% · Brecha {adaptation_gap_pct}%</div>
              <div class="f-desc">5 dimensiones CASEN, vulnerabilidad térmica y refugios climáticos.</div>
            </div>
          </div>

          <div class="frame-card">
            <div>
              <div class="f-num">08 · CIUDADANÍA</div>
              <div class="f-title">Electoral & Empatía</div>
            </div>
            <div>
              <div class="f-stat">SERVEL Norte / Sur</div>
              <div class="f-desc">Mapas de empatía IA, Focus Group y respuesta a políticas públicas.</div>
            </div>
          </div>
        </div>
      </div>

      <script>
        (function() {{
          const canvas = document.getElementById('swarm-canvas');
          const wrap = document.getElementById('hero-wrap');
          const ctx = canvas.getContext('2d');
          let w = 0, h = 0;
          const mouse = {{ x: -999, y: -999, active: false }};
          const N = 46;
          const particles = [];

          function resize() {{
            w = canvas.width = wrap.clientWidth;
            h = canvas.height = wrap.clientHeight;
          }}
          resize();
          window.addEventListener('resize', resize);

          const colors = ['rgba(46,242,184,0.55)', 'rgba(255,224,102,0.55)', 'rgba(245,163,255,0.50)'];
          for (let i = 0; i < N; i++) {{
            particles.push({{
              x: Math.random() * (w || 900),
              y: Math.random() * (h || 440),
              vx: (Math.random() - 0.5) * 0.55,
              vy: (Math.random() - 0.5) * 0.55,
              r: 1.4 + Math.random() * 1.4,
              mode: i % 3 === 0 ? -1 : 1,
              color: colors[i % colors.length]
            }});
          }}

          wrap.addEventListener('mousemove', (e) => {{
            const rect = wrap.getBoundingClientRect();
            mouse.x = e.clientX - rect.left;
            mouse.y = e.clientY - rect.top;
            mouse.active = true;
          }});
          wrap.addEventListener('mouseleave', () => {{ mouse.active = false; }});

          const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
          function tick() {{
            ctx.clearRect(0, 0, w, h);
            for (const p of particles) {{
              if (mouse.active && !reduced) {{
                const dx = mouse.x - p.x;
                const dy = mouse.y - p.y;
                const d = Math.hypot(dx, dy);
                if (d < 150 && d > 8) {{
                  const force = p.mode === 1 ? 0.08 : -0.10 * (1 - d / 150);
                  p.vx += (dx / d) * force;
                  p.vy += (dy / d) * force;
                }}
              }}
              p.vx *= 0.96;
              p.vy *= 0.96;
              if (!reduced) {{
                p.x += p.vx + (Math.random() - 0.5) * 0.14;
                p.y += p.vy + (Math.random() - 0.5) * 0.14;
              }}
              if (p.x < 0) p.x = w;
              if (p.x > w) p.x = 0;
              if (p.y < 0) p.y = h;
              if (p.y > h) p.y = 0;

              ctx.fillStyle = p.color;
              const s = p.r * 1.35;
              ctx.beginPath();
              ctx.arc(p.x, p.y - s * 0.85, s * 0.42, 0, Math.PI * 2);
              ctx.fill();
              ctx.beginPath();
              ctx.arc(p.x, p.y + s * 0.55, s * 0.72, Math.PI, 0);
              ctx.closePath();
              ctx.fill();
            }}
            requestAnimationFrame(tick);
          }}
          tick();
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html, height=452)


def render_editorial_bento_home(
    date_str: str,
    pop_today: int,
    pop_2024: int,
    bahia_sst: float,
    tmax_c: float,
    uv_max: float,
    adaptation_gap_pct: float,
    happiness_10: float,
    happiness_pct: float,
    democracy_score: float = 64.5,
    qol_score: float = 6.9,
) -> None:
    """Render Editorial Bento Grid Home with Instrument Serif typography,
    Gooey Blob, 58-Citizen Swarm (attraction & repulsion), Democracy Pulse,
    and 4 Draggable Antofagasta Landmark Cards.
    """
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Poppins:wght@400;500;600;700&display=swap');
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: transparent;
          font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
          color: #FFFFFF;
          padding: 2px;
        }}
        .bento-grid {{
          display: grid;
          grid-template-columns: repeat(12, 1fr);
          gap: 14px;
        }}
        /* Bento Tile 1: Editorial Hero (8 cols) */
        .bento-hero {{
          grid-column: span 8;
          position: relative;
          min-height: 186px;
          border-radius: 22px;
          background: radial-gradient(circle at 12% 45%, rgba(46,242,184,0.11), rgba(28,28,28,0.98) 62%);
          border: 1px solid rgba(255,255,255,0.08);
          padding: 22px 26px;
          overflow: hidden;
          display: flex;
          align-items: center;
          justify-content: space-between;
        }}
        #swarm-canvas {{
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
        }}
        .hero-copy {{
          position: relative;
          z-index: 2;
          max-width: 72%;
        }}
        .ed-kicker {{
          font-size: 10.5px;
          font-weight: 600;
          letter-spacing: 0.14em;
          text-transform: uppercase;
          color: #2EF2B8;
          margin-bottom: 6px;
        }}
        .ed-title {{
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: 36px;
          font-weight: 400;
          line-height: 1.08;
          letter-spacing: -0.01em;
          color: #FFFFFF;
        }}
        .ed-title em {{
          font-style: italic;
          color: #FFE066;
        }}
        .ed-sub {{
          margin-top: 8px;
          font-size: 12.5px;
          color: #A3A3A3;
          line-height: 1.45;
        }}
        .gooey-stage {{
          position: relative;
          width: 165px;
          height: 130px;
          filter: url(#ia-gooey);
          flex-shrink: 0;
          pointer-events: none;
        }}
        .blob {{
          position: absolute;
          border-radius: 50%;
          will-change: transform;
        }}
        .b1 {{ width: 62px; height: 62px; background: #2EF2B8; left: 26px; top: 32px; animation: orb1 7s ease-in-out infinite alternate; }}
        .b2 {{ width: 44px; height: 44px; background: #FFE066; left: 78px; top: 44px; animation: orb2 5.5s ease-in-out infinite alternate; }}
        .b3 {{ width: 30px; height: 30px; background: #F5A3FF; left: 58px; top: 22px; animation: orb3 6.2s ease-in-out infinite alternate; }}
        @keyframes orb1 {{ 0% {{ transform: translate(0,0) scale(1); }} 100% {{ transform: translate(20px,-8px) scale(1.08); }} }}
        @keyframes orb2 {{ 0% {{ transform: translate(0,0) scale(1); }} 100% {{ transform: translate(-22px,10px) scale(0.94); }} }}
        @keyframes orb3 {{ 0% {{ transform: translate(0,0) scale(1); }} 100% {{ transform: translate(10px,22px) scale(1.12); }} }}

        /* Bento Tile 2: Editorial Democracy & Wellbeing Pulse (4 cols) */
        .bento-dem {{
          grid-column: span 4;
          border-radius: 22px;
          background: #1C1C1C;
          border: 1px solid rgba(255,255,255,0.08);
          padding: 18px 22px;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
        }}
        .dem-top {{
          display: flex;
          justify-content: space-between;
          align-items: baseline;
        }}
        .dem-label {{
          font-size: 11px;
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          color: #A3A3A3;
        }}
        .dem-date {{
          font-size: 11px;
          color: #FFE066;
          font-weight: 600;
        }}
        .dem-big {{
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: 42px;
          line-height: 1.0;
          color: #FFFFFF;
          margin: 6px 0 4px 0;
        }}
        .dem-big span {{
          font-family: 'Poppins', sans-serif;
          font-size: 14px;
          color: #2EF2B8;
          font-weight: 600;
        }}
        .dem-bars {{
          display: flex;
          flex-direction: column;
          gap: 6px;
          margin-top: 6px;
        }}
        .bar-row {{
          display: flex;
          justify-content: space-between;
          font-size: 11.5px;
          color: #D4D4D4;
        }}
        .bar-track {{
          height: 5px;
          border-radius: 99px;
          background: rgba(255,255,255,0.08);
          overflow: hidden;
          margin-top: 2px;
        }}
        .bar-fill-mint {{ height: 100%; background: #2EF2B8; border-radius: 99px; }}
        .bar-fill-gold {{ height: 100%; background: #FFE066; border-radius: 99px; }}

        /* Bento Row 2: 4 Draggable Antofagasta Landmark Cards (3 cols each) */
        .deck {{
          grid-column: span 12;
          display: grid;
          grid-template-columns: repeat(4, minmax(170px, 1fr));
          gap: 14px;
        }}
        .card {{
          position: relative;
          overflow: hidden;
          border-radius: 22px;
          padding: 15px 18px;
          height: 120px;
          cursor: grab;
          user-select: none;
          display: flex;
          justify-content: space-between;
          align-items: center;
          box-shadow: 0 10px 22px rgba(0,0,0,0.26);
          transition: transform 180ms cubic-bezier(0.23, 1, 0.32, 1), box-shadow 180ms cubic-bezier(0.23, 1, 0.32, 1);
        }}
        .c-mint {{ background: linear-gradient(135deg, #2EF2B8 0%, #19D8A2 100%); color: #0F172A; }}
        .c-gold {{ background: linear-gradient(135deg, #FFE066 0%, #F5CE42 100%); color: #0F172A; }}
        .c-orchid {{ background: linear-gradient(135deg, #F5A3FF 0%, #DF84F5 100%); color: #0F172A; }}
        .c-sky {{ background: linear-gradient(135deg, #67E8F9 0%, #38BDF8 100%); color: #0F172A; }}

        .card::before {{
          content: "";
          position: absolute;
          inset: 0;
          background: linear-gradient(115deg, rgba(255,255,255,0.28), rgba(255,255,255,0.04));
          transform: scaleX(0);
          transform-origin: left center;
          transition: transform 260ms cubic-bezier(0.23, 1, 0.32, 1);
          pointer-events: none;
        }}
        .card:hover::before {{ transform: scaleX(1); }}
        .card:hover {{ transform: translateY(-3px); box-shadow: 0 16px 28px rgba(0,0,0,0.36); }}
        .card:active {{ cursor: grabbing; transform: scale(0.97) rotate(-1deg); }}
        .card.dragging {{ opacity: 0.45; outline: 2px dashed #FFFFFF; }}

        .c-left {{
          position: relative;
          z-index: 2;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          height: 100%;
        }}
        .k-label {{ font-size: 11.5px; font-weight: 600; opacity: 0.85; }}
        .k-val {{
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: 31px;
          font-weight: 400;
          line-height: 1.0;
          font-variant-numeric: tabular-nums;
        }}
        .k-sub {{
          font-size: 10.5px;
          font-weight: 600;
          text-decoration: underline;
          text-underline-offset: 3px;
          opacity: 0.85;
        }}
        .c-art {{
          position: relative;
          z-index: 2;
          flex-shrink: 0;
          opacity: 0.92;
          transition: transform 220ms cubic-bezier(0.23, 1, 0.32, 1);
        }}
        .card:hover .c-art {{ transform: scale(1.06) translateY(-2px); }}

        @media (prefers-reduced-motion: reduce) {{
          .blob {{ animation: none !important; }}
        }}
      </style>
    </head>
    <body>
      <svg style="position:absolute;width:0;height:0;">
        <defs>
          <filter id="ia-gooey">
            <feGaussianBlur in="SourceGraphic" stdDeviation="9" result="blur" />
            <feColorMatrix in="blur" mode="matrix"
              values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 22 -9" result="goo" />
            <feBlend in="SourceGraphic" in2="goo" />
          </filter>
        </defs>
      </svg>

      <div class="bento-grid">
        <div class="bento-hero" id="hero-wrap">
          <canvas id="swarm-canvas"></canvas>
          <div class="hero-copy">
            <div class="ed-kicker">Edición Territorial · Gemelo Digital 2050</div>
            <div class="ed-title">Antofagasta en <em>tiempo vivo</em>: pulso social, clima y futurología</div>
            <div class="ed-sub">Censo 2024 ({pop_2024:,} hab.) · Proyección hoy: {pop_today:,} hab. · Bahía San Jorge · Ollama + Gemini</div>
          </div>
          <div class="gooey-stage" aria-hidden="true">
            <div class="blob b1"></div>
            <div class="blob b2"></div>
            <div class="blob b3"></div>
          </div>
        </div>

        <div class="bento-dem">
          <div>
            <div class="dem-top">
              <span class="dem-label">Salud Democrática</span>
              <span class="dem-date">{date_str}</span>
            </div>
            <div class="dem-big">{democracy_score} <span>/ 100</span></div>
          </div>
          <div class="dem-bars">
            <div>
              <div class="bar-row"><span>Felicidad Ciudadana</span><strong>{happiness_10}/10 ({happiness_pct}%)</strong></div>
              <div class="bar-track"><div class="bar-fill-mint" style="width:{happiness_pct}%;"></div></div>
            </div>
            <div>
              <div class="bar-row"><span>Calidad de Vida Percibida</span><strong>{qol_score}/10</strong></div>
              <div class="bar-track"><div class="bar-fill-gold" style="width:{qol_score * 10}%;"></div></div>
            </div>
          </div>
        </div>

        <div class="deck" id="deck">
          <div class="card c-mint" draggable="true">
            <div class="c-left">
              <div class="k-label">Población Hoy</div>
              <div class="k-val">{pop_today:,}</div>
              <div class="k-sub">El Ancla · CUT 02101</div>
            </div>
            <div class="c-art">{SVG_ANCLA}</div>
          </div>
          <div class="card c-gold" draggable="true">
            <div class="c-left">
              <div class="k-label">Aire & UV ({uv_max})</div>
              <div class="k-val">{tmax_c} °C</div>
              <div class="k-sub">Torre del Reloj · 2050</div>
            </div>
            <div class="c-art">{SVG_RELOJ}</div>
          </div>
          <div class="card c-orchid" draggable="true">
            <div class="c-left">
              <div class="k-label">Bahía San Jorge</div>
              <div class="k-val">{bahia_sst} °C</div>
              <div class="k-sub">La Portada · Marítima</div>
            </div>
            <div class="c-art">{SVG_PORTADA}</div>
          </div>
          <div class="card c-sky" draggable="true">
            <div class="c-left">
              <div class="k-label">Brecha Adaptación</div>
              <div class="k-val">{adaptation_gap_pct}%</div>
              <div class="k-sub">Ruinas de Huanchaca</div>
            </div>
            <div class="c-art">{SVG_HUANCHACA}</div>
          </div>
        </div>
      </div>

      <script>
        (function() {{
          const canvas = document.getElementById('swarm-canvas');
          const wrap = document.getElementById('hero-wrap');
          const ctx = canvas.getContext('2d');
          let w = 0, h = 0;
          const mouse = {{ x: -999, y: -999, active: false }};
          const N = 58;
          const particles = [];

          function resize() {{
            w = canvas.width = wrap.clientWidth;
            h = canvas.height = wrap.clientHeight;
          }}
          resize();
          window.addEventListener('resize', resize);

          const colors = ['rgba(46,242,184,0.75)', 'rgba(255,224,102,0.78)', 'rgba(245,163,255,0.72)'];
          for (let i = 0; i < N; i++) {{
            particles.push({{
              x: Math.random() * (w || 800),
              y: Math.random() * (h || 186),
              vx: (Math.random() - 0.5) * 0.65,
              vy: (Math.random() - 0.5) * 0.65,
              r: 1.5 + Math.random() * 1.7,
              mode: i % 3 === 0 ? -1 : 1,
              color: colors[i % colors.length]
            }});
          }}

          wrap.addEventListener('mousemove', (e) => {{
            const rect = wrap.getBoundingClientRect();
            mouse.x = e.clientX - rect.left;
            mouse.y = e.clientY - rect.top;
            mouse.active = true;
          }});
          wrap.addEventListener('mouseleave', () => {{ mouse.active = false; }});

          const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
          function tick() {{
            ctx.clearRect(0, 0, w, h);
            for (const p of particles) {{
              if (mouse.active && !reduced) {{
                const dx = mouse.x - p.x;
                const dy = mouse.y - p.y;
                const d = Math.hypot(dx, dy);
                if (d < 150 && d > 8) {{
                  const force = p.mode === 1 ? 0.085 : -0.11 * (1 - d / 150);
                  p.vx += (dx / d) * force;
                  p.vy += (dy / d) * force;
                }}
              }}
              p.vx *= 0.96;
              p.vy *= 0.96;
              if (!reduced) {{
                p.x += p.vx + (Math.random() - 0.5) * 0.15;
                p.y += p.vy + (Math.random() - 0.5) * 0.15;
              }}
              if (p.x < 0) p.x = w;
              if (p.x > w) p.x = 0;
              if (p.y < 0) p.y = h;
              if (p.y > h) p.y = 0;

              ctx.fillStyle = p.color;
              const s = p.r * 1.45;
              ctx.beginPath();
              ctx.arc(p.x, p.y - s * 0.85, s * 0.42, 0, Math.PI * 2);
              ctx.fill();
              ctx.beginPath();
              ctx.arc(p.x, p.y + s * 0.55, s * 0.72, Math.PI, 0);
              ctx.closePath();
              ctx.fill();
            }}
            requestAnimationFrame(tick);
          }}
          tick();

          const deck = document.getElementById('deck');
          let dragged = null;
          deck.addEventListener('dragstart', (e) => {{
            const card = e.target.closest('.card');
            if (!card) return;
            dragged = card;
            card.classList.add('dragging');
          }});
          deck.addEventListener('dragend', () => {{
            if (dragged) dragged.classList.remove('dragging');
            dragged = null;
          }});
          deck.addEventListener('dragover', (e) => {{
            e.preventDefault();
            const target = e.target.closest('.card');
            if (!target || !dragged || target === dragged) return;
            const rect = target.getBoundingClientRect();
            const next = (e.clientX - rect.left) > (rect.width / 2);
            deck.insertBefore(dragged, next ? target.nextSibling : target);
          }});
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html, height=332)


def render_living_antofagasta_city(
    manzanas_df,
    happiness_pct: float = 71.4,
    democracy_score: float = 64.5,
    bahia_sst: float = 23.2,
    tmax_c: float = 25.5,
) -> None:
    """Render a living animated simulation on the REAL 3,171 census block coordinates of Antofagasta."""
    import json
    import numpy as np

    # True geographic bounding box with cos(-23.65°) longitude scaling
    lat = manzanas_df["centroid_lat"].to_numpy(dtype=float)
    lon = manzanas_df["centroid_lon"].to_numpy(dtype=float)
    lat_min, lat_max = -23.745, -23.425
    lon_min, lon_max = -70.455, -70.362

    # Normalize to [0, 1] where y=0 is North (top), y=1 is South (bottom)
    nx = np.clip((lon - lon_min) / (lon_max - lon_min), 0.02, 0.98)
    ny = np.clip(1.0 - (lat - lat_min) / (lat_max - lat_min), 0.02, 0.98)

    mz_map = {
        "Norte / La Chimba": 0,
        "Centro-Norte": 1,
        "Centro Histórico": 2,
        "Centro-Sur": 3,
        "Sur / Coviefi-Coloso": 4,
    }
    mz_ids = manzanas_df["macrozona"].map(mz_map).fillna(2).astype(int).to_numpy()
    blocks_payload = json.dumps(
        [[round(float(x), 4), round(float(y), 4), int(m)] for x, y, m in zip(nx, ny, mz_ids)]
    )

    def _norm_pt(pt_lat: float, pt_lon: float) -> tuple[float, float]:
        return (
            round((pt_lon - lon_min) / (lon_max - lon_min), 4),
            round(1.0 - (pt_lat - lat_min) / (lat_max - lat_min), 4),
        )

    real_landmarks = [
        {"name": "La Portada", "xy": _norm_pt(-23.506, -70.427), "color": "#F5A3FF"},
        {"name": "La Chimba", "xy": _norm_pt(-23.553, -70.391), "color": "#2EF2B8"},
        {"name": "Hospital Regional", "xy": _norm_pt(-23.619, -70.383), "color": "#FB7185"},
        {"name": "Plaza Colón & Reloj", "xy": _norm_pt(-23.646, -70.398), "color": "#FFE066"},
        {"name": "Ruinas de Huanchaca", "xy": _norm_pt(-23.681, -70.408), "color": "#67E8F9"},
        {"name": "Caleta Coloso", "xy": _norm_pt(-23.731, -70.436), "color": "#2EF2B8"},
    ]
    landmarks_payload = json.dumps(real_landmarks)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Poppins:wght@400;500;600;700&display=swap');
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: transparent;
          font-family: 'Poppins', sans-serif;
          color: #F8FAFC;
        }}
        .city-shell {{
          position: relative;
          width: 100%;
          height: 460px;
          border-radius: 22px;
          overflow: hidden;
          border: 1px solid rgba(255,255,255,0.10);
          background: #0D131F;
        }}
        canvas {{
          width: 100%;
          height: 100%;
          display: block;
        }}
        .hud-top {{
          position: absolute;
          top: 12px;
          left: 16px;
          right: 16px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          pointer-events: none;
          gap: 10px;
          flex-wrap: wrap;
        }}
        .hud-badge {{
          background: rgba(13, 19, 31, 0.88);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(255,255,255,0.12);
          border-radius: 12px;
          padding: 8px 14px;
          font-size: 12px;
          pointer-events: auto;
        }}
        .hud-title {{
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: 21px;
          color: #FFFFFF;
        }}
        .hud-controls {{
          display: flex;
          gap: 8px;
          pointer-events: auto;
        }}
        .btn-hud {{
          background: rgba(28, 28, 28, 0.92);
          color: #E5E5E5;
          border: 1px solid rgba(255,255,255,0.14);
          border-radius: 10px;
          padding: 6px 12px;
          font-size: 11.5px;
          font-weight: 600;
          cursor: pointer;
          font-family: 'Poppins', sans-serif;
        }}
        .btn-hud.active {{
          background: #FFE066;
          color: #111827;
          border-color: #FFE066;
        }}
        .hud-legend {{
          position: absolute;
          bottom: 12px;
          left: 16px;
          right: 16px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          background: rgba(13, 19, 31, 0.90);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(255,255,255,0.10);
          border-radius: 12px;
          padding: 8px 14px;
          font-size: 11.5px;
          flex-wrap: wrap;
          gap: 8px;
        }}
        .leg-items {{
          display: flex;
          gap: 14px;
          flex-wrap: wrap;
          align-items: center;
        }}
        .leg-dot {{
          display: inline-block;
          width: 9px;
          height: 9px;
          border-radius: 50%;
          margin-right: 5px;
        }}
      </style>
    </head>
    <body>
      <div class="city-shell">
        <canvas id="city-canvas"></canvas>
        <div class="hud-top">
          <div class="hud-badge">
            <div class="hud-title">Antofagasta Real · Vista Costera Panorámica (3.171 Manzanas)</div>
            <div style="color:#94A3B8;font-size:11px;">← Norte (La Portada) · Sur (Coloso) → &nbsp;|&nbsp; ↑ Cerros · ↓ Bahía San Jorge ({bahia_sst} °C)</div>
          </div>
          <div class="hud-controls">
            <button class="btn-hud" onclick="togglePause(this)">⏸ Pausa</button>
          </div>
        </div>
        <div class="hud-legend">
          <div class="leg-items">
            <strong style="color:#CBD5E1;">Color de cada persona:</strong>
            <span><i class="leg-dot" style="background:#2EF2B8;"></i>Feliz / Bienestar ({happiness_pct}%)</span>
            <span><i class="leg-dot" style="background:#FFE066;"></i>Participación Cívica (Salud Dem.: {democracy_score}/100)</span>
            <span><i class="leg-dot" style="background:#F5A3FF;"></i>Demanda Social</span>
            <span><i class="leg-dot" style="background:#FB7185;"></i>Estrés Crítico</span>
          </div>
          <span style="color:#94A3B8;">Escala: 1s = 2 min · Velocidad Censo 2024 (Auto 32 · Bus 18 · Peatón/Bici 8 km/h) · Flujo por tierra</span>
        </div>
      </div>

      <script>
        (function() {{
          const blocks = {blocks_payload};
          const landmarks = {landmarks_payload};
          const canvas = document.getElementById('city-canvas');
          const ctx = canvas.getContext('2d');
          let w = 0, h = 0;
          let paused = false;
          let t = 0;
          const mouse = {{ x: -999, y: -999, active: false }};

          function resize() {{
            w = canvas.width = canvas.parentElement.clientWidth;
            h = canvas.height = canvas.parentElement.clientHeight;
          }}
          resize();
          window.addEventListener('resize', resize);

          canvas.addEventListener('mousemove', (e) => {{
            const r = canvas.getBoundingClientRect();
            mouse.x = e.clientX - r.left;
            mouse.y = e.clientY - r.top;
            mouse.active = true;
          }});
          canvas.addEventListener('mouseleave', () => {{ mouse.active = false; }});

          window.togglePause = function(btn) {{
            paused = !paused;
            btn.textContent = paused ? '▶ Reanudar' : '⏸ Pausa';
          }};

          // Horizontal coastal projection:
          // ny (0=North .. 1=South) -> X axis (Left=North/La Portada .. Right=South/Coloso)
          // nx (0=West/Sea .. 1=East/Hills) -> Y axis (Bottom=Bahía San Jorge .. Top=Cordillera)
          function toScreen(nx, ny) {{
            const padX = 48;
            const mapW = w - padX * 2;
            const mapH = h - 145;
            const sx = padX + ny * mapW;
            const sy = 76 + (1.0 - nx) * mapH;
            return [sx, sy];
          }}

          // Build western coastline boundary from REAL census blocks (20 N-S slices)
          // so citizens NEVER walk across Bahía San Jorge water
          const SLICES = 20;
          const coastMinX = new Array(SLICES).fill(0.95);
          for (const b of blocks) {{
            const s = Math.min(SLICES - 1, Math.max(0, Math.floor(b[1] * SLICES)));
            if (b[0] < coastMinX[s]) coastMinX[s] = b[0];
          }}
          function minLandX(ny) {{
            const s = Math.min(SLICES - 1, Math.max(0, Math.floor(ny * SLICES)));
            return coastMinX[s];
          }}

          // Pick a nearby destination block along the urban corridor (no cross-bay shortcuts)
          function pickNearbyBlock(curNy) {{
            const nearby = blocks.filter((b) => Math.abs(b[1] - curNy) < 0.14);
            const pool = nearby.length > 10 ? nearby : blocks;
            return pool[Math.floor(Math.random() * pool.length)];
          }}

          // Spawn 180 citizens with calm, readable speeds (1s = 2 min at 60 fps):
          // Bus (52%, 18 km/h -> ~0.00029 norm/frame)
          // Car (24%, 32 km/h -> ~0.00052 norm/frame)
          // Walk/Bike (24%, 8 km/h -> ~0.00013 norm/frame)
          const moodColors = ['#2EF2B8', '#2EF2B8', '#FFE066', '#F5A3FF', '#FB7185'];
          const citizens = Array.from({{ length: 180 }}, (_, i) => {{
            const b1 = blocks[Math.floor(Math.random() * blocks.length)];
            const b2 = pickNearbyBlock(b1[1]);
            const rMode = Math.random();
            const modeSpeed = rMode < 0.52 ? 0.00029 : (rMode < 0.76 ? 0.00052 : 0.00013);
            return {{
              nx: b1[0], ny: b1[1],
              tx: b2[0], ty: b2[1],
              speed: modeSpeed * (0.85 + Math.random() * 0.30),
              size: 2.3 + Math.random() * 1.2,
              color: moodColors[i % moodColors.length]
            }};
          }});

          function drawCity() {{
            t += 0.02;
            ctx.clearRect(0, 0, w, h);

            // Bahía San Jorge (Bottom / West Ocean) -> Cordillera (Top / East)
            const seaGrad = ctx.createLinearGradient(0, h, 0, 0);
            seaGrad.addColorStop(0, '#071526');
            seaGrad.addColorStop(0.36, '#0B1D33');
            seaGrad.addColorStop(0.55, '#121826');
            seaGrad.addColorStop(1, '#1A181B');
            ctx.fillStyle = seaGrad;
            ctx.fillRect(0, 0, w, h);

            // Subtle ocean wave lines along Bahía San Jorge (bottom strip)
            ctx.strokeStyle = 'rgba(46, 242, 184, 0.11)';
            ctx.lineWidth = 1;
            for (let row = 0; row < 5; row++) {{
              const wy = h - 68 - row * 18 + Math.sin(t + row) * 2.5;
              ctx.beginPath();
              ctx.moveTo(30, wy);
              ctx.quadraticCurveTo(w * 0.5, wy + Math.cos(t + row) * 8, w - 30, wy);
              ctx.stroke();
            }}

            // 1. Draw ALL 3,171 REAL Antofagasta census blocks in neutral blueprint slate
            // so citizen mood colors stand out with zero ambiguity
            ctx.fillStyle = 'rgba(148, 163, 184, 0.28)';
            for (let i = 0; i < blocks.length; i++) {{
              const b = blocks[i];
              const [bx, by] = toScreen(b[0], b[1]);
              ctx.fillRect(bx - 1.3, by - 1.3, 2.6, 2.6);
            }}

            // 2. Real Antofagasta Landmarks
            for (const lm of landmarks) {{
              const [lx, ly] = toScreen(lm.xy[0], lm.xy[1]);
              const pulse = 7 + Math.sin(t * 2) * 2.5;
              ctx.beginPath();
              ctx.arc(lx, ly, pulse, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(255,255,255,0.10)';
              ctx.fill();

              ctx.beginPath();
              ctx.arc(lx, ly, 3.5, 0, Math.PI * 2);
              ctx.fillStyle = '#E2E8F0';
              ctx.fill();

              ctx.font = '600 10.5px Poppins, sans-serif';
              ctx.fillStyle = '#CBD5E1';
              ctx.fillText(lm.name, lx + 7, ly - 6);
            }}

            // 3. Move & draw 180 citizens (colored strictly by wellbeing / civic mood)
            for (const c of citizens) {{
              if (!paused) {{
                const dx = c.tx - c.nx;
                const dy = c.ty - c.ny;
                const dist = Math.hypot(dx, dy);
                if (dist < 0.012) {{
                  const nextB = pickNearbyBlock(c.ny);
                  c.tx = nextB[0];
                  c.ty = nextB[1];
                }} else {{
                  c.nx += (dx / dist) * c.speed;
                  c.ny += (dy / dist) * c.speed;
                  const floorX = minLandX(c.ny);
                  if (c.nx < floorX) c.nx = floorX + 0.005;
                }}

                if (mouse.active) {{
                  const [px, py] = toScreen(c.nx, c.ny);
                  const mdx = mouse.x - px, mdy = mouse.y - py;
                  const md = Math.hypot(mdx, mdy);
                  if (md < 85 && md > 6) {{
                    c.nx += (mdy / md) * -0.0014;
                    c.ny += (mdx / md) * 0.0014;
                  }}
                }}
              }}

              const [px, py] = toScreen(c.nx, c.ny);
              ctx.fillStyle = c.color;
              ctx.beginPath();
              ctx.arc(px, py - c.size * 0.85, c.size * 0.45, 0, Math.PI * 2);
              ctx.fill();
              ctx.beginPath();
              ctx.arc(px, py + c.size * 0.5, c.size * 0.72, Math.PI, 0);
              ctx.closePath();
              ctx.fill();
            }}

            requestAnimationFrame(drawCity);
          }}
          drawCity();
        }})();
      </script>
    </body>
    </html>
    """
    components.html(html, height=472)
