"""Modern interactive visual components for IAntofagasta:
- Pinned Scroll Header (sticky backdrop-blurred telemetry bar)
- Gooey Blob + Cursor Swarm Hero (Figma #1C1C1C card + #2EF2B8 / #FFE066 / #F5A3FF)
- Draggable Figma-style Vibrant KPI Cards with custom SVG Antofagasta Landmarks
  (Ancla de Antofagasta, Torre del Reloj, La Portada, Ruinas de Huanchaca) + Ink Fill
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components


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


def render_gooey_cursor_hero() -> None:
    """Render compact interactive Hero with SVG Gooey Blob + Cursor Swarm particle field."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
          background: transparent;
          font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
          overflow: hidden;
          color: #FFFFFF;
        }
        .hero-wrap {
          position: relative;
          width: 100%;
          height: 142px;
          border-radius: 20px;
          background: radial-gradient(circle at 15% 50%, rgba(46,242,184,0.10), rgba(28,28,28,0.98) 58%);
          border: 1px solid rgba(255,255,255,0.08);
          overflow: hidden;
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 0 28px;
        }
        #swarm-canvas {
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
        }
        .gooey-stage {
          position: relative;
          width: 190px;
          height: 120px;
          filter: url(#ia-gooey);
          flex-shrink: 0;
          pointer-events: none;
        }
        .blob {
          position: absolute;
          border-radius: 50%;
          will-change: transform;
        }
        .b1 {
          width: 64px; height: 64px;
          background: #2EF2B8;
          left: 34px; top: 28px;
          animation: orbit1 7s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite alternate;
        }
        .b2 {
          width: 46px; height: 46px;
          background: #FFE066;
          left: 88px; top: 38px;
          animation: orbit2 5.5s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite alternate;
        }
        .b3 {
          width: 32px; height: 32px;
          background: #F5A3FF;
          left: 68px; top: 20px;
          animation: orbit3 6.2s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite alternate;
        }
        @keyframes orbit1 {
          0% { transform: translate(0px, 0px) scale(1); }
          100% { transform: translate(22px, -8px) scale(1.08); }
        }
        @keyframes orbit2 {
          0% { transform: translate(0px, 0px) scale(1); }
          100% { transform: translate(-24px, 10px) scale(0.94); }
        }
        @keyframes orbit3 {
          0% { transform: translate(0px, 0px) scale(1); }
          100% { transform: translate(10px, 24px) scale(1.12); }
        }
        .hero-copy {
          position: relative;
          z-index: 2;
          max-width: 72%;
        }
        .hero-kicker {
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.10em;
          text-transform: uppercase;
          color: #2EF2B8;
          margin-bottom: 5px;
        }
        .hero-title {
          font-size: 20px;
          font-weight: 700;
          line-height: 1.25;
          color: #FFFFFF;
        }
        .hero-sub {
          margin-top: 5px;
          font-size: 12.5px;
          color: #A3A3A3;
        }
        @media (prefers-reduced-motion: reduce) {
          .blob { animation: none !important; }
        }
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

      <div class="hero-wrap" id="hero-wrap">
        <canvas id="swarm-canvas"></canvas>
        <div class="hero-copy">
          <div class="hero-kicker">Gemelo Digital Urbano · Horizonte 2050</div>
          <div class="hero-title">Inteligencia Territorial, Social y Prospectiva de Antofagasta</div>
          <div class="hero-sub">Censo 2024 (401.096 hab.) · Bahía San Jorge · Microsimulación IPF · Ollama + Gemini</div>
        </div>
        <div class="gooey-stage" aria-hidden="true">
          <div class="blob b1"></div>
          <div class="blob b2"></div>
          <div class="blob b3"></div>
        </div>
      </div>

      <script>
        (function() {
          const canvas = document.getElementById('swarm-canvas');
          const wrap = document.getElementById('hero-wrap');
          const ctx = canvas.getContext('2d');
          let w = 0, h = 0;
          const mouse = { x: -999, y: -999, active: false };
          const N = 58;
          const particles = [];

          function resize() {
            w = canvas.width = wrap.clientWidth;
            h = canvas.height = wrap.clientHeight;
          }
          resize();
          window.addEventListener('resize', resize);

          const colors = ['rgba(46,242,184,0.75)', 'rgba(255,224,102,0.78)', 'rgba(245,163,255,0.72)'];
          for (let i = 0; i < N; i++) {
            particles.push({
              x: Math.random() * (w || 800),
              y: Math.random() * (h || 142),
              vx: (Math.random() - 0.5) * 0.65,
              vy: (Math.random() - 0.5) * 0.65,
              r: 1.5 + Math.random() * 1.7,
              mode: i % 3 === 0 ? -1 : 1, // 1: atracción, -1: repulsión
              color: colors[i % colors.length]
            });
          }

          wrap.addEventListener('mousemove', (e) => {
            const rect = wrap.getBoundingClientRect();
            mouse.x = e.clientX - rect.left;
            mouse.y = e.clientY - rect.top;
            mouse.active = true;
          });
          wrap.addEventListener('mouseleave', () => { mouse.active = false; });

          const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
          function tick() {
            ctx.clearRect(0, 0, w, h);
            for (const p of particles) {
              if (mouse.active && !reduced) {
                const dx = mouse.x - p.x;
                const dy = mouse.y - p.y;
                const d = Math.hypot(dx, dy);
                if (d < 150 && d > 8) {
                  const force = p.mode === 1 ? 0.085 : -0.11 * (1 - d / 150);
                  p.vx += (dx / d) * force;
                  p.vy += (dy / d) * force;
                }
              }
              p.vx *= 0.96;
              p.vy *= 0.96;
              if (!reduced) {
                p.x += p.vx + (Math.random() - 0.5) * 0.15;
                p.y += p.vy + (Math.random() - 0.5) * 0.15;
              }
              if (p.x < 0) p.x = w;
              if (p.x > w) p.x = 0;
              if (p.y < 0) p.y = h;
              if (p.y > h) p.y = 0;

              ctx.fillStyle = p.color;
              // Tiny citizen silhouette (head + shoulders)
              const s = p.r * 1.45;
              ctx.beginPath();
              ctx.arc(p.x, p.y - s * 0.85, s * 0.42, 0, Math.PI * 2);
              ctx.fill();
              ctx.beginPath();
              ctx.arc(p.x, p.y + s * 0.55, s * 0.72, Math.PI, 0);
              ctx.closePath();
              ctx.fill();
            }
            requestAnimationFrame(tick);
          }
          tick();
        })();
      </script>
    </body>
    </html>
    """
    components.html(html, height=154)


# Custom SVG Landmark Illustrations for Antofagasta
SVG_ANCLA = """
<svg viewBox="0 0 90 90" width="84" height="84" fill="none" xmlns="http://www.w3.org/2000/svg">
  <circle cx="45" cy="18" r="7" stroke="#0F172A" stroke-width="4.5" fill="rgba(255,255,255,0.35)"/>
  <path d="M45 25V72" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/>
  <path d="M29 36H61" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/>
  <path d="M20 53C22 66 32 74 45 74C58 74 68 66 70 53" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/>
  <path d="M16 57L20 50L27 55" stroke="#0F172A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M74 57L70 50L63 55" stroke="#0F172A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

SVG_RELOJ = """
<svg viewBox="0 0 90 90" width="84" height="84" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M35 20L45 8L55 20H35Z" fill="#0F172A"/>
  <rect x="31" y="20" width="28" height="58" rx="4" fill="rgba(255,255,255,0.45)" stroke="#0F172A" stroke-width="3.5"/>
  <circle cx="45" cy="39" r="10" fill="#FFFBEB" stroke="#0F172A" stroke-width="3"/>
  <path d="M45 39L41 33M45 39L51 42" stroke="#D97706" stroke-width="2.8" stroke-linecap="round"/>
  <rect x="39" y="56" width="12" height="22" rx="6" fill="#0F172A" opacity="0.8"/>
</svg>
"""

SVG_PORTADA = """
<svg viewBox="0 0 96 90" width="88" height="84" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 72C26 67 68 67 86 72" stroke="#0F172A" stroke-width="3.5" stroke-linecap="round"/>
  <path d="M16 70L24 24L42 18L76 22L82 70H62C60 50 53 42 46 42C39 42 33 50 32 70H16Z"
        fill="rgba(255,255,255,0.42)" stroke="#0F172A" stroke-width="3.5" stroke-linejoin="round"/>
  <path d="M22 79C36 75 60 75 78 79" stroke="#0F172A" stroke-width="2.5" stroke-linecap="round" opacity="0.65"/>
</svg>
"""

SVG_HUANCHACA = """
<svg viewBox="0 0 96 90" width="88" height="84" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 74H84" stroke="#0F172A" stroke-width="4" stroke-linecap="round"/>
  <path d="M16 74V46H30V74M35 74V34H53V74M58 74V44H80V74"
        fill="rgba(255,255,255,0.42)" stroke="#0F172A" stroke-width="3.2" stroke-linejoin="round"/>
  <path d="M40 74V57C40 53 48 53 48 57V74" fill="#0F172A" opacity="0.8"/>
  <path d="M65 74V58C65 55 73 55 73 58V74" fill="#0F172A" opacity="0.8"/>
</svg>
"""


def render_draggable_kpi_deck(
    pop_2024: int,
    bahia_sst: float,
    tmax_c: float,
    uv_max: float,
    adaptation_gap_pct: float,
) -> None:
    """Render Figma-inspired vibrant Draggable Cards with Antofagasta SVG landmarks + Ink Fill."""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&display=swap');
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: transparent;
          font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif;
          padding: 4px 2px;
        }}
        .deck-header {{
          font-size: 11px;
          color: #A3A3A3;
          margin-bottom: 10px;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }}
        .deck {{
          display: grid;
          grid-template-columns: repeat(4, minmax(180px, 1fr));
          gap: 14px;
        }}
        .card {{
          position: relative;
          overflow: hidden;
          border-radius: 22px;
          padding: 16px 18px;
          height: 126px;
          cursor: grab;
          user-select: none;
          display: flex;
          justify-content: space-between;
          align-items: center;
          box-shadow: 0 12px 24px rgba(0,0,0,0.28);
          transition: transform 180ms cubic-bezier(0.23, 1, 0.32, 1), box-shadow 180ms cubic-bezier(0.23, 1, 0.32, 1);
        }}
        .c-mint {{ background: linear-gradient(135deg, #2EF2B8 0%, #19D8A2 100%); color: #0F172A; }}
        .c-gold {{ background: linear-gradient(135deg, #FFE066 0%, #F5CE42 100%); color: #0F172A; }}
        .c-orchid {{ background: linear-gradient(135deg, #F5A3FF 0%, #DF84F5 100%); color: #0F172A; }}
        .c-sky {{ background: linear-gradient(135deg, #67E8F9 0%, #38BDF8 100%); color: #0F172A; }}

        /* Ink Fill shimmer on hover */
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
        .card:hover::before {{
          transform: scaleX(1);
        }}
        .card:hover {{
          transform: translateY(-3px);
          box-shadow: 0 16px 30px rgba(0,0,0,0.38);
        }}
        .card:active {{
          cursor: grabbing;
          transform: scale(0.97) rotate(-1deg);
        }}
        .card.dragging {{
          opacity: 0.45;
          outline: 2px dashed #FFFFFF;
        }}
        .c-left {{
          position: relative;
          z-index: 2;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          height: 100%;
        }}
        .k-label {{
          font-size: 12px;
          font-weight: 600;
          opacity: 0.85;
        }}
        .k-val {{
          font-size: 26px;
          font-weight: 700;
          line-height: 1.1;
          font-variant-numeric: tabular-nums;
        }}
        .k-sub {{
          font-size: 11px;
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
        .card:hover .c-art {{
          transform: scale(1.06) translateY(-2px);
        }}
      </style>
    </head>
    <body>
      <div class="deck-header">
        <span>🖐️ <strong>Iconos de Antofagasta · Tarjetas Arrastrables</strong> (Ancla · Torre del Reloj · La Portada · Huanchaca)</span>
        <span>Censo 2024 · Open-Meteo · OSM</span>
      </div>
      <div class="deck" id="deck">
        <div class="card c-mint" draggable="true">
          <div class="c-left">
            <div class="k-label">Población Censo 2024</div>
            <div class="k-val">{pop_2024:,}</div>
            <div class="k-sub">El Ancla · CUT 02101</div>
          </div>
          <div class="c-art">{SVG_ANCLA}</div>
        </div>
        <div class="card c-gold" draggable="true">
          <div class="c-left">
            <div class="k-label">Temp. Aire & UV ({uv_max})</div>
            <div class="k-val">{tmax_c} °C</div>
            <div class="k-sub">Torre del Reloj · 2050</div>
          </div>
          <div class="c-art">{SVG_RELOJ}</div>
        </div>
        <div class="card c-orchid" draggable="true">
          <div class="c-left">
            <div class="k-label">Bahía San Jorge (SST)</div>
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

      <script>
        (function() {{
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
    components.html(html, height=166)
