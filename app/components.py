"""Modern interactive visual components for IAntofagasta:
- Gooey Blob (SVG metaball filter) + Cursor Swarm (ambient pointer-reactive canvas)
- Pinned Scroll Header (sticky backdrop-blurred telemetry bar + scroll progress)
- Draggable Cards (interactive reorderable KPI deck with Ink Fill hover)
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
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
          background: transparent;
          font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
          overflow: hidden;
          color: #F8FAFC;
        }
        .hero-wrap {
          position: relative;
          width: 100%;
          height: 150px;
          border-radius: 16px;
          background: radial-gradient(circle at 18% 50%, rgba(34,211,238,0.10), rgba(18,24,38,0.92) 60%);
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
          width: 66px; height: 66px;
          background: #22D3EE;
          left: 34px; top: 28px;
          animation: orbit1 7s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite alternate;
        }
        .b2 {
          width: 46px; height: 46px;
          background: #0EA5E9;
          left: 88px; top: 38px;
          animation: orbit2 5.5s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite alternate;
        }
        .b3 {
          width: 30px; height: 30px;
          background: #F59E0B;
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
          color: #22D3EE;
          margin-bottom: 6px;
        }
        .hero-title {
          font-size: 20px;
          font-weight: 700;
          line-height: 1.25;
          color: #F8FAFC;
        }
        .hero-sub {
          margin-top: 6px;
          font-size: 13px;
          color: #94A3B8;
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
          const N = 26;
          const particles = [];

          function resize() {
            w = canvas.width = wrap.clientWidth;
            h = canvas.height = wrap.clientHeight;
          }
          resize();
          window.addEventListener('resize', resize);

          for (let i = 0; i < N; i++) {
            particles.push({
              x: Math.random() * (w || 800),
              y: Math.random() * (h || 150),
              vx: (Math.random() - 0.5) * 0.6,
              vy: (Math.random() - 0.5) * 0.6,
              r: 1.6 + Math.random() * 1.8,
              color: i % 5 === 0 ? 'rgba(245,158,11,0.75)' : 'rgba(34,211,238,0.65)'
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
                if (d < 140 && d > 8) {
                  p.vx += (dx / d) * 0.08;
                  p.vy += (dy / d) * 0.08;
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

              ctx.beginPath();
              ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
              ctx.fillStyle = p.color;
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
    components.html(html, height=162)


def render_draggable_kpi_deck(
    pop_2024: int,
    bahia_sst: float,
    tmax_c: float,
    uv_max: float,
    adaptation_gap_pct: float,
) -> None:
    """Render interactive Draggable Cards with Ink Fill hover for key Antofagasta indicators."""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: transparent;
          font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
          color: #F8FAFC;
          padding: 4px 2px;
        }}
        .deck-header {{
          font-size: 11px;
          color: #94A3B8;
          margin-bottom: 8px;
          display: flex;
          justify-content: space-between;
        }}
        .deck {{
          display: grid;
          grid-template-columns: repeat(5, minmax(130px, 1fr));
          gap: 10px;
        }}
        .card {{
          position: relative;
          overflow: hidden;
          background: #121826;
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 12px;
          padding: 12px 14px;
          cursor: grab;
          user-select: none;
          transition: transform 180ms cubic-bezier(0.23, 1, 0.32, 1), border-color 180ms cubic-bezier(0.23, 1, 0.32, 1);
        }}
        /* Ink Fill sweep on hover */
        .card::before {{
          content: "";
          position: absolute;
          inset: 0;
          background: linear-gradient(120deg, rgba(34,211,238,0.14), rgba(245,158,11,0.08));
          transform: scaleX(0);
          transform-origin: left center;
          transition: transform 260ms cubic-bezier(0.23, 1, 0.32, 1);
          pointer-events: none;
        }}
        .card:hover::before {{
          transform: scaleX(1);
        }}
        .card:hover {{
          border-color: rgba(34,211,238,0.45);
          transform: translateY(-2px);
        }}
        .card:active {{
          cursor: grabbing;
          transform: scale(0.97) rotate(-1deg);
        }}
        .card.dragging {{
          opacity: 0.45;
          border-style: dashed;
          border-color: #22D3EE;
        }}
        .k-label {{
          position: relative;
          font-size: 11px;
          font-weight: 500;
          color: #94A3B8;
          margin-bottom: 4px;
        }}
        .k-val {{
          position: relative;
          font-size: 20px;
          font-weight: 700;
          font-variant-numeric: tabular-nums;
          color: #F8FAFC;
        }}
        .k-sub {{
          position: relative;
          font-size: 10px;
          color: #22D3EE;
          margin-top: 3px;
        }}
      </style>
    </head>
    <body>
      <div class="deck-header">
        <span>🖐️ <strong>Mazo Táctil Arrastrable</strong> — Arrastra cualquier tarjeta para priorizar tus indicadores</span>
        <span>Fuente: Censo 2024 · Open-Meteo · OSM</span>
      </div>
      <div class="deck" id="deck">
        <div class="card" draggable="true">
          <div class="k-label">Población Censo 2024</div>
          <div class="k-val">{pop_2024:,}</div>
          <div class="k-sub">Comuna CUT 02101</div>
        </div>
        <div class="card" draggable="true">
          <div class="k-label">Temp. Bahía San Jorge</div>
          <div class="k-val">{bahia_sst} °C</div>
          <div class="k-sub">SST Marítima</div>
        </div>
        <div class="card" draggable="true">
          <div class="k-label">Temp. Aire Urbano</div>
          <div class="k-val">{tmax_c} °C</div>
          <div class="k-sub">Máxima Media</div>
        </div>
        <div class="card" draggable="true">
          <div class="k-label">Índice UV Máximo</div>
          <div class="k-val">{uv_max}</div>
          <div class="k-sub">Radiación Extrema</div>
        </div>
        <div class="card" draggable="true">
          <div class="k-label">Brecha Adaptación</div>
          <div class="k-val">{adaptation_gap_pct}%</div>
          <div class="k-sub">Estrés Crítico IPF</div>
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
    components.html(html, height=122)
