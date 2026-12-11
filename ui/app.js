let currentLang = localStorage.getItem("qrp_lang") || "en";
let activeTicker = "AAPL";
let activeTab = "tab-fundamental";
let activeGroupFilter = "all";
let currentView = "home";
let currentRf = 0.042;
let lastVerdict = null;
let lastMacroData = null;
const loadedTabs = new Set();

// Native Frameless Window Controls (connected to pywebview js_api)
function winMinimize() {
  if (window.pywebview && window.pywebview.api) window.pywebview.api.minimize();
}
function winToggleMax() {
  if (window.pywebview && window.pywebview.api) window.pywebview.api.toggle_maximize();
}
function winClose() {
  if (window.pywebview && window.pywebview.api) window.pywebview.api.close();
  else window.close();
}

function setLanguage(lang) {
  currentLang = lang === "de" ? "de" : "en";
  localStorage.setItem("qrp_lang", currentLang);
  document.documentElement.lang = currentLang;

  document.getElementById("lang-btn-en").className =
    currentLang === "en"
      ? "px-2.5 py-1 rounded-md bg-[#10B981] text-slate-950 font-semibold cursor-pointer transition"
      : "px-2.5 py-1 rounded-md text-slate-400 hover:text-white font-medium cursor-pointer transition";
  document.getElementById("lang-btn-de").className =
    currentLang === "de"
      ? "px-2.5 py-1 rounded-md bg-[#10B981] text-slate-950 font-semibold cursor-pointer transition"
      : "px-2.5 py-1 rounded-md text-slate-400 hover:text-white font-medium cursor-pointer transition";

  const s = UI_STRINGS[currentLang];
  document.getElementById("lbl-nav-home").textContent = s.navHome;
  document.getElementById("lbl-nav-modules").textContent = s.navModules;
  document.getElementById("ticker-search-input").placeholder = s.searchPlaceholder;
  document.getElementById("lbl-glossary-btn").textContent = s.glossaryBtn;

  document.getElementById("home-badge").textContent = s.homeBadge;
  document.getElementById("home-title").textContent = s.homeTitle;
  document.getElementById("home-subtitle").textContent = s.homeSubtitle;
  document.getElementById("home-search-input").placeholder = s.homeSearchPlaceholder;
  document.getElementById("home-launch-btn").textContent = s.homeLaunchBtn;
  document.getElementById("home-coverage-title").textContent = s.homeCoverageTitle;
  document.getElementById("home-coverage-sub").textContent = s.homeCoverageSub;
  document.getElementById("home-directory-title").textContent = s.homeDirectoryTitle;
  document.getElementById("home-directory-sub").textContent = s.homeDirectorySub;

  document.getElementById("pill-all").textContent = s.pillAll;
  document.getElementById("pill-val").textContent = s.pillVal;
  document.getElementById("pill-risk").textContent = s.pillRisk;
  document.getElementById("pill-quant").textContent = s.pillQuant;
  document.getElementById("pill-flow").textContent = s.pillFlow;

  document.getElementById("btn-back-home").textContent = s.backToHome;
  document.getElementById("cat-1").textContent = s.cat1;
  document.getElementById("cat-2").textContent = s.cat2;
  document.getElementById("cat-3").textContent = s.cat3;
  document.getElementById("cat-4").textContent = s.cat4;
  document.getElementById("cat-5").textContent = s.cat5;
  document.getElementById("nav-01").textContent = s.nav01;
  document.getElementById("nav-02").textContent = s.nav02;
  document.getElementById("nav-03").textContent = s.nav03;
  document.getElementById("nav-04").textContent = s.nav04;
  document.getElementById("nav-05").textContent = s.nav05;
  document.getElementById("nav-06").textContent = s.nav06;
  document.getElementById("nav-07").textContent = s.nav07;
  document.getElementById("nav-08").textContent = s.nav08;
  document.getElementById("nav-09").textContent = s.nav09;
  document.getElementById("nav-10").textContent = s.nav10;
  document.getElementById("nav-11").textContent = s.nav11;
  document.getElementById("nav-12").textContent = s.nav12;
  document.getElementById("lbl-rf-side").textContent = s.rfSide;

  document.getElementById("btn-toggle-insight").textContent = s.toggleInsightBtn;
  document.getElementById("v-banner-tag").textContent = s.bannerTag;
  document.getElementById("v-active-lbl").textContent = s.activeLbl;
  document.getElementById("v-pros-title").textContent = s.prosTitle;
  document.getElementById("v-cons-title").textContent = s.consTitle;
  document.getElementById("v-buyer-lbl").textContent = s.buyerLbl;
  document.getElementById("v-seller-lbl").textContent = s.sellerLbl;

  document.getElementById("lbl-macro-bul-hdr").textContent = s.macroBulHdr;
  document.getElementById("lbl-macro-beta-hdr").textContent = s.macroBetaHdr;
  document.getElementById("gl-drawer-title").textContent = s.glTitle;
  document.getElementById("gl-drawer-sub").textContent = s.glSub;

  renderHomeDirectory();
  renderMenuPopover();
  filterGlossary(document.getElementById("glossary-search").value);
  if (lastVerdict) renderVerdict(lastVerdict);
  if (lastMacroData) renderMacroContent(lastMacroData);
}

// View Navigation
function showHomeView() {
  currentView = "home";
  document.getElementById("view-home").classList.remove("hidden");
  document.getElementById("view-workspace").classList.add("hidden");
  document.getElementById("menu-popover").classList.add("hidden");
  document.getElementById("btn-nav-home").classList.add("bg-white/[0.08]", "text-white");
}

function enterWorkspace(tabId, sym) {
  const tickerChanged = sym && sym.trim().toUpperCase() !== activeTicker;
  if (sym) {
    activeTicker = sym.trim().toUpperCase();
    document.getElementById("ticker-search-input").value = activeTicker;
    document.getElementById("home-search-input").value = activeTicker;
    if (tickerChanged) loadedTabs.clear();
  }
  currentView = "workspace";
  document.getElementById("view-home").classList.add("hidden");
  document.getElementById("view-workspace").classList.remove("hidden");
  document.getElementById("menu-popover").classList.add("hidden");
  document.getElementById("btn-nav-home").classList.remove("bg-white/[0.08]", "text-white");

  hydrateCompanyIdentity(activeTicker);
  switchTab(tabId || activeTab);
}

function launchFromHomeInput() {
  const val = document.getElementById("home-search-input").value.trim();
  enterWorkspace("tab-fundamental", val || activeTicker);
}

function toggleModulesMenu() {
  document.getElementById("menu-popover").classList.toggle("hidden");
}

function toggleInsightPanel() {
  document.getElementById("verdict-panel").classList.toggle("hidden");
}

function toggleSummaryExpand() {
  document.getElementById("dossier-summary-box").classList.toggle("hidden");
}

function filterModuleGroup(group) {
  activeGroupFilter = group;
  ["all", "val", "risk", "quant", "flow"].forEach((g) => {
    const el = document.getElementById(`pill-${g}`);
    if (el) el.classList.toggle("active-pill", g === group);
  });
  renderHomeDirectory();
}

function renderHomeDirectory() {
  const L = currentLang;
  const grid = document.getElementById("home-modules-grid");
  if (!grid) return;
  const items =
    activeGroupFilter === "all"
      ? MODULE_DIRECTORY
      : MODULE_DIRECTORY.filter((m) => m.group === activeGroupFilter);

  grid.innerHTML = items
    .map(
      (m) => `
    <div onclick="enterWorkspace('${m.tab}')" class="desk-card flex flex-col justify-between">
      <div>
        <div class="flex items-center justify-between mb-2.5">
          <span class="text-xs font-medium text-[#38BDF8]">${m.cat[L]}</span>
          <span class="num-tabular text-xs font-semibold px-2 py-0.5 rounded-md bg-white/[0.05] text-[#10B981]">${m.num}</span>
        </div>
        <h4 class="text-[15px] font-semibold text-white mb-1.5">${m.title[L]}</h4>
        <p class="text-xs text-[#94A3B8] leading-relaxed">${m.desc[L]}</p>
      </div>
      <div class="mt-4 pt-3 border-t border-white/[0.06] flex items-center justify-between text-xs font-medium text-[#10B981]">
        <span>${L === "de" ? "Arbeitsbereich öffnen" : "Open Workspace"}</span>
        <span>→</span>
      </div>
    </div>`
    )
    .join("");
}

function renderMenuPopover() {
  const L = currentLang;
  const pop = document.getElementById("menu-popover-grid");
  if (!pop) return;
  pop.innerHTML = MODULE_DIRECTORY.map(
    (m) => `
    <div onclick="enterWorkspace('${m.tab}')" class="p-2.5 rounded-xl hover:bg-white/[0.06] cursor-pointer transition flex items-start gap-2.5">
      <span class="num-tabular text-xs font-semibold text-[#10B981] bg-[#10B981]/10 px-2 py-0.5 rounded-md">${m.num}</span>
      <div>
        <div class="text-xs font-semibold text-white">${m.title[L]}</div>
        <div class="text-[11px] text-[#94A3B8]">${m.cat[L]}</div>
      </div>
    </div>`
  ).join("");
}

// Persistent Corporate Dossier Header in Workspace
let lastHydratedTicker = "";
async function hydrateCompanyIdentity(ticker) {
  if (lastHydratedTicker === ticker) return;
  lastHydratedTicker = ticker;
  try {
    const res = await fetch(`/api/fundamental/${ticker}?rf=${getRf()}`);
    if (!res.ok) return;
    const d = await res.json();
    const ov = d.overview;
    if (!ov) return;

    document.getElementById("hdr-sym").textContent = ov.ticker;
    document.getElementById("hdr-price").textContent = `${ov.spot_price.toFixed(2)} ${ov.currency}`;
    const chgEl = document.getElementById("hdr-chg");
    chgEl.textContent = `${ov.daily_change_pct >= 0 ? "+" : ""}${ov.daily_change_pct.toFixed(2)}%`;
    chgEl.className = ov.daily_change_pct >= 0 ? "num-tabular text-[#10B981]" : "num-tabular text-[#F43F5E]";

    document.getElementById("dos-name").textContent = ov.name;
    document.getElementById("dos-ticker").textContent = ov.ticker;
    const loc = ov.city ? `${ov.country} · ${ov.city}` : ov.country;
    document.getElementById("dos-country").textContent = loc;
    document.getElementById("dos-sector").textContent = `${ov.sector} · ${ov.industry}`;
    document.getElementById("dos-exchange").textContent = `${ov.exchange} · ${ov.currency}`;
    document.getElementById("dos-price").textContent = `${ov.spot_price.toFixed(2)} ${ov.currency}`;

    const dosChg = document.getElementById("dos-chg");
    dosChg.textContent = `${ov.daily_change_pct >= 0 ? "+" : ""}${ov.daily_change_pct.toFixed(2)}%`;
    dosChg.className = ov.daily_change_pct >= 0 ? "num-tabular text-xs font-semibold text-[#10B981]" : "num-tabular text-xs font-semibold text-[#F43F5E]";

    document.getElementById("dos-mcap").textContent = ov.market_cap ? Number(ov.market_cap).toLocaleString() : "N/A";
    document.getElementById("dos-52low").textContent = ov.w52_low ? ov.w52_low.toFixed(2) : "--";
    document.getElementById("dos-52high").textContent = ov.w52_high ? ov.w52_high.toFixed(2) : "--";

    if (ov.w52_high > ov.w52_low) {
      const pct = Math.max(0, Math.min(100, ((ov.spot_price - ov.w52_low) / (ov.w52_high - ov.w52_low)) * 100));
      document.getElementById("dos-52marker").style.left = `${pct}%`;
    }

    document.getElementById("dos-summary-text").textContent =
      ov.business_summary || `${ov.name} operates in the ${ov.sector} sector (${ov.industry}) headquartered in ${ov.country}.`;
  } catch (e) {}
}

// Tooltip Engine
const globalTooltip = document.getElementById("global-tooltip");
document.addEventListener("mouseover", (e) => {
  const target = e.target.closest("[data-tip]");
  if (!target) return;
  globalTooltip.textContent = target.getAttribute("data-tip");
  globalTooltip.style.opacity = "1";
  positionTooltip(e);
});
document.addEventListener("mousemove", (e) => {
  if (globalTooltip.style.opacity === "1") positionTooltip(e);
});
document.addEventListener("mouseout", (e) => {
  if (e.target.closest("[data-tip]")) globalTooltip.style.opacity = "0";
});
function positionTooltip(e) {
  const rect = globalTooltip.getBoundingClientRect();
  let left = e.clientX + 12;
  let top = e.clientY + 14;
  if (left + rect.width + 14 > window.innerWidth) left = Math.max(14, e.clientX - rect.width - 12);
  if (top + rect.height + 14 > window.innerHeight) top = Math.max(14, e.clientY - rect.height - 12);
  globalTooltip.style.left = `${left}px`;
  globalTooltip.style.top = `${top}px`;
}

function toggleHelpDrawer() {
  document.getElementById("help-drawer").classList.toggle("hidden");
}
function toggleSidebarDrawer() {
  document.getElementById("sidebar-rail").classList.toggle("open-drawer");
  document.getElementById("drawer-backdrop").classList.toggle("hidden");
}

function filterGlossary(query) {
  const q = (query || "").toLowerCase().trim();
  const filtered = GLOSSARY_DATA.filter(
    (i) =>
      i.term.toLowerCase().includes(q) ||
      i.full[currentLang].toLowerCase().includes(q) ||
      i.desc[currentLang].toLowerCase().includes(q)
  );
  document.getElementById("glossary-list").innerHTML = filtered
    .map(
      (i) => `
      <div class="p-3.5 rounded-xl bg-[#07090E] border border-white/[0.07]">
        <div class="flex items-center justify-between">
          <span class="font-semibold text-[#F59E0B]">${i.term}</span>
          <span class="text-[11px] text-[#94A3B8]">${i.full[currentLang]}</span>
        </div>
        <p class="text-slate-300 mt-1 leading-relaxed text-xs">${i.desc[currentLang]}</p>
      </div>`
    )
    .join("");
}

function getRf() {
  return currentRf;
}
function setLoading(flag) {
  document.getElementById("global-loader").classList.toggle("hidden", !flag);
}

function renderVerdict(v) {
  if (!v) return;
  lastVerdict = v;
  const L = currentLang;
  document.getElementById("v-ticker-label").textContent = activeTicker;
  document.getElementById("v-what-it-does").textContent = (v.what_it_does && v.what_it_does[L]) || "";
  const badge = document.getElementById("v-status-badge");
  const panel = document.getElementById("verdict-panel");
  badge.textContent = (v.status && v.status[L]) || "READY";

  if (v.tone === "bullish") {
    badge.className = "text-xs font-semibold px-2.5 py-0.5 rounded-full bg-[#10B981]/15 text-[#10B981]";
    panel.style.borderLeftColor = "#10B981";
  } else if (v.tone === "bearish") {
    badge.className = "text-xs font-semibold px-2.5 py-0.5 rounded-full bg-[#F43F5E]/15 text-[#F43F5E]";
    panel.style.borderLeftColor = "#F43F5E";
  } else {
    badge.className = "text-xs font-semibold px-2.5 py-0.5 rounded-full bg-[#F59E0B]/15 text-[#F59E0B]";
    panel.style.borderLeftColor = "#F59E0B";
  }

  const prosArr = (v.pros && v.pros[L]) || [];
  const consArr = (v.cons && v.cons[L]) || [];
  document.getElementById("v-pros-list").innerHTML = prosArr.map((p) => `<li>${p}</li>`).join("");
  document.getElementById("v-cons-list").innerHTML = consArr.map((c) => `<li>${c}</li>`).join("");
  document.getElementById("v-buyer-view").textContent = (v.buyer_view && v.buyer_view[L]) || "";
  document.getElementById("v-seller-view").textContent = (v.seller_view && v.seller_view[L]) || "";
  document.getElementById("v-disclaimer").textContent = (v.disclaimer && v.disclaimer[L]) || "";
}

function switchTab(tabId) {
  activeTab = tabId;
  document.querySelectorAll(".tab-pane").forEach((el) => el.classList.add("hidden"));
  document.getElementById(tabId).classList.remove("hidden");
  document.querySelectorAll(".nav-item").forEach((el) => el.classList.toggle("active", el.dataset.tab === tabId));

  const modInfo = MODULE_DIRECTORY.find((m) => m.tab === tabId);
  if (modInfo) {
    document.getElementById("ws-active-module-title").textContent = `${modInfo.num} · ${modInfo.title[currentLang]}`;
  }

  if (window.innerWidth <= 1024) {
    document.getElementById("sidebar-rail").classList.remove("open-drawer");
    document.getElementById("drawer-backdrop").classList.add("hidden");
  }
  triggerActiveTabLoad();
}

function triggerActiveTabLoad() {
  const key = `${activeTab}:${activeTicker}`;
  if (loadedTabs.has(key) && !["tab-portfolio", "tab-screener", "tab-quantum"].includes(activeTab)) return;
  loadedTabs.add(key);

  if (activeTab === "tab-fundamental") loadFundamental();
  else if (activeTab === "tab-credit") loadCredit();
  else if (activeTab === "tab-stochastic") loadStochastic();
  else if (activeTab === "tab-derivatives") loadDerivatives();
  else if (activeTab === "tab-portfolio") loadPortfolio();
  else if (activeTab === "tab-backtest") loadBacktest();
  else if (activeTab === "tab-quantum") loadQuantum();
  else if (activeTab === "tab-ai") loadAI();
  else if (activeTab === "tab-orderflow") loadOrderFlow();
  else if (activeTab === "tab-technical") loadTechnical();
  else if (activeTab === "tab-macro") loadMacro();
}

// Rich Search Autocomplete
const searchInput = document.getElementById("ticker-search-input");
const dropdown = document.getElementById("autocomplete-dropdown");
let searchTimer = null;

async function fetchSuggestions(q) {
  try {
    const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
    const data = await res.json();
    const items = data.results || [];
    if (!items.length) {
      dropdown.classList.add("hidden");
      return;
    }
    dropdown.innerHTML = items
      .map(
        (it) => `
        <div onclick="selectTicker('${it.symbol}')" class="px-4 py-2.5 hover:bg-white/[0.06] cursor-pointer flex items-center justify-between border-b border-white/[0.05] last:border-none">
          <div class="min-w-0 pr-3">
            <div class="flex items-center gap-2">
              <span class="num-tabular font-semibold text-[#10B981] text-xs">${it.symbol}</span>
              <span class="text-xs font-medium text-white truncate">${it.name}</span>
            </div>
            <div class="text-[11px] text-[#94A3B8] mt-0.5">${it.country || "Global"} · ${it.sector || "Equities"}</div>
          </div>
          <span class="text-[10px] font-medium px-2 py-0.5 rounded-md bg-white/[0.05] text-[#94A3B8] shrink-0">${it.exchange}</span>
        </div>`
      )
      .join("");
    dropdown.classList.remove("hidden");
  } catch (e) {}
}

searchInput.addEventListener("focus", () => fetchSuggestions(searchInput.value));
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => fetchSuggestions(searchInput.value), 160);
});
searchInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && searchInput.value.trim()) selectTicker(searchInput.value.trim().toUpperCase());
  else if (e.key === "Escape") dropdown.classList.add("hidden");
});
document.getElementById("home-search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") launchFromHomeInput();
});

document.addEventListener("click", (e) => {
  if (!searchInput.contains(e.target) && !dropdown.contains(e.target)) dropdown.classList.add("hidden");
  const menuBtn = document.getElementById("btn-nav-menu");
  const menuPop = document.getElementById("menu-popover");
  if (menuBtn && menuPop && !menuBtn.contains(e.target) && !menuPop.contains(e.target)) {
    menuPop.classList.add("hidden");
  }
});

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    searchInput.focus();
    searchInput.select();
  }
});

function selectTicker(sym) {
  dropdown.classList.add("hidden");
  enterWorkspace(activeTab, sym);
}

// TAB 01: FUNDAMENTAL & DCF
async function loadFundamental() {
  setLoading(true);
  try {
    const g = (parseFloat(document.getElementById("dcf-growth").value) || 8.0) / 100.0;
    const tg = (parseFloat(document.getElementById("dcf-term").value) || 2.5) / 100.0;
    const res = await fetch(`/api/fundamental/${activeTicker}?rf=${getRf()}&fcf_growth=${g}&term_growth=${tg}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    const ov = d.overview;

    document.getElementById("kpi-cr").textContent = ov.current_ratio != null ? ov.current_ratio.toFixed(2) : "N/A";
    document.getElementById("kpi-roe").textContent = ov.roe != null ? `${(ov.roe * 100).toFixed(1)}%` : "N/A";
    document.getElementById("kpi-roa").textContent = ov.roa != null ? `${(ov.roa * 100).toFixed(1)}%` : "N/A";
    document.getElementById("kpi-de").textContent = ov.debt_equity != null ? ov.debt_equity.toFixed(2) : "N/A";
    document.getElementById("kpi-z").textContent = d.altman.z_score != null ? d.altman.z_score.toFixed(2) : "N/A";
    document.getElementById("kpi-dcf").textContent = d.dcf && d.dcf.fair_value ? d.dcf.fair_value.toFixed(2) : "N/A";

    document.getElementById("f-score-val").textContent = d.piotroski.f_score >= 0 ? `${d.piotroski.f_score} / 9` : "N/A";
    document.getElementById("m-score-val").textContent = d.beneish.m_score != null ? `${d.beneish.m_score.toFixed(2)}` : "N/A";

    document.getElementById("dupont-list").innerHTML = Object.entries(d.dupont || {})
      .map(
        ([k, v]) =>
          `<div class="flex justify-between py-1.5 border-b border-white/[0.05]"><span class="text-[#94A3B8]">${k}</span><span class="num-tabular text-[#38BDF8] font-medium">${Number(v).toFixed(3)}</span></div>`
      )
      .join("");

    TerminalCharts.renderPrice1Y("chart-price-1y", d.price_history.dates, d.price_history.close);

    const matEl = document.getElementById("dcf-matrix-container");
    if (d.dcf && d.dcf.sensitivity) {
      const s = d.dcf.sensitivity;
      let html = `<table class="w-full text-xs text-right border-collapse"><thead><tr class="text-[#94A3B8] border-b border-white/10"><th class="py-2 text-left font-medium">WACC \\ Term g</th>`;
      s.cols.forEach((c) => (html += `<th class="py-2 px-3 num-tabular font-medium">${c}</th>`));
      html += `</tr></thead><tbody class="num-tabular">`;
      s.rows.forEach((r, i) => {
        html += `<tr class="border-b border-white/[0.05]"><td class="py-2 text-left text-[#F59E0B] font-semibold">${r}</td>`;
        s.values[i].forEach((val) => {
          const color = val >= ov.spot_price ? "text-[#10B981]" : "text-[#F43F5E]";
          html += `<td class="py-2 px-3 ${color}">${Number(val).toFixed(2)}</td>`;
        });
        html += `</tr>`;
      });
      matEl.innerHTML = html + `</tbody></table>`;
    }
  } finally {
    setLoading(false);
  }
}

// TAB 02: MERTON CREDIT RISK
async function loadCredit() {
  setLoading(true);
  try {
    const res = await fetch(`/api/credit/${activeTicker}?rf=${getRf()}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    if (!d.implied_asset_value) return;
    document.getElementById("m-v0").textContent = Number(d.implied_asset_value).toLocaleString(undefined, { maximumFractionDigits: 0 });
    document.getElementById("m-dd").textContent = `${d.distance_to_default.toFixed(2)} σ`;
    document.getElementById("m-pd").textContent = `${d.physical_pd_pct.toFixed(4)}%`;
    document.getElementById("m-rating").textContent = d.synthetic_rating;
    TerminalCharts.renderMertonPDF("chart-merton", d.v_grid, d.pdf_vals, d.default_barrier);
  } finally {
    setLoading(false);
  }
}

// TAB 03: STOCHASTIC JUMP-DIFFUSION & VAR
async function loadStochastic() {
  setLoading(true);
  try {
    const mType = document.getElementById("stoch-model").value;
    const conf = document.getElementById("stoch-conf").value;
    const res = await fetch(`/api/stochastic/${activeTicker}?model_type=${encodeURIComponent(mType)}&conf_level=${conf}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    document.getElementById("s-ewma").textContent = `${(d.ewma_vol * 100).toFixed(2)}%`;
    document.getElementById("s-var").textContent = `${(d.tail_risk.mc_var * 100).toFixed(2)}%`;
    document.getElementById("s-cvar").textContent = `${(d.tail_risk.mc_cvar * 100).toFixed(2)}%`;
    document.getElementById("s-cfvar").textContent = `${(d.tail_risk.cornish_fisher_var * 100).toFixed(2)}%`;

    TerminalCharts.renderMonteCarlo("chart-mc-paths", "chart-mc-hist", d);

    let stHtml = `<table class="w-full text-xs text-left border-collapse"><thead><tr class="text-[#94A3B8] border-b border-white/10"><th class="py-2 font-medium">Macro Crisis Scenario</th><th class="font-medium">Regime</th><th class="text-right font-medium">Shock</th><th class="text-right font-medium">Portfolio Impact</th></tr></thead><tbody>`;
    d.stress_tests.forEach((r) => {
      stHtml += `<tr class="border-b border-white/[0.05]"><td class="py-2 text-white font-medium">${r["Macro Stress Scenario"]}</td><td class="text-[#94A3B8]">${r["Volatility Regime"]}</td><td class="text-right num-tabular text-[#F43F5E]">${r["Estimated Shock (%)"].toFixed(2)}%</td><td class="text-right num-tabular text-[#F43F5E]">$${Number(r["Portfolio P&L Impact ($)"]).toLocaleString(undefined, { maximumFractionDigits: 0 })}</td></tr>`;
    });
    document.getElementById("stress-table").innerHTML = stHtml + `</tbody></table>`;
  } finally {
    setLoading(false);
  }
}

// TAB 04: 3D VOL SURFACE & EXOTICS
async function loadDerivatives() {
  setLoading(true);
  try {
    const sp = (parseFloat(document.getElementById("opt-strike").value) || 100) / 100.0;
    const bp = (parseFloat(document.getElementById("opt-barrier").value) || 80) / 100.0;
    const res = await fetch(`/api/derivatives/${activeTicker}?rf=${getRf()}&strike_pct=${sp}&barrier_pct=${bp}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    document.getElementById("d-call").textContent = d.greeks["Call Price"].toFixed(2);
    document.getElementById("d-delta").textContent = d.greeks["Delta (Call)"].toFixed(3);
    document.getElementById("d-gamma").textContent = d.greeks["Gamma"].toFixed(4);
    document.getElementById("d-vega").textContent = d.greeks["Vega (1%)"].toFixed(3);
    document.getElementById("d-asian").textContent = d.exotics["Arithmetic Asian Call (MC)"].toFixed(2);
    document.getElementById("d-barrier").textContent = d.exotics["Down-and-Out Barrier Call (MC)"].toFixed(2);
    TerminalCharts.renderVolSurface("chart-vol-surface", d.surface);
  } finally {
    setLoading(false);
  }
}

// TAB 05: PORTFOLIO & CAPM
async function loadPortfolio() {
  setLoading(true);
  try {
    const tickers = document
      .getElementById("port-tickers")
      .value.split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const res = await fetch("/api/portfolio", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tickers, risk_free_rate: getRf() }),
    });
    const d = await res.json();
    renderVerdict(d.verdict);
    document.getElementById("p-sharpe").textContent = `SR ${d.sharpe_stats.sr.toFixed(2)} · Ret ${(d.sharpe_stats.ret * 100).toFixed(1)}%`;
    document.getElementById("p-gmv").textContent = `Vol ${(d.gmv_stats.vol * 100).toFixed(1)}% · SR ${d.gmv_stats.sr.toFixed(2)}`;
    document.getElementById("p-erc").textContent = `SR ${d.erc_stats.sr.toFixed(2)} · Ret ${(d.erc_stats.ret * 100).toFixed(1)}%`;

    TerminalCharts.renderPortfolio("chart-frontier", "chart-corr", d);

    let wHtml = `<table class="w-full text-xs text-right border-collapse"><thead><tr class="text-[#94A3B8] border-b border-white/10"><th class="py-2 text-left font-medium">Asset</th><th class="font-medium">Max Sharpe</th><th class="font-medium">Min Variance</th><th class="font-medium">Risk Parity</th></tr></thead><tbody class="num-tabular">`;
    d.weights.forEach((w) => {
      wHtml += `<tr class="border-b border-white/[0.05]"><td class="py-2 text-left text-[#F59E0B] font-semibold">${w.Asset}</td><td>${(w["Max Sharpe Weight"] * 100).toFixed(1)}%</td><td>${(w["Min Variance Weight"] * 100).toFixed(1)}%</td><td class="text-[#10B981] font-semibold">${(w["Risk Parity Weight"] * 100).toFixed(1)}%</td></tr>`;
    });
    document.getElementById("port-weights-table").innerHTML = wHtml + `</tbody></table>`;
  } finally {
    setLoading(false);
  }
}

// TAB 06: ALGO BACKTEST & ML
async function loadBacktest() {
  setLoading(true);
  try {
    const strat = document.getElementById("bt-strategy").value;
    const res = await fetch(`/api/backtest/${activeTicker}?strategy=${encodeURIComponent(strat)}&rf=${getRf()}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    const m = d.metrics;
    document.getElementById("bt-ret").textContent = `${(m.total_strategy_ret * 100).toFixed(1)}%`;
    document.getElementById("bt-cagr").textContent = `${(m.cagr * 100).toFixed(2)}%`;
    document.getElementById("bt-sharpe").textContent = m.sharpe.toFixed(2);
    document.getElementById("bt-sortino").textContent = m.sortino.toFixed(2);
    document.getElementById("bt-dd").textContent = `${(m.max_drawdown * 100).toFixed(2)}%`;
    TerminalCharts.renderBacktest("chart-bt-equity", "chart-ridge-fc", d, strat);
  } finally {
    setLoading(false);
  }
}

// TAB 07: GLOBAL SCREENER
async function loadScreener() {
  setLoading(true);
  try {
    const universe = document.getElementById("scr-universe").value;
    const include_fundamentals = document.getElementById("scr-mode").value === "true";
    const res = await fetch("/api/screener", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ universe, include_fundamentals, risk_free_rate: getRf() }),
    });
    const d = await res.json();
    renderVerdict(d.verdict);
    let html = `<table class="w-full text-xs text-right border-collapse"><thead><tr class="text-[#94A3B8] border-b border-white/10 sticky top-0 bg-[#111622]"><th class="py-2.5 text-left font-medium">Symbol</th><th class="text-left font-medium">Company</th><th class="font-medium">Last</th><th class="font-medium">1Y Return</th><th class="font-medium">Volatility</th><th class="font-medium">Sharpe</th>${include_fundamentals ? '<th class="text-[#F59E0B] font-medium">Quant Score</th>' : ""}</tr></thead><tbody class="num-tabular">`;
    d.rows.forEach((r) => {
      const retCls = r["1Y Return"] >= 0 ? "text-[#10B981]" : "text-[#F43F5E]";
      html += `<tr onclick="enterWorkspace('tab-fundamental', '${r.Ticker}')" class="border-b border-white/[0.05] hover:bg-white/[0.05] cursor-pointer"><td class="py-2 text-left text-[#F59E0B] font-semibold">${r.Ticker}</td><td class="text-left text-slate-200 font-sans">${r.Company || r.Ticker}</td><td>${Number(r["Last Price"]).toFixed(2)}</td><td class="${retCls}">${(r["1Y Return"] * 100).toFixed(1)}%</td><td>${(r["Annual Volatility"] * 100).toFixed(1)}%</td><td>${Number(r["Sharpe Ratio"]).toFixed(2)}</td>${include_fundamentals ? `<td class="text-[#10B981] font-semibold">${Number(r["Quant Factor Score"]).toFixed(1)}</td>` : ""}</tr>`;
    });
    document.getElementById("screener-table").innerHTML = html + `</tbody></table>`;
  } finally {
    setLoading(false);
  }
}

// TAB 08: QUANTUM QUBO & NETWORK
async function loadQuantum() {
  setLoading(true);
  try {
    const tickers = document
      .getElementById("port-tickers")
      .value.split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const shock_origin = document.getElementById("q-origin").value.trim().toUpperCase();
    const target_k = parseInt(document.getElementById("q-k").value) || 4;
    const res = await fetch("/api/quantum_network", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tickers, shock_origin, shock_pct: -0.25, target_k, risk_free_rate: getRf() }),
    });
    const d = await res.json();
    renderVerdict(d.verdict);
    document.getElementById("q-subset").textContent = d.quantum.selected_tickers.join(", ");
    document.getElementById("q-sharpe").textContent = `${d.quantum.quantum_subset_sharpe.toFixed(2)}`;
    document.getElementById("q-loss").textContent = `${(d.network.avg_portfolio_loss * 100).toFixed(2)}%`;
    TerminalCharts.renderQuantumNetwork("chart-network", "chart-anneal", d);
  } finally {
    setLoading(false);
  }
}

// TAB 09: AI REGIMES & NEWS NLP
async function loadAI() {
  setLoading(true);
  try {
    const res = await fetch(`/api/ai_regime/${activeTicker}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    if (d.regimes) {
      document.getElementById("ai-regime").textContent = d.regimes.current_regime;
      document.getElementById("ai-crisis").textContent = `${(d.regimes.current_probs[2] * 100).toFixed(1)}%`;
      const colors = { 0: "#10B981", 1: "#38BDF8", 2: "#F43F5E" };
      const names = { 0: "Low-Vol Bull", 1: "Transitional", 2: "High-Vol Crisis" };
      const traces = [0, 1, 2].map((st) => {
        const idx = d.regimes.states.map((v, i) => (v === st ? i : -1)).filter((i) => i >= 0);
        return {
          x: idx.map((i) => d.regimes.dates[i]),
          y: idx.map((i) => d.regimes.prices[i]),
          mode: "markers",
          type: "scatter",
          name: names[st],
          marker: { color: colors[st], size: 5 },
        };
      });
      Plotly.newPlot("chart-regimes", traces, { ...PLOT_BASE, title: "Gaussian EM Volatility Regimes" }, { responsive: true, displayModeBar: false });
    }
    document.getElementById("ai-sent").textContent = `${d.news.aggregate_score >= 0 ? "+" : ""}${d.news.aggregate_score.toFixed(2)}`;
    document.getElementById("news-feed-list").innerHTML =
      (d.news.articles || [])
        .map((a) => {
          const c =
            a.Signal === "BULLISH"
              ? "text-[#10B981] border-[#10B981]"
              : a.Signal === "BEARISH"
              ? "text-[#F43F5E] border-[#F43F5E]"
              : "text-[#94A3B8] border-slate-600";
          return `<div class="p-3 rounded-xl bg-[#07090E] border-l-2 ${c}"><div class="text-[11px] font-medium mb-1">${a.Signal} · ${a["Sentiment Score"].toFixed(2)} · ${a.Publisher}</div><a href="${a.Link}" target="_blank" class="text-xs text-slate-200 hover:text-[#F59E0B]">${a.Title}</a></div>`;
        })
        .join("") || "<div class='text-xs text-slate-500'>No live headlines available.</div>";
  } finally {
    setLoading(false);
  }
}

// TAB 10: ORDER FLOW, VOLUME & LIQUIDITY LADDER
async function loadOrderFlow() {
  setLoading(true);
  try {
    const res = await fetch(`/api/orderflow/${activeTicker}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    document.getElementById("of-long").textContent = `${d.long_pct}%`;
    document.getElementById("of-short").textContent = `${d.short_pct}%`;
    document.getElementById("of-rvol").textContent = `${d.rvol.toFixed(2)}x`;
    document.getElementById("of-mfi").textContent = d.mfi_14.toFixed(1);
    document.getElementById("of-poc").textContent = d.poc_price.toFixed(2);
    document.getElementById("of-opt").textContent =
      d.options_call_vol + d.options_put_vol > 0
        ? `${d.options_call_vol.toLocaleString()} C / ${d.options_put_vol.toLocaleString()} P`
        : "Spot Flow Mode";

    TerminalCharts.renderOrderFlow("chart-of-delta", "chart-of-vpvr", d);
    renderLiquidityLadder("of-liquidity-ladder", d);
  } finally {
    setLoading(false);
  }
}

function renderLiquidityLadder(targetId, ofData) {
  const ladderEl = document.getElementById(targetId);
  if (!ladderEl || !ofData || !ofData.vpvr) return;
  const levels = ofData.vpvr.price_levels || [];
  const buys = ofData.vpvr.buy_vol || [];
  const sells = ofData.vpvr.sell_vol || [];
  const spot = ofData.spot_price || 0;
  if (!levels.length) return;

  const maxVol = Math.max(...levels.map((_, i) => buys[i] + sells[i]), 1);
  const above = [];
  const below = [];
  levels.forEach((lvl, i) => {
    const entry = { price: lvl, buy: buys[i], sell: sells[i], total: buys[i] + sells[i] };
    if (lvl >= spot) above.push(entry);
    else below.push(entry);
  });

  const topAsks = above.slice(0, 6).reverse();
  const topBids = below.slice(-6).reverse();

  let html = topAsks
    .map((r) => {
      const pct = Math.min(100, Math.round((r.total / maxVol) * 100));
      return `<div class="ob-row num-tabular"><div class="ob-bar-ask" style="width:${pct}%"></div><span class="text-[#F43F5E] z-10">${r.price.toFixed(2)}</span><span class="text-slate-400 z-10">${Math.round(r.sell / 1000)}K</span></div>`;
    })
    .join("");

  html += `<div class="my-1.5 py-1.5 px-2.5 rounded-lg bg-white/[0.06] flex justify-between num-tabular text-xs font-semibold"><span class="text-[#F59E0B]">SPOT ${spot.toFixed(2)}</span><span class="text-[#38BDF8]">POC ${ofData.poc_price.toFixed(2)}</span></div>`;

  html += topBids
    .map((r) => {
      const pct = Math.min(100, Math.round((r.total / maxVol) * 100));
      return `<div class="ob-row num-tabular"><div class="ob-bar-bid" style="width:${pct}%"></div><span class="text-[#10B981] z-10">${r.price.toFixed(2)}</span><span class="text-slate-400 z-10">${Math.round(r.buy / 1000)}K</span></div>`;
    })
    .join("");

  ladderEl.innerHTML = html;
}

// TAB 11: TECHNICAL CONFLUENCE
async function loadTechnical() {
  setLoading(true);
  try {
    const res = await fetch(`/api/technical/${activeTicker}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    document.getElementById("tc-score").textContent = `${d.technical_score >= 0 ? "+" : ""}${d.technical_score} / 100`;
    document.getElementById("tc-rsi").textContent = d.rsi14.toFixed(1);
    document.getElementById("tc-atr").textContent = `${d.atr14.toFixed(2)} (${d.atr_pct.toFixed(1)}%)`;
    document.getElementById("tc-sup").textContent = d.support_1.toFixed(2);
    document.getElementById("tc-res").textContent = d.resistance_1.toFixed(2);
    TerminalCharts.renderCandlestickPro("chart-candlestick", activeTicker, d);
  } finally {
    setLoading(false);
  }
}

// TAB 12: GLOBAL MACRO & BULLETINS
function renderMacroContent(d) {
  if (!d) return;
  lastMacroData = d;
  const L = currentLang;
  const bulletins = (d.bulletins && d.bulletins[L]) || [];

  document.getElementById("macro-bulletins-list").innerHTML = bulletins
    .map(
      (b) => `
      <div class="p-3.5 rounded-xl bg-[#07090E] border border-white/[0.06]">
        <div class="flex justify-between text-[11px] mb-1">
          <span class="text-[#F59E0B] font-semibold">${b.category}</span>
          <span class="px-2 py-0.5 rounded-md bg-white/[0.06] text-slate-300 font-medium">${b.impact}</span>
        </div>
        <div class="text-xs font-semibold text-white mb-1">${b.title}</div>
        <p class="text-xs text-[#94A3B8] leading-relaxed">${b.summary}</p>
      </div>`
    )
    .join("");

  let bHtml = `<table class="w-full text-xs text-right border-collapse"><thead><tr class="text-[#94A3B8] border-b border-white/10"><th class="py-1.5 text-left font-medium">Macro Factor</th><th class="font-medium">Beta</th><th class="font-medium">Correlation</th></tr></thead><tbody>`;
  (d.macro_betas || []).forEach((mb) => {
    const cls = mb.beta >= 0 ? "text-[#10B981]" : "text-[#F43F5E]";
    const fName = mb.factor && mb.factor[L] ? mb.factor[L] : mb.symbol;
    bHtml += `<tr class="border-b border-white/[0.05]"><td class="py-1.5 text-left text-slate-200">${fName}</td><td class="num-tabular ${cls} font-semibold">${mb.beta >= 0 ? "+" : ""}${mb.beta.toFixed(3)}</td><td class="num-tabular">${mb.correlation.toFixed(2)}</td></tr>`;
  });
  document.getElementById("macro-betas-table").innerHTML = bHtml + `</tbody></table>`;

  document.getElementById("macro-live-news").innerHTML = (d.live_headlines || [])
    .map(
      (h) => `
      <div class="p-3 rounded-xl bg-[#07090E] border-l-2 border-[#38BDF8]">
        <div class="text-[11px] font-semibold text-[#38BDF8] mb-0.5">${h.tag}</div>
        <a href="${h.link}" target="_blank" class="text-xs text-slate-200 hover:text-[#F59E0B]">${h.title}</a>
      </div>`
    )
    .join("");
}

async function loadMacro() {
  setLoading(true);
  try {
    const res = await fetch(`/api/macro/${activeTicker}`);
    const d = await res.json();
    renderVerdict(d.verdict);
    renderMacroContent(d);
  } finally {
    setLoading(false);
  }
}

// Boot Sequence
window.addEventListener("DOMContentLoaded", async () => {
  setLanguage(currentLang);
  showHomeView();

  try {
    const res = await fetch("/api/bootstrap");
    const boot = await res.json();
    currentRf = boot.risk_free_rate || 0.042;
    const rfPct = (currentRf * 100).toFixed(2);
    document.getElementById("sidebar-rf-display").textContent = `${rfPct}%`;

    if (boot.ticker_tape && boot.ticker_tape.length) {
      const coreBenchmarks = boot.ticker_tape.slice(0, 7);
      document.getElementById("macro-tape-strip").innerHTML = coreBenchmarks
        .map((it) => {
          const cls = it.change_pct >= 0 ? "text-[#10B981]" : "text-[#F43F5E]";
          return `
          <div class="flex items-center gap-2 px-3 py-1 rounded-full bg-white/[0.025] border border-white/[0.05] shrink-0">
            <span class="text-xs font-medium text-slate-300">${it.name}</span>
            <span class="num-tabular text-xs font-semibold text-white">${it.price.toLocaleString()}</span>
            <span class="num-tabular text-[11px] font-medium ${cls}">${it.change_pct >= 0 ? "+" : ""}${it.change_pct.toFixed(2)}%</span>
          </div>`;
        })
        .join("");
    }
  } catch (e) {}

  try {
    const wRes = await fetch("/api/watchlist");
    const wData = await wRes.json();
    const quotes = (wData.quotes || []).slice(0, 6);
    if (quotes.length) {
      document.getElementById("home-watchlist-grid").innerHTML = quotes
        .map((q) => {
          const cls = q.change_pct >= 0 ? "text-[#10B981]" : "text-[#F43F5E]";
          return `
          <div onclick="enterWorkspace('tab-fundamental', '${q.symbol}')" class="equity-spot-card flex flex-col justify-between">
            <div>
              <div class="flex items-center justify-between gap-2">
                <span class="num-tabular text-xs font-semibold text-[#10B981]">${q.symbol}</span>
                <span class="text-[11px] font-medium px-2 py-0.5 rounded-full bg-white/[0.05] text-[#94A3B8]">${q.country}</span>
              </div>
              <div class="text-sm font-semibold text-white mt-1.5 truncate">${q.name}</div>
              <div class="text-xs text-[#64748B] mt-0.5">${q.sector}</div>
            </div>
            <div class="mt-4 pt-2.5 border-t border-white/[0.06] flex items-baseline justify-between num-tabular">
              <span class="text-base font-semibold text-white">${q.price.toFixed(2)} <span class="text-[11px] font-normal text-[#94A3B8]">${q.currency}</span></span>
              <span class="text-xs font-semibold ${cls}">${q.change_pct >= 0 ? "+" : ""}${q.change_pct.toFixed(2)}%</span>
            </div>
          </div>`;
        })
        .join("");
    }
  } catch (e) {}
});