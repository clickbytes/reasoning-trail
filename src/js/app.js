(function () {
  const $ = (id) => document.getElementById(id);
  const R = window.RT, D = window.DATA;

  // The headline is a claim about the data, so it is derived from the data and not typed.
  const none = D.summary.max_ratio < 1;
  const quiet = D.summary.best_above > 0;
  $("verdict").textContent = R.resolve(
    "Sygnatur samego powstania życia nie mamy żadnej. " +
    (none
      ? "Kryterium rozbłyskowego nie spełnia dziś żadna planeta przy {{summary.hosts_measured}} zmierzonych gwiazdach w 500 ly (najbliżej: {{summary.best_planet}}, {{summary.best_ratio_pct|f1}}% progu). "
      : "Co najmniej jedna planeta w 500 ly przekracza próg rozbłyskowy w tych pomiarach: sprawdź dane. ") +
    (quiet
      ? "W świetle spoczynkowym próg na szczycie atmosfery osiągają {{summary.best_above}} z {{summary.best_measured}} zmierzonych planet ({{summary.best_above_names}}), z czego {{summary.best_above_observed}} na podstawie zaobserwowanego światła, a reszta głównie z modelu. "
      : "W świetle spoczynkowym żadna z {{summary.best_measured}} zmierzonych planet nie osiąga progu. ") +
    (D.summary.best_planet_atm !== "nie zmierzona"
      ? "Najlepszy z tych kandydatów, {{summary.best_planet}}, według JWST: {{summary.best_planet_atm}}. " : "") +
    "Potencjał zależy od przyjętej miary, od epoki i od tego, czy planeta w ogóle ma atmosferę.");
  $("sources").textContent = "Źródła: " + D.meta.sources.join("; ") + ".";

  // tabs
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  const built = {};
  const build = {
    measurements() { window.CHARTS.dotplot($("dotplot")); window.CHARTS.nuvplot($("nuvplot")); window.CHARTS.planetTable($("planet-table")); window.CHARTS.solarTable($("solar-table")); },
    sensitivity() { window.CHARTS.sensitivity($("sens")); },
    census() { window.CHARTS.census($("census"), $("census-table")); },
    ledger() { window.CHARTS.ledger($("ledger")); },
    gaps() { window.CHARTS.gaps($("gap-table"), $("gap-claims")); },
  };
  function show(name) {
    tabs.forEach((t) => {
      const on = t.id === "tab-" + name;
      t.setAttribute("aria-selected", String(on)); t.tabIndex = on ? 0 : -1;
      $(t.getAttribute("aria-controls")).hidden = !on;
    });
    if (build[name] && !built[name]) { build[name](); built[name] = true; }
    history.replaceState(null, "", "#" + name);
  }
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => show(t.id.slice(4)));
    t.addEventListener("keydown", (e) => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      const n = tabs[(i + d + tabs.length) % tabs.length]; n.focus(); show(n.id.slice(4));
    });
  });

  const graph = window.GRAPHVIEW.init($("graph"), $("panel"), $("chips"), show);
  // deep link: #view or #trail:NODE (for example #trail:C6)
  const [start, nodeId] = location.hash.slice(1).split(":");
  show(tabs.some((t) => t.id === "tab-" + start) ? start : "trail");
  if (nodeId) graph.select(nodeId);
})();
