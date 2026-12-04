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
    happiness_pct: float = 71.4,
    democracy_score: float = 64.5,
    bahia_sst: float = 23.2,
    tmax_c: float = 25.5,
) -> None:
    """Render an interactive, living animated simulation of Antofagasta city with citizens moving."""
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
          height: 450px;
          border-radius: 22px;
          overflow: hidden;
          border: 1px solid rgba(255,255,255,0.10);
          background: #121620;
        }}
        canvas {{
          width: 100%;
          height: 100%;
          display: block;
        }}
        .hud-top {{
          position: absolute;
          top: 14px;
          left: 16px;
          right: 16px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          pointer-events: none;
        }}
        .hud-badge {{
          background: rgba(18, 22, 32, 0.82);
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
          background: rgba(28, 28, 28, 0.90);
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
          bottom: 14px;
          left: 16px;
          right: 16px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          background: rgba(18, 22, 32, 0.84);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(255,255,255,0.10);
          border-radius: 12px;
          padding: 8px 14px;
          font-size: 11.5px;
        }}
        .leg-items {{
          display: flex;
          gap: 16px;
          flex-wrap: wrap;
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
            <div class="hud-title">Antofagasta Viva · Flujo Ciudadano en Tiempo Real</div>
            <div style="color:#94A3B8;font-size:11px;">Bahía San Jorge ({bahia_sst} °C) ⇄ Borde Costero ⇄ Cordillera de la Costa ({tmax_c} °C)</div>
          </div>
          <div class="hud-controls">
            <button class="btn-hud active" onclick="setMode('morning', this)">Mañana</button>
            <button class="btn-hud" onclick="setMode('noon', this)">Mediodía</button>
            <button class="btn-hud" onclick="setMode('evening', this)">Tarde</button>
            <button class="btn-hud" onclick="togglePause(this)">⏸ Pausa</button>
          </div>
        </div>
        <div class="hud-legend">
          <div class="leg-items">
            <span><i class="leg-dot" style="background:#2EF2B8;"></i>Feliz / Bienestar ({happiness_pct}%)</span>
            <span><i class="leg-dot" style="background:#FFE066;"></i>Participación Cívica (Salud Dem.: {democracy_score}/100)</span>
            <span><i class="leg-dot" style="background:#F5A3FF;"></i>Demanda Social / Servicios</span>
            <span><i class="leg-dot" style="background:#FB7185;"></i>Estrés Urbano / Crítico</span>
          </div>
          <span style="color:#94A3B8;">120 agentes animados · Arrastra el mouse para interactuar</span>
        </div>
      </div>

      <script>
        (function() {{
          const canvas = document.getElementById('city-canvas');
          const ctx = canvas.getContext('2d');
          let w = 0, h = 0;
          let paused = false;
          let timePhase = 'morning';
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

          window.setMode = function(m, btn) {{
            timePhase = m;
            document.querySelectorAll('.hud-controls .btn-hud').forEach((b, idx) => {{
              if (idx < 3) b.classList.remove('active');
            }});
            btn.classList.add('active');
          }};
          window.togglePause = function(btn) {{
            paused = !paused;
            btn.textContent = paused ? '▶ Reanudar' : '⏸ Pausa';
          }};

          // 120 simulated citizens moving along Antofagasta's N-S coastal strip & E-W hills
          const moodColors = ['#2EF2B8', '#2EF2B8', '#FFE066', '#F5A3FF', '#FB7185'];
          const citizens = Array.from({{ length: 120 }}, (_, i) => {{
            const lane = Math.random(); // 0=costanera, 1=cerros
            return {{
              x: 0.24 + lane * 0.56, // normalized [0..1] across city width
              y: 0.14 + Math.random() * 0.72,
              vy: (Math.random() > 0.5 ? 1 : -1) * (0.0007 + Math.random() * 0.0014),
              vx: (Math.random() - 0.5) * 0.0005,
              size: 2.2 + Math.random() * 1.4,
              color: moodColors[i % moodColors.length],
              sector: lane < 0.35 ? 'costa' : (lane < 0.7 ? 'planicie' : 'alto')
            }};
          }});

          const landmarks = [
            {{ name: 'La Portada', x: 0.18, y: 0.18, color: '#F5A3FF' }},
            {{ name: 'La Chimba / Norte', x: 0.44, y: 0.22, color: '#2EF2B8' }},
            {{ name: 'Plaza Colón & Reloj', x: 0.36, y: 0.48, color: '#FFE066' }},
            {{ name: 'Hospital / Centro-Norte', x: 0.62, y: 0.36, color: '#FB7185' }},
            {{ name: 'Huanchaca & Sur', x: 0.48, y: 0.76, color: '#67E8F9' }}
          ];

          function drawCity() {{
            t += 0.02;
            ctx.clearRect(0, 0, w, h);

            // 1. Bahía San Jorge (Pacific Ocean on West/Left)
            const seaGrad = ctx.createLinearGradient(0, 0, w * 0.26, 0);
            seaGrad.addColorStop(0, '#071526');
            seaGrad.addColorStop(1, '#0F2942');
            ctx.fillStyle = seaGrad;
            ctx.fillRect(0, 0, w * 0.26, h);

            // Animated ocean waves
            ctx.strokeStyle = 'rgba(46, 242, 184, 0.16)';
            ctx.lineWidth = 1.2;
            for (let row = 0; row < 12; row++) {{
              const wy = (h / 12) * row + Math.sin(t + row) * 4;
              ctx.beginPath();
              ctx.moveTo(w * 0.03, wy);
              ctx.quadraticCurveTo(w * 0.12, wy + Math.cos(t + row) * 6, w * 0.22, wy);
              ctx.stroke();
            }}

            // 2. Urban strip & Cordillera de la Costa (East/Right)
            const landGrad = ctx.createLinearGradient(w * 0.22, 0, w, 0);
            landGrad.addColorStop(0, '#181E2B');
            landGrad.addColorStop(0.65, '#1B202C');
            landGrad.addColorStop(1, '#261F1E');
            ctx.fillStyle = landGrad;
            ctx.beginPath();
            ctx.moveTo(w * 0.23, 0);
            for (let y = 0; y <= h; y += 20) {{
              const coastX = w * (0.23 + 0.025 * Math.sin(y * 0.012));
              ctx.lineTo(coastX, y);
            }}
            ctx.lineTo(w, h);
            ctx.lineTo(w, 0);
            ctx.closePath();
            ctx.fill();

            // 3. Main North-South Arteries (Costanera, Av. Argentina/PAC, Circunvalación)
            ctx.strokeStyle = 'rgba(255,255,255,0.08)';
            ctx.lineWidth = 2;
            [0.29, 0.45, 0.62, 0.77].forEach((ax) => {{
              ctx.beginPath();
              ctx.moveTo(w * ax, h * 0.08);
              ctx.lineTo(w * (ax + 0.02), h * 0.92);
              ctx.stroke();
            }});
            // East-West streets
            ctx.lineWidth = 1;
            for (let sy = 0.18; sy <= 0.85; sy += 0.11) {{
              ctx.beginPath();
              ctx.moveTo(w * 0.25, h * sy);
              ctx.lineTo(w * 0.85, h * sy);
              ctx.stroke();
            }}

            // 4. Landmark Nodes (pulsing beacons)
            for (const lm of landmarks) {{
              const lx = w * lm.x;
              const ly = h * lm.y;
              const pulse = 8 + Math.sin(t * 2) * 3;
              ctx.beginPath();
              ctx.arc(lx, ly, pulse, 0, Math.PI * 2);
              ctx.fillStyle = lm.color + '26';
              ctx.fill();

              ctx.beginPath();
              ctx.arc(lx, ly, 4.5, 0, Math.PI * 2);
              ctx.fillStyle = lm.color;
              ctx.fill();

              ctx.font = '600 11px Poppins, sans-serif';
              ctx.fillStyle = '#E2E8F0';
              ctx.fillText(lm.name, lx + 10, ly + 4);
            }}

            // 5. Update & draw 120 moving citizens
            const speedMult = timePhase === 'noon' ? 1.5 : (timePhase === 'evening' ? 0.85 : 1.15);
            for (const c of citizens) {{
              if (!paused) {{
                c.y += c.vy * speedMult;
                c.x += c.vx * speedMult;
                if (timePhase === 'evening' && c.x > 0.30) {{
                  c.x -= 0.00025; // evening flow toward coastal promenade
                }}
                if (c.y < 0.12 || c.y > 0.88) c.vy *= -1;
                if (c.x < 0.25 || c.x > 0.83) c.vx *= -1;

                if (mouse.active) {{
                  const cx = c.x * w, cy = c.y * h;
                  const dx = mouse.x - cx, dy = mouse.y - cy;
                  const d = Math.hypot(dx, dy);
                  if (d < 90 && d > 6) {{
                    c.x += (dx / d) * 0.0012;
                    c.y += (dy / d) * 0.0012;
                  }}
                }}
              }}

              const px = c.x * w;
              const py = c.y * h;
              ctx.fillStyle = c.color;
              ctx.beginPath();
              ctx.arc(px, py - c.size * 0.9, c.size * 0.45, 0, Math.PI * 2);
              ctx.fill();
              ctx.beginPath();
              ctx.arc(px, py + c.size * 0.5, c.size * 0.75, Math.PI, 0);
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
    components.html(html, height=462)
