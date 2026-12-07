/* IAntofagasta Web App Controller */

let OVERVIEW = null;
let CITY_DATA = null;
let ACTIVE_MOD = "consultor";
const CHAT_HISTORY = [];
let LAST_CONSULTOR_SCENARIO = localStorage.getItem("iantofagasta_last_scenario") || "";
let EMPATHY_SUBTAB = "mapa";
let ACTIVE_COUPLED_STATE = null;
let LEAFLET_MAP = null;
let FG_ACTORS = [
  { name: "Dirigenta Vecinal Norte", macrozona: "Norte", quintil: "Q1", role_note: "Junta de vecinos y familias" },
  { name: "Comerciante Centro", macrozona: "Centro-Norte", quintil: "Q3", role_note: "Pyme local / comercio" },
  { name: "Profesional Sector Sur", macrozona: "Sur", quintil: "Q5", role_note: "Servicios / Minería" },
  { name: "Estudiante / Joven", macrozona: "Todas", quintil: "Q2", role_note: "Educación superior y movilidad" },
];

const MODULES = [
  { id: "consultor", label: "💬 Consultor General", desc: "Preguntas abiertas, segmentación en 10 criterios, condiciones opcionales y futurología hasta 2050." },
  { id: "noticia_futuro", label: "📰 Noticia & Proyección", desc: "Ingresa fecha futura, noticia actual y filtros poblacionales para proyectar ciudad, discurso, focus group y mapas Osterwalder." },
  { id: "simulador_global", label: "⚡ Simulador Global & A/B", desc: "14 parámetros acoplados (economía, agua, vivienda, educación, seguridad) + comparador A vs. B." },
  { id: "feedforward", label: "🔭 FeedForward Estratégico", desc: "Cruce prospectivo con ERI, EMRA, ERD, ECLP 2050 y Corredor Bioceánico de Capricornio." },
  { id: "ciudad_viva", label: "🏙️ Ciudad Viva & Democracia", desc: "Simulación animada sobre 3.171 manzanas reales de Antofagasta y termómetro democrático." },
  { id: "territorio", label: "🗺️ Mapa & Territorio", desc: "Mapa interactivo Leaflet sobre 3.184 manzanas censales, colegios, CESFAM, seguridad y parques." },
  { id: "educacion", label: "🎓 Educación & Servicios", desc: "Matrícula, SIMCE, PAES/PSU, IDPS y red de establecimientos, salud y servicios públicos." },
  { id: "vivienda_seia", label: "🏗️ Vivienda, Movilidad & SEIA", desc: "Campamentos, arriendo, corredores viales, cartera SEIA, SINIM y validación histórica 2017–2024." },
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

  const f1 = document.getElementById("f1-stat");
  if (f1) f1.textContent = `Dem. ${demScore}/100 · ${pulse.pop_today.toLocaleString("es-CL")} hab.`;
  const f6 = document.getElementById("f6-stat");
  if (f6) f6.textContent = `Aire ${heat.base_tmax_c}°C · Mar ${heat.bahia_sst_c}°C`;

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

const PILLARS = [
  { id: "observatorio", kicker: "Pilar 1 · Presente", title: "Observatorio Ciudadano", mods: ["ciudad_viva", "territorio", "educacion", "vivienda_seia"] },
  { id: "futuro", kicker: "Pilar 2 · Prospectiva", title: "Laboratorio de Futuro", mods: ["noticia_futuro", "simulador_global", "feedforward", "adaptacion", "clima"] },
  { id: "ciudadania", kicker: "Pilar 3 · IA & Voto", title: "Inteligencia Ciudadana", mods: ["consultor", "empatia", "electoral"] },
  { id: "datos", kicker: "Pilar 4 · Evidencia", title: "Datos & Calibración", mods: ["perfil"] },
];
let ACTIVE_PILLAR = "ciudadania";

function renderContextRibbon() {
  const rib = document.getElementById("context-ribbon");
  if (!rib) return;
  const simLabel = ACTIVE_COUPLED_STATE
    ? `⚡ Escenario B (${ACTIVE_COUPLED_STATE.target_year}) acoplado · Felicidad ${ACTIVE_COUPLED_STATE.kpis.happiness_10}/10`
    : "● Hoy Real (2026) · Censo 2024 + Open-Meteo";
  const chatSnippet = LAST_CONSULTOR_SCENARIO
    ? `💬 Último escenario: "${LAST_CONSULTOR_SCENARIO.slice(0, 52)}${LAST_CONSULTOR_SCENARIO.length > 52 ? "…" : ""}"`
    : "";
  rib.innerHTML = `
    <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
      <strong style="color:${ACTIVE_COUPLED_STATE ? "var(--gold)" : "var(--mint)"};">${simLabel}</strong>
      ${chatSnippet ? `<span class="muted">${chatSnippet}</span>` : ""}
    </div>
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
      ${LAST_CONSULTOR_SCENARIO ? `<button class="nav-btn" id="rib_to_emp" style="padding:5px 11px;font-size:0.74rem;">🧠 Llevar a Empatía / Focus</button>` : ""}
      ${ACTIVE_COUPLED_STATE ? `<button class="nav-btn" id="rib_reset" style="padding:5px 11px;font-size:0.74rem;">↺ Restablecer a Hoy</button>` : ""}
      <button class="nav-btn" id="rib_export_pdf" style="padding:5px 11px;font-size:0.74rem;border-color:rgba(103,232,249,0.45);color:var(--sky);">📄 Exportar PDF</button>
    </div>
  `;
  const toEmp = document.getElementById("rib_to_emp");
  if (toEmp) toEmp.onclick = () => selectModule("empatia");
  const rst = document.getElementById("rib_reset");
  if (rst) rst.onclick = () => { ACTIVE_COUPLED_STATE = null; renderContextRibbon(); renderActiveModule(); };
  const exp = document.getElementById("rib_export_pdf");
  if (exp) exp.onclick = exportSimulationToPdf;
}

function exportSimulationToPdf() {
  const report = document.getElementById("print-report");
  const panel = document.getElementById("module-panel");
  if (!report || !panel) return;

  const meta = MODULES.find((m) => m.id === ACTIVE_MOD) || { label: ACTIVE_MOD, desc: "" };
  const nowStr = new Date().toLocaleString("es-CL");

  // Capture all query parameters (inputs, selects, textareas, active chips)
  const paramsList = [];
  panel.querySelectorAll(".field").forEach((f) => {
    const lbl = f.querySelector("label")?.innerText?.trim();
    const inp = f.querySelector("input, select, textarea");
    if (!lbl || !inp) return;
    if (inp.type === "checkbox") {
      paramsList.push(`<li><strong>${lbl}:</strong> ${inp.checked ? "Sí" : "No"}</li>`);
    } else {
      const val = inp.tagName === "SELECT" ? (inp.options[inp.selectedIndex]?.text || inp.value) : inp.value;
      if (val && val.trim()) {
        paramsList.push(`<li><strong>${lbl}:</strong> ${val.replace(/\n/g, "<br/>")}</li>`);
      }
    }
  });
  panel.querySelectorAll(".chip-group").forEach((cg) => {
    const sel = [...cg.querySelectorAll(".chip.selected")].map((c) => c.innerText.trim());
    if (sel.length) paramsList.push(`<li><strong>Selección (${cg.id}):</strong> ${sel.join(", ")}</li>`);
  });

  // Capture rendered results container (or full panel if no dedicated output box)
  const outEl = panel.querySelector("#nf_out, #ff_out, #sg_out, #fg_out, #em_out, #h_out, #el_out, #chat_box") || panel;
  const resultsHtml = outEl.innerHTML && outEl.innerHTML.trim()
    ? outEl.innerHTML
    : `<p><em>Sin resultados generados aún en este módulo.</em></p>`;

  report.innerHTML = `
    <div class="pr-meta">
      <h1 style="font-family:'Instrument Serif',Georgia,serif;font-size:20pt;margin-bottom:4px;">IAntofagasta · Gemelo Digital Urbano (CUT 02101)</h1>
      <div><strong>Módulo:</strong> ${meta.label} · <strong>Exportado:</strong> ${nowStr}</div>
      <div>${meta.desc}</div>
    </div>
    <div class="pr-params">
      <strong style="display:block;margin-bottom:6px;">Parámetros de Consulta y Simulación</strong>
      <ul style="padding-left:18px;display:flex;flex-direction:column;gap:3px;">${paramsList.join("") || "<li>Consulta estándar sin filtros adicionales</li>"}</ul>
    </div>
    <div class="pr-results">
      <h2 style="font-size:13pt;margin-bottom:10px;">Resultados y Hallazgos</h2>
      ${resultsHtml}
    </div>
  `;
  window.print();
}

function renderNavbar() {
  const pNav = document.getElementById("pillar-navbar");
  const curPillar = PILLARS.find((p) => p.mods.includes(ACTIVE_MOD)) || PILLARS[0];
  ACTIVE_PILLAR = curPillar.id;
  if (pNav) {
    pNav.innerHTML = PILLARS.map((p) => `
      <button class="pillar-btn ${p.id === ACTIVE_PILLAR ? "active" : ""}" data-pil="${p.id}">
        <div class="p-kicker">${p.kicker}</div>
        <div class="p-title">${p.title}</div>
      </button>
    `).join("");
    pNav.querySelectorAll(".pillar-btn").forEach((b) => {
      b.addEventListener("click", () => {
        const pil = PILLARS.find((p) => p.id === b.dataset.pil);
        if (pil) selectModule(pil.mods[0]);
      });
    });
  }

  const nav = document.getElementById("module-navbar");
  const subMods = MODULES.filter((m) => curPillar.mods.includes(m.id));
  nav.innerHTML = subMods.map((m) => `
    <button class="nav-btn ${m.id === ACTIVE_MOD ? "active" : ""}" data-mod="${m.id}">${m.label}</button>
  `).join("");
  nav.querySelectorAll(".nav-btn").forEach((b) => {
    b.addEventListener("click", () => selectModule(b.dataset.mod));
  });
  renderContextRibbon();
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

function buildFilterHtml(prefix, openByDefault = false) {
  const fo = OVERVIEW.filter_options;
  const fields = [
    ["macrozona", "Macrozona"], ["age_group", "Tramo Etario"], ["sex", "Género"],
    ["quintil", "Quintil Ingresos"], ["employment_formality", "Formalidad Laboral"],
    ["education_level", "Nivel Educacional"], ["household_type", "Composición Familiar"],
    ["economic_sector", "Sector Económico"], ["migration_origin", "Migración"],
  ];
  return `
    <details ${openByDefault ? "open" : ""} style="margin-bottom:14px;background:#1e222d;border:1px solid var(--border);border-radius:12px;padding:10px 14px;">
      <summary style="cursor:pointer;font-size:0.84rem;font-weight:600;color:var(--mint);">🎛️ C) Listas Desplegables de Población (Segmento a consultar)</summary>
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

async function renderActiveModule() {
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
  } else if (ACTIVE_MOD === "noticia_futuro") {
    panel.innerHTML = `
      <div class="form-grid">
        <div class="field"><label>📅 A) Fecha del Hito Futuro</label><input type="date" id="nf_date" value="2034-08-15" min="2026-12-06" max="2050-12-31"/></div>
        <div class="field"><label>🤖 Motor IA</label><select id="nf_backend"><option value="auto">auto (Ollama / Gemini)</option><option value="ollama">ollama (local)</option><option value="gemini">gemini</option><option value="offline">offline</option></select></div>
      </div>
      <div class="field" style="margin-bottom:14px;">
        <label>📰 B) Noticia o Información de Hoy (para proyectar evolución de la ciudad)</label>
        <textarea id="nf_news" rows="5" placeholder="Pega aquí una noticia larga o describe el hecho actual (ej: Se aprueba nuevo proyecto portuario y planta desaladora en la zona norte de Antofagasta junto a cambios en la tarifa eléctrica...)" style="width:100%;background:var(--surface-2);color:#fff;border:1px solid var(--border);border-radius:10px;padding:12px 14px;font-family:inherit;resize:vertical;"></textarea>
      </div>
      ${buildFilterHtml("nf", true)}
      <button class="btn-primary" id="nf_run">Simular Evolución al Horizonte Futuro</button>
      <div id="nf_out" style="margin-top:20px;"></div>
    `;
    document.getElementById("nf_run").onclick = async () => {
      const newsTxt = document.getElementById("nf_news").value.trim();
      if (!newsTxt) {
        document.getElementById("nf_out").innerHTML = `<p style="color:var(--coral);">Ingresa una noticia o relato en el campo B antes de simular.</p>`;
        return;
      }
      document.getElementById("nf_out").innerHTML = `<p class="muted">Proyectando condiciones estructurales, grupo focal, análisis de discurso y mapas de Osterwalder...</p>`;
      const res = await fetch("/api/news-projection", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          target_date: document.getElementById("nf_date").value,
          news_text: newsTxt,
          filters: readFilters("nf"),
          backend: document.getElementById("nf_backend").value,
        }),
      }).then((r) => r.json());

      const da = res.discourse_analysis || {};
      const si = res.structural_impacts || {};
      document.getElementById("nf_out").innerHTML = `
        <div class="bench-grid">
          <div class="kpi-box"><div class="kpi-label">Horizonte Simulado</div><div class="kpi-val" style="color:var(--gold);">${res.target_date}</div><div class="kpi-sub">+${res.years_ahead} años desde hoy</div></div>
          <div class="kpi-box"><div class="kpi-label">Población Ciudad Proy.</div><div class="kpi-val" style="color:var(--mint);">${Number(res.projected_city_pop).toLocaleString("es-CL")}</div><div class="kpi-sub">Tmax estival: ${res.projected_tmax_c} °C</div></div>
          <div class="kpi-box"><div class="kpi-label">Subgrupo Seleccionado</div><div class="kpi-val" style="color:var(--sky);">${Number(res.subgroup_pop).toLocaleString("es-CL")}</div><div class="kpi-sub">${res.subgroup_share_pct}% de la comuna</div></div>
          <div class="kpi-box"><div class="kpi-label">Motor IA</div><div class="kpi-val" style="font-size:1rem;">${res.backend_used}</div><div class="kpi-sub">Contexto temporal acoplado</div></div>
        </div>

        <div class="pulse-narrative">
          <strong>🏙️ Evolución Proyectada de Antofagasta al ${res.target_date}:</strong><br/>${res.city_evolution_summary}
        </div>

        <div class="bench-grid">
          <div class="kpi-box"><div class="kpi-label">Urbano / Territorial</div><div style="font-size:0.8rem;margin-top:4px;">${si.urbano_territorial || ""}</div></div>
          <div class="kpi-box"><div class="kpi-label">Económico / Laboral</div><div style="font-size:0.8rem;margin-top:4px;">${si.economico_laboral || ""}</div></div>
          <div class="kpi-box"><div class="kpi-label">Sociodemográfico</div><div style="font-size:0.8rem;margin-top:4px;">${si.sociodemografico || ""}</div></div>
          <div class="kpi-box"><div class="kpi-label">Institucional / Cívico</div><div style="font-size:0.8rem;margin-top:4px;">${si.institucional_civico || ""}</div></div>
        </div>

        <div class="focus-split" style="margin-bottom:20px;">
          <div>
            <div class="field" style="margin-bottom:8px;"><label>🗣️ Grupo Focal Simulado en ${res.target_date}</label></div>
            <div class="chat-box" style="max-height:520px;margin-bottom:0;">
              ${(res.focus_group || []).map((t) => `
                <div class="chat-msg bot" style="margin-bottom:8px;">
                  <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;font-size:0.76rem;">
                    <span><strong style="color:var(--gold);">Ronda ${t.round} · ${t.speaker}</strong> <span class="muted">(${t.segment})</span></span>
                    <span style="color:var(--mint);">${t.stance}</span>
                  </div>
                  <div style="font-size:0.85rem;line-height:1.45;">${t.intervention}</div>
                </div>
              `).join("")}
            </div>
          </div>

          <div style="display:flex;flex-direction:column;gap:12px;">
            <div class="kpi-box">
              <strong>🧠 Análisis de Discurso & Síntesis de Opiniones</strong>
              <p style="font-size:0.8rem;color:var(--orchid);margin:6px 0;"><strong>Tono emocional:</strong> ${da.emotional_tone || ""}</p>
              <p style="font-size:0.82rem;margin-bottom:8px;">${da.opinion_synthesis || ""}</p>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">${(da.key_concepts || []).map((k) => `<span class="badge-pill" style="color:var(--sky);">${k}</span>`).join("")}</div>
            </div>
            <div class="kpi-box">
              <strong>📐 Marcos Discursivos Dominantes</strong>
              <ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(da.dominant_frames || []).map((x) => `<li>${x}</li>`).join("")}</ul>
            </div>
            <div class="kpi-box">
              <strong>⚖️ Consensos y Clivajes</strong>
              <ul style="padding-left:16px;font-size:0.8rem;margin-top:6px;">${(da.consensus_and_cleavages || []).map((x) => `<li>${x}</li>`).join("")}</ul>
            </div>
          </div>
        </div>

        <div class="field" style="margin-bottom:10px;"><label>🧩 Mapas de Empatía estilo Alexander Osterwalder (Públicos Opinantes)</label></div>
        ${(res.osterwalder_empathy_maps || []).map((om) => `
          <div class="osterwalder-card">
            <div class="osterwalder-head">
              <strong style="font-size:0.96rem;color:#fff;">${om.persona_label}</strong>
              <span class="badge-pill" style="color:var(--gold);">${om.segment_tag}</span>
            </div>
            <div class="osterwalder-grid">
              <div class="ost-box"><h5 style="color:var(--sky);">👁️ ¿Qué Ve?</h5><ul>${(om.sees || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
              <div class="ost-box"><h5 style="color:var(--orchid);">💭 ¿Qué Piensa y Siente?</h5><ul>${(om.thinks_and_feels || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
              <div class="ost-box"><h5 style="color:var(--gold);">👂 ¿Qué Escucha?</h5><ul>${(om.hears || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
              <div class="ost-box"><h5 style="color:#cbd5e1;">🗣️ ¿Qué Dice y Hace?</h5><ul>${(om.says_and_does || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
              <div class="ost-box ost-pains"><h5 style="color:var(--coral);">😣 Esfuerzos / Dolores (Pains)</h5><ul>${(om.pains || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
              <div class="ost-box ost-gains"><h5 style="color:var(--mint);">🎯 Resultados / Ganancias (Gains)</h5><ul>${(om.gains || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
            </div>
          </div>
        `).join("")}

        ${(() => {
          const bo = res.behavioral_observatory;
          if (!bo) return "";
          return `
            <div class="field" style="margin:18px 0 10px;"><label>👁️ Observatorio Conductual &amp; Bitácora Etnográfica (COM-B · ${bo.domain_detected})</label></div>
            <div class="pulse-narrative" style="border-left:4px solid var(--sky);margin-bottom:14px;">
              <strong>Lo que la gente HACE (Conducta Revelada):</strong> ${bo.behavioral_synthesis || ""}
            </div>
            <div class="kpi-grid-6" style="grid-template-columns:repeat(5,1fr);margin-bottom:14px;">
              ${(bo.indicators || []).map((ind) => `
                <div class="kpi-box">
                  <div class="kpi-label">${ind.label}</div>
                  <div class="kpi-val" style="color:var(--mint);">${ind.pct}%</div>
                  <div class="kpi-sub">${ind.detail}</div>
                </div>
              `).join("")}
            </div>
            <div class="focus-split" style="margin-bottom:18px;">
              <div>
                <div class="field" style="margin-bottom:8px;"><label>⚖️ Brecha "Dice vs. Hace" (Modelo COM-B)</label></div>
                <div style="display:flex;flex-direction:column;gap:10px;">
                  ${(bo.say_do_gaps || []).map((g) => `
                    <div class="kpi-box">
                      <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:6px;">
                        <span style="font-size:0.74rem;color:var(--gold);font-weight:600;">Barrera COM-B: ${g.comb_barrier}</span>
                        <span class="badge-pill" style="color:var(--coral);">Brecha ~${g.gap_magnitude_pct}%</span>
                      </div>
                      <div style="font-size:0.8rem;margin-bottom:4px;"><strong style="color:var(--sky);">💬 Dicen:</strong> ${g.declared_attitude}</div>
                      <div style="font-size:0.8rem;"><strong style="color:var(--mint);">🚶 Hacen:</strong> ${g.observed_behavior}</div>
                    </div>
                  `).join("")}
                </div>
              </div>
              <div>
                <div class="field" style="margin-bottom:8px;"><label>📓 Crónica del Meta-Observador No Participante</label></div>
                <div style="display:flex;flex-direction:column;gap:10px;">
                  ${(bo.ethnographic_log || []).map((l) => `
                    <div class="kpi-box">
                      <div style="font-size:0.76rem;color:var(--orchid);font-weight:600;margin-bottom:4px;">${l.window} · ${l.node}</div>
                      <div style="font-size:0.8rem;color:#cbd5e1;">${l.observed_conduct}</div>
                    </div>
                  `).join("")}
                </div>
              </div>
            </div>
          `;
        })()}

        <div class="kpi-box" style="margin-top:16px;border-left:4px solid var(--gold);background:rgba(255,224,102,0.06);">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:8px;">
            <div>
              <strong style="color:var(--gold);font-size:0.95rem;">🎬 Guión Base para Video Corto RRSS (&lt; 60 seg)</strong>
              <span class="muted" style="font-size:0.75rem;margin-left:8px;">(~${Math.max(15, Math.round((res.rrss_video_script || "").split(/\s+/).length / 2.4))} seg de locución)</span>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button class="btn-primary" id="nf_copy_script" style="padding:6px 14px;font-size:0.78rem;">📋 Copiar Guión</button>
              <button class="nav-btn" id="nf_export_pdf" style="padding:6px 14px;font-size:0.78rem;border-color:rgba(103,232,249,0.45);color:var(--sky);">📄 Exportar Todo (PDF)</button>
            </div>
          </div>
          <p id="nf_script_txt" style="font-size:0.92rem;line-height:1.58;color:#f8fafc;white-space:pre-line;">${res.rrss_video_script || ""}</p>
        </div>
      `;
      const copyBtn = document.getElementById("nf_copy_script");
      if (copyBtn) {
        copyBtn.onclick = async () => {
          const txt = document.getElementById("nf_script_txt")?.innerText || "";
          if (navigator.clipboard) await navigator.clipboard.writeText(txt);
          copyBtn.textContent = "✅ Guión Copiado";
          setTimeout(() => { copyBtn.textContent = "📋 Copiar Guión"; }, 2200);
        };
      }
      const expBtn = document.getElementById("nf_export_pdf");
      if (expBtn) expBtn.onclick = exportSimulationToPdf;
    };
  } else if (ACTIVE_MOD === "simulador_global") {
    panel.innerHTML = `
      <div class="pulse-narrative">
        <strong>Acoplamiento Sistémico & Comparador A vs. B</strong>: ajusta los 14 parámetros de futuro para comparar un <strong>Escenario A (Tendencial)</strong> frente a tu <strong>Escenario B (Intervención)</strong>. Al ejecutar, también actualiza en tiempo real los pesos emocionales de <strong>Ciudad Viva & Democracia</strong>.
      </div>
      <div class="form-grid">
        <div class="field"><label>📅 Año Objetivo (2026–2050)</label><input type="number" id="sg_year" value="2035" min="2026" max="2050"/></div>
        <div class="field"><label>🗺️ Foco Territorial</label><select id="sg_mz"><option value="Todas">Todas</option>${OVERVIEW.filter_options.macrozona.map((m) => `<option>${m}</option>`).join("")}</select></div>
        <div class="field"><label>⛏️ Ciclo Cobre/Litio (%)</label><input type="number" id="sg_cu" value="12" min="-20" max="30" step="2"/></div>
        <div class="field"><label>🤖 Automatización Minera (%)</label><input type="number" id="sg_auto" value="20" min="0" max="50" step="5"/></div>
        <div class="field"><label>🏘️ Inflación Arriendo (%)</label><input type="number" id="sg_rent" value="4.0" min="0" max="15" step="0.5"/></div>
        <div class="field"><label>🧱 Vivienda Social / año</label><input type="number" id="sg_hou" value="1600" min="0" max="3000" step="100"/></div>
        <div class="field"><label>🚌 Mejora Transporte Público (0–1)</label><input type="number" id="sg_tr" value="0.7" min="0" max="1" step="0.05"/></div>
        <div class="field"><label>🌳 Áreas Verdes (+m²/hab)</label><input type="number" id="sg_gr" value="2.2" min="0" max="4" step="0.2"/></div>
        <div class="field"><label>💧 Agua Desalada Urbana (%)</label><input type="number" id="sg_wat" value="90" min="40" max="100" step="5"/></div>
        <div class="field"><label>🌫️ Reducción PM10 (%)</label><input type="number" id="sg_pm" value="25" min="0" max="50" step="5"/></div>
        <div class="field"><label>🌡️ Anomalía Tmax (°C)</label><input type="number" id="sg_tm" value="1.1" min="0" max="3.5" step="0.1"/></div>
        <div class="field"><label>🎓 Inversión Educación (0–1)</label><input type="number" id="sg_edu" value="0.7" min="0" max="1" step="0.05"/></div>
        <div class="field"><label>🏥 Capacidad CESFAM (0–1)</label><input type="number" id="sg_ces" value="0.65" min="0" max="1" step="0.05"/></div>
        <div class="field"><label>🛡️ Seguridad y Luminarias (0–1)</label><input type="number" id="sg_saf" value="0.7" min="0" max="1" step="0.05"/></div>
        <div class="field"><label>🗳️ Presupuesto Participativo (%)</label><input type="number" id="sg_par" value="8" min="0" max="15" step="1"/></div>
      </div>
      <div style="display:flex;gap:14px;align-items:center;margin-bottom:16px;flex-wrap:wrap;">
        <label style="font-size:0.84rem;"><input type="checkbox" id="sg_sub" checked/> Subsidio Agua/Luz Q1–Q2 en Escenario B</label>
        <button class="btn-primary" id="sg_run">Comparar Tendencial (A) vs. Intervención (B)</button>
      </div>
      <div id="sg_out"></div>
    `;
    const runCoupled = async () => {
      const y = Number(document.getElementById("sg_year").value);
      const mz = document.getElementById("sg_mz").value;
      const baseA = {
        label: "A · Tendencial", target_year: y, territorial_focus: "Todas",
        copper_lithium_cycle_pct: 2, mining_automation_pct: 25, rent_inflation_pct: 6.5,
        social_housing_units_yr: 450, public_transit_improvement: 0.2, green_areas_m2_gain: 0.4,
        desalination_urban_share_pct: 70, utility_subsidy_q1_q2: false, pm10_reduction_pct: 5,
        tmax_anomaly_c: Number(document.getElementById("sg_tm").value),
        edu_investment_boost: 0.2, cesfam_capacity_boost: 0.2, public_safety_lighting_boost: 0.2, participatory_budget_pct: 2,
      };
      const intB = {
        label: "B · Intervención", target_year: y, territorial_focus: mz,
        copper_lithium_cycle_pct: Number(document.getElementById("sg_cu").value),
        mining_automation_pct: Number(document.getElementById("sg_auto").value),
        rent_inflation_pct: Number(document.getElementById("sg_rent").value),
        social_housing_units_yr: Number(document.getElementById("sg_hou").value),
        public_transit_improvement: Number(document.getElementById("sg_tr").value),
        green_areas_m2_gain: Number(document.getElementById("sg_gr").value),
        desalination_urban_share_pct: Number(document.getElementById("sg_wat").value),
        utility_subsidy_q1_q2: document.getElementById("sg_sub").checked,
        pm10_reduction_pct: Number(document.getElementById("sg_pm").value),
        tmax_anomaly_c: Number(document.getElementById("sg_tm").value),
        edu_investment_boost: Number(document.getElementById("sg_edu").value),
        cesfam_capacity_boost: Number(document.getElementById("sg_ces").value),
        public_safety_lighting_boost: Number(document.getElementById("sg_saf").value),
        participatory_budget_pct: Number(document.getElementById("sg_par").value),
      };
      const res = await fetch("/api/coupled-scenario", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario_a: baseA, scenario_b: intB }),
      }).then((r) => r.json());
      ACTIVE_COUPLED_STATE = res.scenario_b;
      const ka = res.scenario_a.kpis, kb = res.scenario_b.kpis, d = res.deltas;
      const rows = [
        ["Felicidad Ciudadana (/10)", ka.happiness_10, kb.happiness_10, d.happiness_10],
        ["Calidad de Vida (/10)", ka.qol_10, kb.qol_10, d.qol_10],
        ["Pobreza Multidimensional (%)", ka.poverty_multidim_pct, kb.poverty_multidim_pct, d.poverty_multidim_pct],
        ["Salud Democrática (0–100)", ka.democracy_index, kb.democracy_index, d.democracy_index],
        ["Percepción Seguridad (%)", ka.safety_perception_pct, kb.safety_perception_pct, d.safety_perception_pct],
        ["SIMCE Lectura (pts)", ka.simce_lectura_proj, kb.simce_lectura_proj, d.simce_lectura_proj],
        ["PAES Promedio (pts)", ka.paes_promedio_proj, kb.paes_promedio_proj, d.paes_promedio_proj],
        ["PM10 Urbano (µg/m³)", ka.pm10_ugm3, kb.pm10_ugm3, d.pm10_ugm3],
        ["Urgencias Resp. (/10k hab.)", ka.urgencias_resp_10k, kb.urgencias_resp_10k, d.urgencias_resp_10k],
        ["Aprobación Electoral (%)", ka.approval_pct, kb.approval_pct, d.approval_pct],
      ];
      document.getElementById("sg_out").innerHTML = `
        <p class="muted" style="margin-bottom:10px;">Escenario B acoplado a <strong>Ciudad Viva</strong>: Feliz ${(res.scenario_b.mood_weights.feliz * 100).toFixed(0)}% · Cívica ${(res.scenario_b.mood_weights.civica * 100).toFixed(0)}% · Demanda ${(res.scenario_b.mood_weights.demanda * 100).toFixed(0)}% · Estrés ${(res.scenario_b.mood_weights.estres * 100).toFixed(0)}%.</p>
        <table class="data-tbl">
          <thead><tr><th>Indicador Sistémico (${y})</th><th>A · Tendencial</th><th>B · Intervención</th><th>Delta (B − A)</th></tr></thead>
          <tbody>${rows.map((r) => `<tr><td>${r[0]}</td><td>${r[1]}</td><td><strong>${r[2]}</strong></td><td style="color:${r[3] >= 0 ? "#2ef2b8" : "#fb7185"};">${r[3] >= 0 ? "+" : ""}${r[3]}</td></tr>`).join("")}</tbody>
        </table>
      `;
    };
    runCoupled();
    document.getElementById("sg_run").onclick = runCoupled;
  } else if (ACTIVE_MOD === "territorio") {
    panel.innerHTML = `
      <div class="form-grid" style="margin-bottom:12px;">
        <div class="field"><label>🎨 Colorear manzanas por</label>
          <select id="map_metric">
            <option value="precariedad_pct">Precariedad Habitacional (%)</option>
            <option value="escolaridad">Escolaridad Promedio (años)</option>
            <option value="dist_salud_m">Distancia a Salud / CESFAM (m)</option>
            <option value="dist_escuela_m">Distancia a Escuela / Liceo (m)</option>
            <option value="dist_policia_m">Distancia a Seguridad / Policía (m)</option>
          </select>
        </div>
        <div class="field"><label>📍 Capas de Servicios Públicos</label>
          <div style="display:flex;gap:12px;flex-wrap:wrap;padding-top:8px;font-size:0.8rem;">
            <label><input type="checkbox" class="poi-chk" value="Educación" checked/> 🎓 Educación</label>
            <label><input type="checkbox" class="poi-chk" value="Salud" checked/> 🏥 Salud</label>
            <label><input type="checkbox" class="poi-chk" value="Seguridad y Emergencia" checked/> 🛡️ Seguridad</label>
            <label><input type="checkbox" class="poi-chk" value="Áreas Verdes"/> 🌳 Parques</label>
          </div>
        </div>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;font-size:0.76rem;color:var(--muted);margin-bottom:6px;flex-wrap:wrap;gap:8px;">
        <span>🧭 Orientación panorámica: <strong style="color:var(--text);">← Norte (La Portada) · Sur (Coloso) → | ↑ Cerros · ↓ Bahía San Jorge (Mar)</strong></span>
        <span>Haz clic en cualquier manzana o servicio para ver sus datos</span>
      </div>
      <div id="leaflet-map" style="height:490px;border-radius:14px;border:1px solid var(--border);overflow:hidden;background:#090d14;"></div>
    `;
    const mdata = await fetch("/api/map-layers").then((r) => r.json());
    if (LEAFLET_MAP) { LEAFLET_MAP.remove(); LEAFLET_MAP = null; }
    LEAFLET_MAP = L.map("leaflet-map", {
      center: [-23.635, -70.395],
      zoom: 12,
      rotate: true,
      bearing: -86,
      touchRotate: true,
      rotateControl: { closeOnZeroBearing: false },
    });
    const osmDark = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
      className: "dark-osm-tiles",
    }).addTo(LEAFLET_MAP);
    const esriSat = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      attribution: "Tiles &copy; Esri",
      maxZoom: 18,
    });
    L.control.layers({ "Mapa Oscuro (OSM)": osmDark, "Satélite (Esri)": esriSat }, null, { position: "topright" }).addTo(LEAFLET_MAP);
    const blockLayer = L.layerGroup().addTo(LEAFLET_MAP);
    const poiLayer = L.layerGroup().addTo(LEAFLET_MAP);

    const drawBlocks = () => {
      blockLayer.clearLayers();
      const metric = document.getElementById("map_metric").value;
      for (const b of mdata.manzanas) {
        const val = Number(b[metric] || 0);
        let color = "#2ef2b8";
        if (metric === "escolaridad") {
          color = val >= 12.5 ? "#2ef2b8" : (val >= 11 ? "#ffe066" : "#fb7185");
        } else if (metric === "precariedad_pct") {
          color = val > 18 ? "#fb7185" : (val > 6 ? "#ffe066" : "#2ef2b8");
        } else {
          color = val > 1200 ? "#fb7185" : (val > 600 ? "#ffe066" : "#2ef2b8");
        }
        L.circleMarker([b.lat, b.lon], { radius: 2.3, color, fillColor: color, fillOpacity: 0.55, weight: 0 })
          .bindPopup(`<strong>${b.macrozona}</strong><br/>Pob. Censo 2024: ${b.pop}<br/>Precariedad: ${b.precariedad_pct}%<br/>Escolaridad: ${b.escolaridad} años<br/>Dist. Salud: ${b.dist_salud_m}m · Escuela: ${b.dist_escuela_m}m`)
          .addTo(blockLayer);
      }
    };
    const drawPois = () => {
      poiLayer.clearLayers();
      const activeDoms = new Set([...document.querySelectorAll(".poi-chk:checked")].map((c) => c.value));
      const domColor = { "Educación": "#68e1fd", "Salud": "#fb7185", "Seguridad y Emergencia": "#ffe066", "Servicios Públicos y Cívicos": "#f5a3ff", "Áreas Verdes": "#2ef2b8" };
      for (const p of mdata.pois) {
        if (!activeDoms.has(p.domain)) continue;
        const col = domColor[p.domain] || "#ffffff";
        L.circleMarker([p.lat, p.lon], { radius: 5, color: "#0e1015", weight: 1.2, fillColor: col, fillOpacity: 0.92 })
          .bindPopup(`<strong>${p.name}</strong><br/>${p.domain} · ${p.subcategory}`)
          .addTo(poiLayer);
      }
    };
    drawBlocks();
    drawPois();
    document.getElementById("map_metric").onchange = drawBlocks;
    document.querySelectorAll(".poi-chk").forEach((c) => c.onchange = drawPois);
  } else if (ACTIVE_MOD === "educacion") {
    const edu = await fetch("/api/education").then((r) => r.json());
    const avgLect = (edu.by_macrozona.reduce((s, r) => s + Number(r.simce_lectura_prom || 0), 0) / Math.max(edu.by_macrozona.length, 1)).toFixed(1);
    const avgMat = (edu.by_macrozona.reduce((s, r) => s + Number(r.simce_matematica_prom || 0), 0) / Math.max(edu.by_macrozona.length, 1)).toFixed(1);
    const slep = edu.by_dependencia.find((d) => d.dependencia.includes("SLEP")) || {};
    const pag = edu.by_dependencia.find((d) => d.dependencia.includes("Pagado")) || {};
    const gapPaes = Math.round(Number(pag.paes_promedio || 745) - Number(slep.paes_promedio || 542));
    panel.innerHTML = `
      <div class="bench-grid">
        <div class="kpi-box"><div class="kpi-label">SIMCE Lectura Comunal</div><div class="kpi-val" style="color:var(--sky);">${avgLect}</div><div class="kpi-sub">Ref. Nacional 2024: 278 pts</div></div>
        <div class="kpi-box"><div class="kpi-label">SIMCE Matemática Comunal</div><div class="kpi-val" style="color:var(--gold);">${avgMat}</div><div class="kpi-sub">Ref. Nacional 2024: 264 pts</div></div>
        <div class="kpi-box"><div class="kpi-label">PAES SLEP / Municipal</div><div class="kpi-val" style="color:var(--mint);">${slep.paes_promedio || "—"}</div><div class="kpi-sub">Continuidad Sup: ${slep.continuidad_sup_pct || "—"}%</div></div>
        <div class="kpi-box"><div class="kpi-label">Brecha PAES Pagado vs SLEP</div><div class="kpi-val" style="color:var(--coral);">+${gapPaes} pts</div><div class="kpi-sub">Desafío equidad educativa</div></div>
      </div>
      <div class="form-grid" style="margin-bottom:16px;">
        <div id="edu_simce_chart" style="height:300px;"></div>
        <div id="edu_dep_chart" style="height:300px;"></div>
      </div>
      <div class="field" style="margin-bottom:8px;"><label>📊 Resumen Territorial de Educación (Censo 2024 + OSM + MINEDUC/SIMCE/PAES)</label></div>
      <table class="data-tbl" style="margin-bottom:18px;">
        <thead><tr><th>Macrozona</th><th>Establec.</th><th>Matrícula Est.</th><th>Pob. 6–17</th><th>Escolaridad 18+</th><th>SIMCE Lect.</th><th>SIMCE Mat.</th><th>PAES Prom.</th><th>Dist. Escuela</th></tr></thead>
        <tbody>${edu.by_macrozona.map((r) => `<tr><td>${r.macrozona}</td><td>${r.establecimientos}</td><td>${Number(r.matricula_total).toLocaleString("es-CL")}</td><td>${(Number(r.poblacion_6_13) + Number(r.poblacion_14_17)).toLocaleString("es-CL")}</td><td>${r.escolaridad_18_prom} años</td><td>${r.simce_lectura_prom}</td><td>${r.simce_matematica_prom}</td><td><strong>${r.paes_promedio}</strong></td><td>${r.dist_escuela_m_prom} m</td></tr>`).join("")}</tbody>
      </table>
      <div class="field" style="margin-bottom:8px;"><label>🏫 Establecimientos y Entidades Educacionales (Top 25 por matrícula)</label></div>
      <table class="data-tbl">
        <thead><tr><th>Establecimiento</th><th>Nivel</th><th>Dependencia</th><th>Macrozona</th><th>Matrícula</th><th>SIMCE L/M</th><th>PAES Prom.</th><th>IDPS Conv.</th></tr></thead>
        <tbody>${edu.establecimientos.slice(0, 25).map((e) => `<tr><td>${e.name}</td><td>${e.nivel}</td><td>${e.dependencia}</td><td>${e.macrozona}</td><td>${e.matricula_est}</td><td>${e.simce_lectura || "—"} / ${e.simce_matematica || "—"}</td><td>${e.paes_promedio || "—"}</td><td>${e.idps_convivencia}</td></tr>`).join("")}</tbody>
      </table>
    `;
    Plotly.newPlot("edu_simce_chart", [
      { x: edu.by_macrozona.map((r) => r.macrozona), y: edu.by_macrozona.map((r) => r.simce_lectura_prom), name: "SIMCE Lectura", type: "bar", marker: { color: "#68e1fd" } },
      { x: edu.by_macrozona.map((r) => r.macrozona), y: edu.by_macrozona.map((r) => r.simce_matematica_prom), name: "SIMCE Matemática", type: "bar", marker: { color: "#ffe066" } },
    ], { title: "SIMCE Promedio por Macrozona", barmode: "group", paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: "#e2e8f0" } });
    Plotly.newPlot("edu_dep_chart", [
      { x: edu.by_dependencia.map((r) => r.dependencia), y: edu.by_dependencia.map((r) => r.paes_promedio), name: "PAES Promedio", type: "bar", marker: { color: "#2ef2b8" } },
    ], { title: "PAES Promedio por Dependencia", paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: "#e2e8f0" } });
  } else if (ACTIVE_MOD === "vivienda_seia") {
    const cs = await fetch("/api/city-systems").then((r) => r.json());
    panel.innerHTML = `
      <div class="field" style="margin-bottom:8px;"><label>🏘️ Vivienda, Campamentos (MINVU) y Arriendo por Macrozona</label></div>
      <table class="data-tbl" style="margin-bottom:18px;">
        <thead><tr><th>Macrozona</th><th>Hogares</th><th>Viv. Irrecuperables</th><th>Allegados</th><th>Camión Aljibe</th><th>Campamentos</th><th>Arriendo Prom.</th></tr></thead>
        <tbody>${cs.housing.map((r) => `<tr><td>${r.macrozona}</td><td>${r.hogares_censo24.toLocaleString("es-CL")}</td><td>${r.viv_irrecuperables.toLocaleString("es-CL")}</td><td>${r.hog_allegados.toLocaleString("es-CL")}</td><td>${r.viv_camion_aljibe}</td><td>${r.campamentos_est} (~${r.familias_camp.toLocaleString("es-CL")} fam.)</td><td>$${r.arriendo_prom_clp.toLocaleString("es-CL")}</td></tr>`).join("")}</tbody>
      </table>
      <div class="field" style="margin-bottom:8px;"><label>🏗️ Timeline Cartera Estratégica SEIA / BIP (2026–2033) & Presupuesto SINIM ($156.933M CLP)</label></div>
      <div class="timeline-grid">
        ${cs.seia_projects.map((p) => `
          <div class="timeline-card">
            <div style="font-size:0.72rem;color:var(--sky);font-weight:600;">${p.horizonte} · $${p.inversion_musd}M USD</div>
            <div style="font-weight:600;margin:4px 0;color:#fff;">${p.proyecto}</div>
            <div class="muted">${p.sector} · ${p.macrozona}</div>
            <div style="margin-top:6px;"><span class="badge-pill" style="color:var(--mint);">${p.estado}</span></div>
          </div>
        `).join("")}
      </div>
      <div class="field" style="margin-bottom:8px;"><label>🚌 Semáforo de Corredores de Movilidad & Validación Histórica Censo 2017→2024</label></div>
      <div class="form-grid">
        <table class="data-tbl">
          <thead><tr><th>Corredor</th><th>Flujo/día</th><th>Vel. Punta</th><th>Carga TP</th></tr></thead>
          <tbody>${cs.mobility.map((m) => {
            const v = Number(m.vel_punta_kmh);
            const col = v < 18 ? "#fb7185" : (v < 24 ? "#ffe066" : "#2ef2b8");
            const lbl = v < 18 ? "Congestión" : (v < 24 ? "Moderado" : "Fluido");
            return `<tr><td>${m.corredor}</td><td>${m.flujo_estimado_dia.toLocaleString("es-CL")}</td><td><span class="traffic-pill" style="background:${col};color:#111827;">${v} km/h · ${lbl}</span></td><td>${m.carga_tp_pct}%</td></tr>`;
          }).join("")}</tbody>
        </table>
        <table class="data-tbl">
          <thead><tr><th>Macrozona (Backtest)</th><th>Censo 2017</th><th>Censo 2024</th><th>Crecimiento</th></tr></thead>
          <tbody>${cs.backtest.population_2017_2024.map((b) => `<tr><td>${b.macrozona}</td><td>${Number(b.pop_2017).toLocaleString("es-CL")}</td><td>${Number(b.pop_2024).toLocaleString("es-CL")}</td><td style="color:var(--mint);">+${b.crecimiento_real_pct}%</td></tr>`).join("")}</tbody>
        </table>
      </div>
    `;
  } else if (ACTIVE_MOD === "adaptacion") {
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
          <div class="focus-split">
            <div>
              <div class="field" style="margin-bottom:8px;"><label>🎙️ Espacio de Conversación Simulada</label></div>
              <div class="chat-box" style="max-height:540px;margin-bottom:0;">
                ${(res.dialogue || []).map((t) => `
                  <div class="chat-msg bot" style="margin-bottom:8px;">
                    <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;font-size:0.76rem;">
                      <span><strong style="color:var(--gold);">Ronda ${t.round} · ${t.speaker}</strong> <span class="muted">(${t.macrozona} · ${t.quintil})</span></span>
                      <span style="color:var(--mint);">Postura: ${t.stance}</span>
                    </div>
                    <div style="font-size:0.85rem;line-height:1.45;">${t.intervention}</div>
                  </div>
                `).join("")}
              </div>
            </div>
            <div style="display:flex;flex-direction:column;gap:12px;">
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
              <div class="kpi-box">
                <strong>💬 Citas Representativas</strong>
                <ul style="padding-left:16px;font-size:0.78rem;margin-top:6px;display:flex;flex-direction:column;gap:4px;">${(sys.key_quotes || []).map((q) => `<li>${q}</li>`).join("")}</ul>
              </div>
            </div>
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

  const mw = ACTIVE_COUPLED_STATE?.mood_weights;
  const speedMult = mw ? mw.speed_factor : 1.0;
  const pickMoodColor = (i) => {
    if (!mw) return ["#2EF2B8", "#2EF2B8", "#FFE066", "#F5A3FF", "#FB7185"][i % 5];
    const r = Math.random();
    if (r < mw.feliz) return "#2EF2B8";
    if (r < mw.feliz + mw.civica) return "#FFE066";
    if (r < mw.feliz + mw.civica + mw.demanda) return "#F5A3FF";
    return "#FB7185";
  };
  const citizens = Array.from({ length: 180 }, (_, i) => {
    const b1 = blocks[Math.floor(Math.random() * blocks.length)];
    const b2 = pickNearby(b1[1]);
    const r = Math.random();
    const base = (r < 0.52 ? 0.00029 : (r < 0.76 ? 0.00052 : 0.00013)) * speedMult;
    return { nx: b1[0], ny: b1[1], tx: b2[0], ty: b2[1], speed: base * (0.85 + Math.random() * 0.3), size: 2.3 + Math.random() * 1.1, color: pickMoodColor(i) };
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

  const syncBtn = document.getElementById("btn-sync-live");
  if (syncBtn) {
    syncBtn.onclick = async () => {
      syncBtn.textContent = "⏳ Sincronizando...";
      const s = await fetch("/api/sync-live", { method: "POST" }).then((r) => r.json());
      OVERVIEW = await fetch("/api/overview").then((r) => r.json());
      renderOverview();
      syncBtn.textContent = s.weather_ok ? `⚡ En Vivo (${s.live_temp_c}°C · PM10 ${s.live_pm10})` : "⚡ Sincronizado";
    };
  }
}

boot();
