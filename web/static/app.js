/* IAntofagasta Web App Controller */

let OVERVIEW = null;
let CITY_DATA = null;
let ACTIVE_MOD = "consultor";
const CHAT_HISTORY = [];
let LAST_CONSULTOR_SCENARIO = localStorage.getItem("iantofagasta_last_scenario") || "";
let EMPATHY_SUBTAB = "mapa";
let FG_ACTORS = [
  { name: "Dirigenta Vecinal Norte", macrozona: "Norte", quintil: "Q1", role_note: "Junta de vecinos y familias" },
  { name: "Comerciante Centro", macrozona: "Centro-Norte", quintil: "Q3", role_note: "Pyme local / comercio" },
  { name: "Profesional Sector Sur", macrozona: "Sur", quintil: "Q5", role_note: "Servicios / Minería" },
  { name: "Estudiante / Joven", macrozona: "Todas", quintil: "Q2", role_note: "Educación superior y movilidad" },
];

const MODULES = [
  { id: "consultor", label: "💬 Consultor General", desc: "Preguntas abiertas, segmentación en 10 criterios, condiciones opcionales y futurología hasta 2050." },
  { id: "feedforward", label: "🔭 FeedForward Estratégico", desc: "Cruce prospectivo con ERI, EMRA, ERD, ECLP 2050 y Corredor Bioceánico de Capricornio." },
  { id: "ciudad_viva", label: "🏙️ Ciudad Viva & Democracia", desc: "Simulación animada sobre 3.171 manzanas reales de Antofagasta y termómetro democrático." },
  { id: "territorio", label: "🗺️ Territorio & Manzanas", desc: "Distribución territorial por macrozona, Censo 2024 (401.096 hab.) y equipamiento urbano." },
  { id: "clima", label: "🌡️ Clima & Bahía San Jorge", desc: "Serie histórica ERA5 (2000–2026), pronóstico El Niño y temperatura marina." },
  { id: "adaptacion", label: "👥 Adaptación Ambiental", desc: "Simulador multi-año (2026–2050) diferenciando aire urbano, Bahía San Jorge, UV y PM10." },
  { id: "empatia", label: "🧠 Agentes IA & Empatía", desc: "Mapas de empatía y Focus Groups simulados sobre el escenario planteado en Consultor General." },
  { id: "electoral", label: "🗳️ Electoral & Políticas", desc: "Proyección de aprobación, rechazo y participación por circunscripción SERVEL." },
  { id: "perfil", label: "🧬 Perfil Ciudadano & Bienestar", desc: "Microdatos Censo 2024, felicidad y pobreza multisistémica (5 dimensiones CASEN)." },
];

const SVG_ICONS = {
  ancla: `<svg viewBox="0 0 90 90" width="66" height="66" fill="none"><circle cx="45" cy="18" r="7" stroke="#0F172A" stroke-width="4.5" fill="rgba(255,255,255,0.35)"/><path d="M45 25V72M29 36H61M20 53C22 66 32 74 45 74C58 74 68 66 70 53" stroke="#0F172A" stroke-width="5" stroke-linecap="round"/></svg>`,
  reloj: `<svg viewBox="0 0 90 90" width="66" height="66" fill="none"><path d="M35 20L45 8L55 20H35Z" fill="#0F172A"/><rect x="31" y="20" width="28" height="58" rx="4" fill="rgba(255,255,255,0.45)" stroke="#0F172A" stroke-width="3.5"/><circle cx="45" cy="39" r="10" fill="#FFFBEB" stroke="#0F172A" stroke-width="3"/><path d="M45 39L41 33M45 39L51 42" stroke="#D97706" stroke-width="2.8" stroke-linecap="round"/></svg>`,
  portada: `<svg viewBox="0 0 96 90" width="70" height="66" fill="none"><path d="M12 72C26 67 68 67 86 72" stroke="#0F172A" stroke-width="3.5" stroke-linecap="round"/><path d="M16 70L24 24L42 18L76 22L82 70H62C60 50 53 42 46 42C39 42 33 50 32 70H16Z" fill="rgba(255,255,255,0.42)" stroke="#0F172A" stroke-width="3.5" stroke-linejoin="round"/></svg>`,
  huanchaca: `<svg viewBox="0 0 96 90" width="70" height="66" fill="none"><path d="M12 74H84" stroke="#0F172A" stroke-width="4" stroke-linecap="round"/><path d="M16 74V46H30V74M35 74V34H53V74M58 74V44H80V74" fill="rgba(255,255,255,0.42)" stroke="#0F172A" stroke-width="3.2" stroke-linejoin="round"/></svg>`,
};

function initHeroSwarm() {
  const canvas = document.getElementById("swarm-canvas");
  const wrap = document.getElementById("landing-hero");
  if (!canvas || !wrap) return;
  const ctx = canvas.getContext("2d");
  let w = 0, h = 0;
  const mouse = { x: -999, y: -999, active: false };
  const N = 58;
  const colors = ["rgba(46,242,184,0.65)", "rgba(255,224,102,0.68)", "rgba(245,163,255,0.62)"];

  function resize() {
    w = canvas.width = wrap.clientWidth;
    h = canvas.height = wrap.clientHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  const particles = Array.from({ length: N }, (_, i) => ({
    x: Math.random() * (w || 1200),
    y: Math.random() * (h || 600),
    vx: (Math.random() - 0.5) * 0.55,
    vy: (Math.random() - 0.5) * 0.55,
    r: 1.5 + Math.random() * 1.5,
    mode: i % 3 === 0 ? -1 : 1,
    color: colors[i % colors.length],
  }));

  wrap.addEventListener("mousemove", (e) => {
    const r = wrap.getBoundingClientRect();
    mouse.x = e.clientX - r.left;
    mouse.y = e.clientY - r.top;
    mouse.active = true;
  });
  wrap.addEventListener("mouseleave", () => { mouse.active = false; });

  function tick() {
    ctx.clearRect(0, 0, w, h);
    for (const p of particles) {
      if (mouse.active) {
        const dx = mouse.x - p.x, dy = mouse.y - p.y;
        const d = Math.hypot(dx, dy);
        if (d < 160 && d > 8) {
          const f = p.mode === 1 ? 0.08 : -0.10 * (1 - d / 160);
          p.vx += (dx / d) * f;
          p.vy += (dy / d) * f;
        }
      }
      p.vx *= 0.96;
      p.vy *= 0.96;
      p.x += p.vx + (Math.random() - 0.5) * 0.14;
      p.y += p.vy + (Math.random() - 0.5) * 0.14;
      if (p.x < 0) p.x = w; if (p.x > w) p.x = 0;
      if (p.y < 0) p.y = h; if (p.y > h) p.y = 0;

      ctx.fillStyle = p.color;
      const s = p.r * 1.35;
      ctx.beginPath(); ctx.arc(p.x, p.y - s * 0.85, s * 0.42, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(p.x, p.y + s * 0.55, s * 0.72, Math.PI, 0); ctx.closePath(); ctx.fill();
    }
    requestAnimationFrame(tick);
  }
  tick();
}

function renderOverview() {
  const { pulse, backends, heat, bahia_sanjorge, air_quality, democracy_health } = OVERVIEW;
  const demScore = democracy_health[0]?.value ?? 64.5;

  document.getElementById("pin-date").textContent = `Hoy: ${pulse.date_str}`;
  document.getElementById("pin-pop").innerHTML = `👥 <strong>${pulse.pop_today.toLocaleString("es-CL")}</strong> hab.`;
  document.getElementById("pin-bahia").innerHTML = `🌊 Bahía San Jorge <strong>${heat.bahia_sst_c} °C</strong>`;
  document.getElementById("pin-air").innerHTML = `🌡️ Aire <strong>${heat.base_tmax_c} °C</strong>`;
  document.getElementById("pin-ai").textContent = backends.ollama
    ? "🟢 Ollama qwen2.5-3b"
    : (backends.gemini ? "🟢 Gemini API" : "⚪ Motor Estadístico");

  document.getElementById("f1-stat").textContent = `${pulse.pop_today.toLocaleString("es-CL")} hab. hoy`;
  document.getElementById("f4-stat").textContent = `Dem. ${demScore}/100 · Feliz ${pulse.happiness_10}/10`;
  document.getElementById("f6-stat").textContent = `Aire ${heat.base_tmax_c}°C · Mar ${heat.bahia_sst_c}°C`;
  document.getElementById("f7-stat").textContent = `Pobreza ${pulse.multidimensional_poverty_pct}% · Brecha ${heat.adaptation_gap_pct}%`;

  document.getElementById("pulse-date-label").textContent = `Lectura predictiva del ${pulse.date_str} · Censo 2024 + Estadísticas Vitales + CASEN + Open-Meteo`;
  document.getElementById("pulse-narrative").innerHTML = pulse.narrative.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");

  const kpis = [
    { lbl: "Población Hoy", val: pulse.pop_today.toLocaleString("es-CL"), sub: "Proyección INE", tip: "Proyección diaria desde Censo 2024 (401.096 hab.) con crecimiento comunal +1,58%/año." },
    { lbl: "Nacen / Mueren", val: `+${pulse.births_today} / -${pulse.deaths_today}`, sub: "Tasa diaria", tip: "Nacimientos (~12,1‰) y defunciones (~5,5‰) ajustadas por estacionalidad." },
    { lbl: "Graduados Hoy", val: `~${pulse.graduates_today}`, sub: "Media + Sup.", tip: "Egresados de 4° Medio y titulados educación superior (MINEDUC / SIES)." },
    { lbl: "Empresas Región", val: `+${pulse.companies_created_today} / -${pulse.companies_closed_today}`, sub: "Creación / Cierre", tip: "Registro de Empresas ('Tu Empresa en un Día') vs término de giro SII." },
    { lbl: "Felicidad", val: `${pulse.happiness_10}/10`, sub: `${pulse.happiness_pct}% feliz`, tip: "Bienestar subjetivo (ENBIEN/IPSOS/PNUD) modulado por confort térmico y PM10." },
    { lbl: "Pobreza Multidim.", val: `${pulse.multidimensional_poverty_pct}%`, sub: `Ingresos: ${pulse.income_poverty_pct}%`, tip: "Pobreza en 5 dimensiones CASEN frente a pobreza solo por ingresos." },
  ];
  document.getElementById("pulse-kpis").innerHTML = kpis.map((k) => `
    <div class="kpi-box">
      <div class="kpi-label"><span>${k.lbl}</span><span class="tip" data-tip="${k.tip}">?</span></div>
      <div class="kpi-val">${k.val}</div>
      <div class="kpi-sub">${k.sub}</div>
    </div>
  `).join("");

  const landmarks = [
    { cls: "lm-mint", lbl: "Población Hoy", val: pulse.pop_today.toLocaleString("es-CL"), sub: "El Ancla · CUT 02101", svg: SVG_ICONS.ancla },
    { cls: "lm-gold", lbl: `Aire & UV (${air_quality.uv_index_max})`, val: `${heat.base_tmax_c} °C`, sub: "Torre del Reloj · 2050", svg: SVG_ICONS.reloj },
    { cls: "lm-orchid", lbl: "Bahía San Jorge", val: `${bahia_sanjorge.sst_mean_c} °C`, sub: "La Portada · Marítima", svg: SVG_ICONS.portada },
    { cls: "lm-sky", lbl: "Brecha Adaptación", val: `${heat.adaptation_gap_pct}%`, sub: "Ruinas de Huanchaca", svg: SVG_ICONS.huanchaca },
  ];
  const deck = document.getElementById("landmark-deck");
  deck.innerHTML = landmarks.map((l) => `
    <div class="lm-card ${l.cls}" draggable="true">
      <div><div class="lm-lbl">${l.lbl}</div><div class="lm-val">${l.val}</div><div class="lm-sub">${l.sub}</div></div>
      <div>${l.svg}</div>
    </div>
  `).join("");
  let dragged = null;
  deck.addEventListener("dragstart", (e) => { const c = e.target.closest(".lm-card"); if (c) { dragged = c; c.classList.add("dragging"); } });
  deck.addEventListener("dragend", () => { if (dragged) dragged.classList.remove("dragging"); dragged = null; });
  deck.addEventListener("dragover", (e) => {
    e.preventDefault();
    const t = e.target.closest(".lm-card");
    if (!t || !dragged || t === dragged) return;
    const rect = t.getBoundingClientRect();
    deck.insertBefore(dragged, (e.clientX - rect.left) > (rect.width / 2) ? t.nextSibling : t);
  });
}

function renderNavbar() {
  const nav = document.getElementById("module-navbar");
  nav.innerHTML = MODULES.map((m) => `
    <button class="nav-btn ${m.id === ACTIVE_MOD ? "active" : ""}" data-mod="${m.id}">${m.label}</button>
  `).join("");
  nav.querySelectorAll(".nav-btn").forEach((b) => {
    b.addEventListener("click", () => selectModule(b.dataset.mod));
  });
}

function selectModule(modId) {
  if (modId === "pulse") {
    document.getElementById("pulso-section").scrollIntoView({ behavior: "smooth" });
    return;
  }
  ACTIVE_MOD = modId;
  renderNavbar();
  renderActiveModule();
}

function buildFilterHtml(prefix) {
  const fo = OVERVIEW.filter_options;
  const fields = [
    ["macrozona", "Macrozona"], ["age_group", "Tramo Etario"], ["sex", "Género"],
    ["quintil", "Quintil Ingresos"], ["employment_formality", "Formalidad Laboral"],
    ["education_level", "Nivel Educacional"], ["household_type", "Composición Familiar"],
    ["economic_sector", "Sector Económico"], ["migration_origin", "Migración"],
  ];
  return `
    <details style="margin-bottom:14px;background:#1e222d;border:1px solid var(--border);border-radius:12px;padding:10px 14px;">
      <summary style="cursor:pointer;font-size:0.84rem;font-weight:600;color:var(--mint);">🎛️ Filtros Demográficos del Subgrupo (opcional)</summary>
      <div class="form-grid" style="margin-top:12px;">
        ${fields.map(([k, lbl]) => `
          <div class="field">
            <label>${lbl}</label>
            <select id="${prefix}_${k}">
              <option value="">Todos</option>
              ${(fo[k] || []).map((v) => `<option value="${v}">${v}</option>`).join("")}
            </select>
          </div>
        `).join("")}
      </div>
    </details>
  `;
}

function readFilters(prefix) {
  const keys = ["macrozona", "age_group", "sex", "quintil", "employment_formality", "education_level", "household_type", "economic_sector", "migration_origin"];
  const out = {};
  for (const k of keys) {
    const el = document.getElementById(`${prefix}_${k}`);
    if (el && el.value) out[k] = [el.value];
  }
  return out;
}

function renderActiveModule() {
  const meta = MODULES.find((m) => m.id === ACTIVE_MOD);
  document.getElementById("module-hero").innerHTML = `
    <div class="f-num">Módulo Activo</div>
    <div style="font-family:'Instrument Serif',Georgia,serif;font-size:1.9rem;color:#fff;">${meta.label}</div>
    <div class="muted">${meta.desc}</div>
  `;
  const panel = document.getElementById("module-panel");

  if (ACTIVE_MOD === "consultor") {
    panel.innerHTML = `
      ${buildFilterHtml("chat")}
      <div class="form-grid">
        <div class="field"><label>📅 Fecha futura a evaluar</label><input type="date" id="chat_date" value="2030-06-01" min="2026-12-02" max="2050-12-31"/></div>
        <div class="field"><label>⚖️ Condiciones o excepciones (opcional)</label><input type="text" id="chat_cond" placeholder="Opcional: ej. excluir hogares con AC..."/></div>
        <div class="field"><label>🤖 Motor IA</label><select id="chat_backend"><option value="auto">auto (Ollama / Gemini)</option><option value="ollama">ollama (local)</option><option value="gemini">gemini</option><option value="offline">offline</option></select></div>
      </div>
      <div class="chat-box" id="chat_box">
        ${CHAT_HISTORY.length === 0 ? `<div class="muted">Escribe cualquier situación política, económica, comunitaria o urbana sobre Antofagasta...</div>` : CHAT_HISTORY.map((m) => `<div class="chat-msg ${m.role}">${m.html}</div>`).join("")}
      </div>
      <div style="display:flex;gap:10px;">
        <input id="chat_input" type="text" placeholder="Ej: ¿Cómo reaccionará Antofagasta al alza del transporte público en 2030?" style="flex:1;background:var(--surface-2);color:#fff;border:1px solid var(--border);border-radius:10px;padding:10px 14px;font-family:inherit;" />
        <button class="btn-primary" id="chat_send">Simular</button>
      </div>
    `;
    document.getElementById("chat_send").onclick = async () => {
      const txt = document.getElementById("chat_input").value.trim();
      if (!txt) return;
      const condTxt = document.getElementById("chat_cond").value.trim();
      const dateVal = document.getElementById("chat_date").value;
      LAST_CONSULTOR_SCENARIO = condTxt ? `${txt} (Horizonte ${dateVal}; Condiciones: ${condTxt})` : `${txt} (Horizonte ${dateVal})`;
      localStorage.setItem("iantofagasta_last_scenario", LAST_CONSULTOR_SCENARIO);
      CHAT_HISTORY.push({ role: "user", html: `<strong>Tú:</strong> ${txt}` });
      CHAT_HISTORY.push({ role: "bot", html: `<em>Simulando en IAntofagasta...</em>` });
      renderActiveModule();
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          situation: txt,
          conditions: document.getElementById("chat_cond").value,
          target_date: document.getElementById("chat_date").value,
          filters: readFilters("chat"),
          backend: document.getElementById("chat_backend").value,
        }),
      }).then((r) => r.json());
      CHAT_HISTORY[CHAT_HISTORY.length - 1] = {
        role: "bot",
        html: `
          <div style="font-size:0.75rem;color:var(--mint);margin-bottom:6px;">Motor: <code>${res.backend_used}</code> · Subgrupo: ${res.subgroup_pop.toLocaleString("es-CL")} hab. (${res.subgroup_share_pct}%) · Horizonte: ${res.target_date} (+${res.years_ahead} años)</div>
          <p style="margin-bottom:8px;"><strong>Síntesis:</strong> ${res.direct_answer}</p>
          <ul style="padding-left:18px;display:flex;flex-direction:column;gap:4px;font-size:0.82rem;color:#cbd5e1;">
            <li><strong>🧠 Comportamiento:</strong> ${res.behavioral_science_lens}</li>
            <li><strong>🏘️ Sociología:</strong> ${res.sociological_community_lens}</li>
            <li><strong>💼 Economía:</strong> ${res.economic_labor_lens}</li>
            <li><strong>🗳️ Política:</strong> ${res.political_civic_lens}</li>
            <li><strong>🔭 Proyección ${res.target_date}:</strong> ${res.futures_projection}</li>
          </ul>
        `,
      };
      renderActiveModule();
    };
  } else if (ACTIVE_MOD === "feedforward") {
    const strats = OVERVIEW.strategic_frameworks;
    panel.innerHTML = `
      ${buildFilterHtml("ff")}
      <div class="field" style="margin-bottom:8px;"><label>📜 Estrategias a cruzar (clic para activar/desactivar)</label></div>
      <div class="chip-group" id="ff_chips">
        ${strats.map((s) => `<div class="chip selected" data-s="${s}">${s}</div>`).join("")}
      </div>
      <div class="form-grid">
        <div class="field"><label>📝 Tópicos adicionales (opcional)</label><input type="text" id="ff_topics" placeholder="Ej: Hidrógeno verde, puertos, pymes..." /></div>
        <div class="field"><label>📅 Fecha prospectiva objetivo</label><input type="date" id="ff_date" value="2035-01-01" min="2026-12-03" max="2050-12-31" /></div>
        <div class="field"><label>🤖 Motor IA</label><select id="ff_backend"><option value="auto">auto</option><option value="ollama">ollama</option><option value="gemini">gemini</option><option value="offline">offline</option></select></div>
      </div>
      <button class="btn-primary" id="ff_run">Ejecutar Análisis FeedForward</button>
      <div id="ff_out" style="margin-top:18px;"></div>
    `;
    document.querySelectorAll("#ff_chips .chip").forEach((ch) => ch.onclick = () => ch.classList.toggle("selected"));
    document.getElementById("ff_run").onclick = async () => {
      const sel = [...document.querySelectorAll("#ff_chips .chip.selected")].map((c) => c.dataset.s);
      document.getElementById("ff_out").innerHTML = `<p class="muted">Procesando cruce estratégico...</p>`;
      const rep = await fetch("/api/feedforward", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          selected_strategies: sel,
          custom_topics: document.getElementById("ff_topics").value,
          target_date: document.getElementById("ff_date").value,
          filters: readFilters("ff"),
          backend: document.getElementById("ff_backend").value,
        }),
      }).then((r) => r.json());
      document.getElementById("ff_out").innerHTML = `
        <div class="pulse-narrative"><strong>Motor:</strong> <code>${rep.backend_used}</code> · <strong>Alineamiento:</strong> ${rep.alignment_score}% · <strong>Riesgo fricción:</strong> ${rep.social_friction_risk_pct}%<br/><br/>${rep.strategic_diagnosis}</div>
        <div id="ff_chart" style="height:320px;"></div>
        <div class="form-grid" style="margin-top:14px;">
          <div class="kpi-box"><strong>🤝 Sinergias</strong><ul style="padding-left:16px;margin-top:6px;font-size:0.8rem;">${rep.synergies.map((x) => `<li>${x}</li>`).join("")}</ul></div>
          <div class="kpi-box"><strong>⚠️ Tensiones</strong><ul style="padding-left:16px;margin-top:6px;font-size:0.8rem;">${rep.tensions_and_gaps.map((x) => `<li>${x}</li>`).join("")}</ul></div>
          <div class="kpi-box"><strong>🧭 Acciones Anticipatorias</strong><ul style="padding-left:16px;margin-top:6px;font-size:0.8rem;">${rep.feedforward_actions.map((x) => `<li>${x}</li>`).join("")}</ul></div>
        </div>
      `;
      Plotly.newPlot("ff_chart", [
        { x: rep.strategy_scores.map((r) => r.strategy), y: rep.strategy_scores.map((r) => r.readiness_pct), name: "Preparación (%)", type: "bar", marker: { color: "#2ef2b8" } },
        { x: rep.strategy_scores.map((r) => r.strategy), y: rep.strategy_scores.map((r) => r.friction_risk_pct), name: "Riesgo Fricción (%)", type: "bar", marker: { color: "#fb7185" } },
      ], { barmode: "group", paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: "#e2e8f0" } });
    };
  } else if (ACTIVE_MOD === "ciudad_viva") {
    const dem = OVERVIEW.democracy_health;
    panel.innerHTML = `
      <div class="city-shell">
        <canvas id="city-canvas"></canvas>
        <div class="city-hud-top">
          <div class="hud-pill">
            <strong style="font-family:'Instrument Serif',serif;font-size:1.25rem;">Antofagasta Real · 3.171 Manzanas Censales</strong><br/>
            <span class="muted">← Norte (La Portada) · Sur (Coloso) → | ↑ Cerros · ↓ Bahía San Jorge (${OVERVIEW.heat.bahia_sst_c} °C)</span>
          </div>
          <button class="btn-primary" id="city_pause">⏸ Pausa</button>
        </div>
        <div class="city-hud-bottom">
          <div><strong style="color:#cbd5e1;">Color de cada persona:</strong>
            <span style="color:#2ef2b8;">● Feliz (${OVERVIEW.pulse.happiness_pct}%)</span> ·
            <span style="color:#ffe066;">● Participación Cívica</span> ·
            <span style="color:#f5a3ff;">● Demanda Social</span> ·
            <span style="color:#fb7185;">● Estrés Crítico</span>
          </div>
          <span class="muted">Escala: 1s = 2 min · Velocidades Censo 2024 · Flujo por tierra</span>
        </div>
      </div>
      <div class="kpi-grid-6" style="margin-top:16px;">
        ${dem.map((d) => `<div class="kpi-box"><div class="kpi-label">${d.indicator}</div><div class="kpi-val">${d.value}</div><div class="kpi-sub">${d.status}</div></div>`).join("")}
      </div>
    `;
    startLivingCityCanvas();
  } else if (ACTIVE_MOD === "territorio" || ACTIVE_MOD === "adaptacion") {
    panel.innerHTML = `
      <div class="form-grid">
        <div class="field"><label>Año inicio</label><input type="number" id="h_ys" value="2026" min="2026" max="2050"/></div>
        <div class="field"><label>Año fin</label><input type="number" id="h_ye" value="2050" min="2026" max="2050"/></div>
        <div class="field"><label>Var. Temp. Ambiente (°C)</label><input type="number" id="h_ta" value="0.0" step="0.2"/></div>
        <div class="field"><label>Var. Bahía San Jorge (°C)</label><input type="number" id="h_tb" value="0.0" step="0.2"/></div>
        <div class="field"><label>Var. Índice UV</label><input type="number" id="h_uv" value="0.0" step="0.5"/></div>
        <div class="field"><label>Var. PM10 (µg/m³)</label><input type="number" id="h_pm" value="0.0" step="2"/></div>
      </div>
      <div style="display:flex;gap:18px;margin-bottom:14px;font-size:0.84rem;">
        <label><input type="checkbox" id="h_ref"/> Red Refugios Climáticos (CESFAM)</label>
        <label><input type="checkbox" id="h_sub"/> Subsidio Climatización Q1–Q2</label>
        <button class="btn-primary" id="h_run">Recalcular Escenario</button>
      </div>
      <div id="h_out"></div>
    `;
    const renderHeatTable = (hres) => {
      document.getElementById("h_out").innerHTML = `
        <p class="muted" style="margin-bottom:10px;">Período: <strong>${hres.year_range}</strong> · Aire: <strong>${hres.base_tmax_c} °C</strong> · Bahía San Jorge: <strong>${hres.bahia_sst_c} °C</strong> · Brecha Adaptación: <strong>${hres.adaptation_gap_pct}%</strong></p>
        <table class="data-tbl">
          <thead><tr><th>Macrozona</th><th>Población</th><th>Pico Local (°C)</th><th>Estrés (0–1)</th><th>Brecha Crítica (%)</th><th>Cobertura AC (%)</th></tr></thead>
          <tbody>${hres.macrozona_summary.map((r) => `<tr><td>${r.macrozona}</td><td>${r.represented_pop.toLocaleString("es-CL")}</td><td>${r.mean_peak_c} °C</td><td>${r.mean_stress}</td><td>${r.adaptation_gap_pct}%</td><td>${r.ac_effective_pct}%</td></tr>`).join("")}</tbody>
        </table>
      `;
    };
    renderHeatTable(OVERVIEW.heat);
    document.getElementById("h_run").onclick = async () => {
      const hres = await fetch("/api/heat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          year_start: Number(document.getElementById("h_ys").value),
          year_end: Number(document.getElementById("h_ye").value),
          extra_tmax_anomaly_c: Number(document.getElementById("h_ta").value),
          bahia_sst_delta_c: Number(document.getElementById("h_tb").value),
          uv_delta: Number(document.getElementById("h_uv").value),
          pm10_delta_ugm3: Number(document.getElementById("h_pm").value),
          policy_cooling_centers: document.getElementById("h_ref").checked,
          policy_cooling_subsidy_q1_q2: document.getElementById("h_sub").checked,
        }),
      }).then((r) => r.json());
      renderHeatTable(hres);
    };
  } else if (ACTIVE_MOD === "clima") {
    const cs = OVERVIEW.climate_seasons;
    panel.innerHTML = `
      <div id="clim_chart" style="height:340px;"></div>
      <table class="data-tbl" style="margin-top:12px;">
        <thead><tr><th>Temporada Estival</th><th>Fuente</th><th>Temp. Máx. Media</th><th>Temp. Mín. Media</th><th>Días Ola de Calor</th><th>Noches Cálidas</th></tr></thead>
        <tbody>${cs.map((r) => `<tr><td>${r.summer_season}</td><td>${r.source}</td><td>${r.tmax_mean} °C</td><td>${r.tmin_mean} °C</td><td>${r.heatwave_days_3d_p90}</td><td>${r.warm_nights_ge_p90_tmin}</td></tr>`).join("")}</tbody>
      </table>
    `;
    Plotly.newPlot("clim_chart", [
      { x: cs.map((r) => r.summer_season), y: cs.map((r) => r.tmax_mean), mode: "lines+markers", name: "Tmax Media (°C)", line: { color: "#ffe066" } },
      { x: cs.map((r) => r.summer_season), y: cs.map((r) => r.tmin_mean), mode: "lines+markers", name: "Tmin Media (°C)", line: { color: "#2ef2b8" } },
    ], { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: "#e2e8f0" } });
  } else if (ACTIVE_MOD === "empatia") {
    const defaultScenario = LAST_CONSULTOR_SCENARIO || "Transformación urbana, empleo y costo de vida en Antofagasta al 2030";
    const syncNote = LAST_CONSULTOR_SCENARIO
      ? `<span style="color:var(--mint);font-size:0.75rem;">● Sincronizado con tu último escenario de Consultor General</span>`
      : `<span style="color:var(--muted);font-size:0.75rem;">Tip: plantea un escenario en Consultor General o edítalo aquí directamente.</span>`;

    const mzAll = ["Todas", ...OVERVIEW.filter_options.macrozona];
    const qAll = ["Todos", "Q1", "Q2", "Q3", "Q4", "Q5"];

    panel.innerHTML = `
      <div class="field" style="margin-bottom:14px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:6px;">
          <label style="margin:0;">📌 Escenario en análisis (desde Consultor General)</label>
          ${syncNote}
        </div>
        <textarea id="em_scenario" rows="2" style="width:100%;background:var(--surface-2);color:#fff;border:1px solid var(--border);border-radius:10px;padding:10px 14px;font-family:inherit;resize:vertical;">${defaultScenario}</textarea>
      </div>

      <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px;">
        <button class="nav-btn ${EMPATHY_SUBTAB === "mapa" ? "active" : ""}" id="sub_mapa">🧠 Mapa de Empatía Segmentado</button>
        <button class="nav-btn ${EMPATHY_SUBTAB === "focus" ? "active" : ""}" id="sub_focus">🗣️ Focus Group Simulado & Sistematización</button>
      </div>

      <div id="em_sub_container"></div>
    `;

    document.getElementById("sub_mapa").onclick = () => { EMPATHY_SUBTAB = "mapa"; renderActiveModule(); };
    document.getElementById("sub_focus").onclick = () => { EMPATHY_SUBTAB = "focus"; renderActiveModule(); };

    const subContainer = document.getElementById("em_sub_container");
    if (EMPATHY_SUBTAB === "mapa") {
      subContainer.innerHTML = `
        <div class="field" style="margin-bottom:8px;"><label>🗺️ Macrozonas (elige "Todas" o selecciona una o varias)</label></div>
        <div class="chip-group" id="em_mz_chips">
          ${mzAll.map((m, i) => `<div class="chip ${i === 0 ? "selected" : ""}" data-v="${m}">${m}</div>`).join("")}
        </div>
        <div class="field" style="margin-bottom:8px;"><label>💰 Quintiles (elige "Todos" o selecciona uno o varios)</label></div>
        <div class="chip-group" id="em_q_chips">
          ${qAll.map((q, i) => `<div class="chip ${i === 0 ? "selected" : ""}" data-v="${q}">${q}</div>`).join("")}
        </div>
        <div class="form-grid">
          <div class="field"><label>🤖 Motor IA</label><select id="em_b"><option value="auto">auto (Ollama / Gemini)</option><option value="ollama">ollama (local)</option><option value="gemini">gemini</option><option value="offline">offline</option></select></div>
        </div>
        <button class="btn-primary" id="em_run">Generar Mapa de Empatía</button>
        <div id="em_out" style="margin-top:16px;"></div>
      `;

      const bindExclusiveChips = (groupId, allLabel) => {
        const chips = [...document.querySelectorAll(`#${groupId} .chip`)];
        chips.forEach((ch) => {
          ch.onclick = () => {
            const val = ch.dataset.v;
            if (val === allLabel) {
              chips.forEach((c) => c.classList.toggle("selected", c.dataset.v === allLabel));
            } else {
              ch.classList.toggle("selected");
              const allChip = chips.find((c) => c.dataset.v === allLabel);
              const anySpecific = chips.some((c) => c.dataset.v !== allLabel && c.classList.contains("selected"));
              if (allChip) allChip.classList.toggle("selected", !anySpecific);
            }
          };
        });
      };
      bindExclusiveChips("em_mz_chips", "Todas");
      bindExclusiveChips("em_q_chips", "Todos");

      document.getElementById("em_run").onclick = async () => {
        const scenarioTxt = document.getElementById("em_scenario").value.trim();
        const selMz = [...document.querySelectorAll("#em_mz_chips .chip.selected")].map((c) => c.dataset.v);
        const selQ = [...document.querySelectorAll("#em_q_chips .chip.selected")].map((c) => c.dataset.v);
        document.getElementById("em_out").innerHTML = `<p class="muted">Generando Mapa de Empatía sobre el escenario...</p>`;
        const em = await fetch("/api/empathy", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            macrozonas: selMz,
            quintiles: selQ,
            scenario_context: scenarioTxt,
            backend: document.getElementById("em_b").value,
          }),
        }).then((r) => r.json());
        document.getElementById("em_out").innerHTML = `
          <div class="pulse-narrative">
            <strong>${em.persona_label}</strong> · Segmento: <code>${em.macrozona}</code> · <code>${em.quintil}</code> · Motor: <code>${em.backend_used}</code>
            <br/><br/><strong>Reacción frente al escenario:</strong> ${em.policy_reaction}
          </div>
          <div class="form-grid">
            <div class="kpi-box"><strong>💭 Piensa y Siente</strong><ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(em.thinks_and_feels || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
            <div class="kpi-box"><strong>👁️ Ve en su entorno</strong><ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(em.sees || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
            <div class="kpi-box"><strong>👂 Escucha</strong><ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(em.hears || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
            <div class="kpi-box"><strong>🗣️ Dice y Hace</strong><ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(em.says_and_does || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
            <div class="kpi-box"><strong>😣 Dolores / Fricciones</strong><ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(em.pains || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
            <div class="kpi-box"><strong>🎯 Necesidades y Ganancias</strong><ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(em.gains_and_needs || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
          </div>
        `;
      };
    } else {
      const renderActorsList = () => {
        const listEl = document.getElementById("fg_actors_list");
        if (!listEl) return;
        listEl.innerHTML = FG_ACTORS.map((a, idx) => `
          <div class="kpi-box" style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
            <div>
              <strong>${a.name}</strong>
              <div style="font-size:0.75rem;color:var(--accent);margin:2px 0;">${a.macrozona} · ${a.quintil}</div>
              <div style="font-size:0.76rem;color:var(--muted);">${a.role_note}</div>
            </div>
            <button class="nav-btn fg-del" data-idx="${idx}" style="padding:4px 9px;font-size:0.72rem;">✕</button>
          </div>
        `).join("");
        document.querySelectorAll(".fg-del").forEach((btn) => {
          btn.onclick = () => {
            if (FG_ACTORS.length <= 2) return;
            FG_ACTORS.splice(Number(btn.dataset.idx), 1);
            renderActorsList();
          };
        });
      };

      subContainer.innerHTML = `
        <div class="field" style="margin-bottom:8px;"><label>👥 Actores Participantes del Focus Group (mín. 2)</label></div>
        <div class="form-grid" id="fg_actors_list"></div>
        <div class="kpi-box" style="margin-bottom:16px;">
          <div style="font-size:0.8rem;font-weight:600;margin-bottom:8px;">+ Agregar actor al Focus Group</div>
          <div class="form-grid" style="margin-bottom:10px;">
            <div class="field"><label>Nombre / Rol</label><input id="fg_new_name" type="text" placeholder="Ej: Dirigente Portuario"/></div>
            <div class="field"><label>Macrozona</label><select id="fg_new_mz">${mzAll.map((m) => `<option>${m}</option>`).join("")}</select></div>
            <div class="field"><label>Quintil</label><select id="fg_new_q">${qAll.map((q) => `<option>${q}</option>`).join("")}</select></div>
            <div class="field"><label>Contexto / Sector</label><input id="fg_new_role" type="text" placeholder="Ej: Logística / Sindicato"/></div>
          </div>
          <button class="nav-btn" id="fg_add_btn">+ Agregar Actor</button>
        </div>

        <div class="form-grid">
          <div class="field"><label>🔁 Rondas de diálogo</label><select id="fg_rounds"><option value="2" selected>2 rondas (Exposición + Réplica)</option><option value="1">1 ronda</option><option value="3">3 rondas</option></select></div>
          <div class="field"><label>🤖 Motor IA</label><select id="fg_backend"><option value="auto">auto (Ollama / Gemini)</option><option value="ollama">ollama (local)</option><option value="gemini">gemini</option><option value="offline">offline</option></select></div>
        </div>
        <button class="btn-primary" id="fg_run">Simular Conversación de Focus Group</button>
        <div id="fg_out" style="margin-top:18px;"></div>
      `;
      renderActorsList();

      document.getElementById("fg_add_btn").onclick = () => {
        const name = document.getElementById("fg_new_name").value.trim();
        if (!name) return;
        FG_ACTORS.push({
          name,
          macrozona: document.getElementById("fg_new_mz").value,
          quintil: document.getElementById("fg_new_q").value,
          role_note: document.getElementById("fg_new_role").value.trim() || "Participante ciudadano",
        });
        document.getElementById("fg_new_name").value = "";
        document.getElementById("fg_new_role").value = "";
        renderActorsList();
      };

      document.getElementById("fg_run").onclick = async () => {
        const scenarioTxt = document.getElementById("fg_scenario") ? document.getElementById("fg_scenario").value : document.getElementById("em_scenario").value.trim();
        document.getElementById("fg_out").innerHTML = `<p class="muted">Moderando conversación entre ${FG_ACTORS.length} actores y sistematizando conclusiones...</p>`;
        const res = await fetch("/api/focus-group", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            scenario_context: scenarioTxt,
            actors: FG_ACTORS,
            rounds: Number(document.getElementById("fg_rounds").value),
            backend: document.getElementById("fg_backend").value,
          }),
        }).then((r) => r.json());

        const sys = res.systematization || {};
        document.getElementById("fg_out").innerHTML = `
          <div class="pulse-narrative">
            <strong>Sistematización Ejecutiva</strong> · Motor: <code>${res.backend_used}</code>
            <br/><br/>${sys.executive_summary || ""}
          </div>

          <div class="form-grid" style="margin-bottom:16px;">
            <div class="kpi-box">
              <strong>🤝 Consensos Transversales</strong>
              <ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(sys.consensus_points || []).map((x) => `<li>${x}</li>`).join("")}</ul>
            </div>
            <div class="kpi-box">
              <strong>⚡ Tensiones y Divergencias</strong>
              <ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(sys.tensions_and_divergences || []).map((x) => `<li>${x}</li>`).join("")}</ul>
            </div>
            <div class="kpi-box">
              <strong>🧭 Recomendaciones Accionables</strong>
              <ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(sys.actionable_recommendations || []).map((x) => `<li>${x}</li>`).join("")}</ul>
            </div>
          </div>

          <div class="kpi-box" style="margin-bottom:16px;">
            <strong>💬 Citas Representativas</strong>
            <ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;display:flex;flex-direction:column;gap:4px;">${(sys.key_quotes || []).map((q) => `<li>${q}</li>`).join("")}</ul>
          </div>

          <div class="field" style="margin-bottom:8px;"><label>🎙️ Espacio de Conversación Simulada</label></div>
          <div class="chat-box" style="max-height:460px;">
            ${(res.dialogue || []).map((t) => `
              <div class="chat-msg bot" style="margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;font-size:0.76rem;">
                  <span><strong style="color:var(--accent);">Ronda ${t.round} · ${t.speaker}</strong> <span class="muted">(${t.macrozona} · ${t.quintil})</span></span>
                  <span style="color:var(--mint);">Postura: ${t.stance}</span>
                </div>
                <div style="font-size:0.86rem;line-height:1.45;">${t.intervention}</div>
              </div>
            `).join("")}
          </div>
        `;
      };
    }
  } else if (ACTIVE_MOD === "electoral") {
    panel.innerHTML = `
      <div class="form-grid">
        <div class="field"><label>Política Pública</label><input type="text" id="el_name" value="Plan Sombra y Refugios Climáticos"/></div>
        <div class="field"><label>Beneficio Salud/Seguridad (0–1)</label><input type="number" id="el_gain" value="0.75" step="0.05" min="0" max="1"/></div>
        <div class="field"><label>Costo en Hogar (0–1)</label><input type="number" id="el_cost" value="0.15" step="0.05" min="0" max="1"/></div>
      </div>
      <button class="btn-primary" id="el_run">Simular Respuesta SERVEL</button>
      <div id="el_out" style="margin-top:16px;"></div>
    `;
    const runEl = async () => {
      const r = await fetch("/api/electoral", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          policy_name: document.getElementById("el_name").value,
          health_safety_gain: Number(document.getElementById("el_gain").value),
          household_cost_impact: Number(document.getElementById("el_cost").value),
        }),
      }).then((x) => x.json());
      document.getElementById("el_out").innerHTML = `
        <p class="muted" style="margin-bottom:10px;">Aprobación Adultos: <strong>${r.adult_approval_pct}%</strong> · Rechazo: <strong>${r.adult_rejection_pct}%</strong> · Participación: <strong>${r.turnout_pct}%</strong></p>
        <table class="data-tbl">
          <thead><tr><th>Circunscripción SERVEL</th><th>Muestra Votantes</th><th>Aprobación (%)</th><th>Rechazo (%)</th></tr></thead>
          <tbody>${r.by_circunscripcion.map((c) => `<tr><td>${c.servel_circunscripcion}</td><td>${c.active_voters_sample}</td><td>${c.approval_pct}%</td><td>${c.rejection_pct}%</td></tr>`).join("")}</tbody>
        </table>
      `;
    };
    runEl();
    document.getElementById("el_run").onclick = runEl;
  } else if (ACTIVE_MOD === "perfil") {
    const beh = OVERVIEW.censo2024_behavior;
    const pov = OVERVIEW.poverty_dimensions;
    panel.innerHTML = `
      <div class="kpi-grid-6">
        <div class="kpi-box"><div class="kpi-label">Personas Censo 2024</div><div class="kpi-val">${beh.total_personas.toLocaleString("es-CL")}</div></div>
        <div class="kpi-box"><div class="kpi-label">Edad Promedio</div><div class="kpi-val">${beh.edad_promedio}</div></div>
        <div class="kpi-box"><div class="kpi-label">Escolaridad ≥18</div><div class="kpi-val">${beh.escolaridad_18_prom} a</div></div>
        <div class="kpi-box"><div class="kpi-label">Ocupados</div><div class="kpi-val">${beh.ocupados.toLocaleString("es-CL")}</div></div>
        <div class="kpi-box"><div class="kpi-label">Hogares Internet</div><div class="kpi-val">${Math.round(beh.hogares_con_internet / beh.total_hogares * 1000) / 10}%</div></div>
        <div class="kpi-box"><div class="kpi-label">PM10 / UV Máx</div><div class="kpi-val">${OVERVIEW.air_quality.pm10_mean} / ${OVERVIEW.air_quality.uv_index_max}</div></div>
      </div>
      <div id="pov_chart" style="height:300px;margin-top:12px;"></div>
    `;
    Plotly.newPlot("pov_chart", [{
      x: pov.map((p) => p.deprivation_pct),
      y: pov.map((p) => p.dimension),
      type: "bar",
      orientation: "h",
      marker: { color: "#ffe066" },
    }], { title: "Carencias por Dimensión de Pobreza Multisistémica (%)", paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: "#e2e8f0" }, margin: { l: 190 } });
  }
}

async function startLivingCityCanvas() {
  if (!CITY_DATA) CITY_DATA = await fetch("/api/city-blocks").then((r) => r.json());
  const { blocks, landmarks } = CITY_DATA;
  const canvas = document.getElementById("city-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let w = 0, h = 0, paused = false, t = 0;

  function resize() {
    w = canvas.width = canvas.parentElement.clientWidth;
    h = canvas.height = canvas.parentElement.clientHeight;
  }
  resize();
  window.addEventListener("resize", resize);
  document.getElementById("city_pause").onclick = (e) => {
    paused = !paused;
    e.target.textContent = paused ? "▶ Reanudar" : "⏸ Pausa";
  };

  const SLICES = 20;
  const coastMinX = new Array(SLICES).fill(0.95);
  for (const b of blocks) {
    const s = Math.min(SLICES - 1, Math.max(0, Math.floor(b[1] * SLICES)));
    if (b[0] < coastMinX[s]) coastMinX[s] = b[0];
  }
  const minLandX = (ny) => coastMinX[Math.min(SLICES - 1, Math.max(0, Math.floor(ny * SLICES)))];
  const pickNearby = (ny) => {
    const pool = blocks.filter((b) => Math.abs(b[1] - ny) < 0.14);
    const list = pool.length > 10 ? pool : blocks;
    return list[Math.floor(Math.random() * list.length)];
  };

  function toScreen(nx, ny) {
    const padX = 48;
    return [padX + ny * (w - padX * 2), 76 + (1 - nx) * (h - 145)];
  }

  const moodColors = ["#2EF2B8", "#2EF2B8", "#FFE066", "#F5A3FF", "#FB7185"];
  const citizens = Array.from({ length: 180 }, (_, i) => {
    const b1 = blocks[Math.floor(Math.random() * blocks.length)];
    const b2 = pickNearby(b1[1]);
    const r = Math.random();
    const base = r < 0.52 ? 0.00029 : (r < 0.76 ? 0.00052 : 0.00013);
    return { nx: b1[0], ny: b1[1], tx: b2[0], ty: b2[1], speed: base * (0.85 + Math.random() * 0.3), size: 2.3 + Math.random() * 1.1, color: moodColors[i % moodColors.length] };
  });

  function draw() {
    if (!document.getElementById("city-canvas")) return;
    t += 0.02;
    ctx.clearRect(0, 0, w, h);

    const g = ctx.createLinearGradient(0, h, 0, 0);
    g.addColorStop(0, "#071526"); g.addColorStop(0.38, "#0B1D33"); g.addColorStop(0.6, "#121826"); g.addColorStop(1, "#1A181B");
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = "rgba(148,163,184,0.28)";
    for (const b of blocks) {
      const [bx, by] = toScreen(b[0], b[1]);
      ctx.fillRect(bx - 1.2, by - 1.2, 2.4, 2.4);
    }

    for (const lm of landmarks) {
      const [lx, ly] = toScreen(lm.xy[0], lm.xy[1]);
      ctx.beginPath(); ctx.arc(lx, ly, 3.5, 0, Math.PI * 2); ctx.fillStyle = "#e2e8f0"; ctx.fill();
      ctx.font = "600 10.5px Poppins, sans-serif"; ctx.fillStyle = "#cbd5e1"; ctx.fillText(lm.name, lx + 7, ly - 6);
    }

    for (const c of citizens) {
      if (!paused) {
        const dx = c.tx - c.nx, dy = c.ty - c.ny, dist = Math.hypot(dx, dy);
        if (dist < 0.012) {
          const nb = pickNearby(c.ny); c.tx = nb[0]; c.ty = nb[1];
        } else {
          c.nx += (dx / dist) * c.speed; c.ny += (dy / dist) * c.speed;
          const fx = minLandX(c.ny);
          if (c.nx < fx) c.nx = fx + 0.005;
        }
      }
      const [px, py] = toScreen(c.nx, c.ny);
      ctx.fillStyle = c.color;
      ctx.beginPath(); ctx.arc(px, py - c.size * 0.85, c.size * 0.45, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(px, py + c.size * 0.5, c.size * 0.72, Math.PI, 0); ctx.closePath(); ctx.fill();
    }
    requestAnimationFrame(draw);
  }
  draw();
}

async function boot() {
  initHeroSwarm();
  OVERVIEW = await fetch("/api/overview").then((r) => r.json());
  renderOverview();
  renderNavbar();
  renderActiveModule();

  document.querySelectorAll(".frame-tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      const mod = tile.dataset.mod;
      if (mod === "pulse") {
        document.getElementById("pulso-section").scrollIntoView({ behavior: "smooth" });
      } else {
        selectModule(mod);
        document.getElementById("modules-anchor").scrollIntoView({ behavior: "smooth" });
      }
    });
  });
}

boot();
