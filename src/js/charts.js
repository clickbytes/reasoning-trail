// Charts and tables drawn from window.DATA with plain SVG/DOM. No libraries.
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const D = () => window.DATA;
  const R = () => window.RT;
  const el = (name, attrs, parent) => {
    const e = document.createElementNS(NS, name);
    for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const txt = (parent, attrs, s) => { const t = el("text", attrs, parent); t.textContent = s; return t; };
  const f1 = (v) => R().FMT.f1(v);

  /* ---- dot plot: flare power / threshold, log scale ---- */
  function dotplot(box) {
    const hosts = D().hosts, LOGMIN = -5, X0 = 170, X1 = 650, ROW = 26, TOP = 34;
    const H = TOP + hosts.length * ROW + 30;
    const svg = el("svg", { viewBox: `0 0 940 ${H}`, role: "img",
      "aria-label": "Moc rozbłysków każdej gwiazdy względem progu dla planety przy nasłonecznieniu Ziemi, skala logarytmiczna" });
    const x = (r) => X0 + (Math.log10(Math.max(r, 1e-5)) - LOGMIN) / (0 - LOGMIN) * (X1 - X0);
    for (let e = LOGMIN; e <= 0; e++) {
      el("line", { class: "grid", x1: x(10 ** e), x2: x(10 ** e), y1: TOP - 8, y2: H - 24 }, svg);
      txt(svg, { class: "lbl m", x: x(10 ** e), y: H - 8, "text-anchor": "middle" }, e === 0 ? "próg" : "10" + R().sup(e));
    }
    el("line", { class: "thr", x1: x(1), x2: x(1), y1: TOP - 10, y2: H - 24 }, svg);
    hosts.forEach((h, i) => {
      const y = TOP + i * ROW + 8, zero = !h.flares;
      txt(svg, { class: "lbl", x: X0 - 10, y: y + 4, "text-anchor": "end" }, h.host);
      el("circle", { class: "pt" + (zero ? " hollow" : ""), cx: zero ? x(0) : x(h.power_ratio), cy: y, r: 6, "stroke-width": 2 }, svg);
      let note = zero ? "0 wykrytych" : `${h.flares} rozbł.`;
      note += ` · ${R().FMT.int(h.tess_days)} d`;
      if (zero && h.e50_log != null) note += ` · czułość od log E ≈ ${f1(h.e50_log)}`;
      txt(svg, { class: "lbl m", x: X1 + 24, y: y + 4 }, note);
    });
    box.replaceChildren(svg);
  }

  /* ---- quiescent NUV at the planet / threshold, log scale ---- */
  const KIND = { spectrum: "widmo", catalogue: "katalog GALEX", limit: "górne ograniczenie" };
  function nuvplot(box) {
    const rows = D().planets.filter((p) => p.best_ratio != null).sort((a, b) => b.best_ratio - a.best_ratio);
    const LO = -1.5, HI = 2, X0 = 190, X1 = 640, ROW = 24, TOP = 30, H = TOP + rows.length * ROW + 34;
    const svg = el("svg", { viewBox: `0 0 940 ${H}`, role: "img",
      "aria-label": "Strumień NUV w spoczynku na szczycie atmosfery każdej planety względem progu, skala logarytmiczna" });
    const x = (r) => X0 + (Math.min(Math.max(Math.log10(r), LO), HI) - LO) / (HI - LO) * (X1 - X0);
    [0.1, 1, 10, 100].forEach((v) => {
      el("line", { class: "grid", x1: x(v), x2: x(v), y1: TOP - 8, y2: H - 28 }, svg);
      txt(svg, { class: "lbl m", x: x(v), y: H - 10, "text-anchor": "middle" }, v === 1 ? "próg" : R().FMT.f1(v).replace(",0", "") + "×");
    });
    el("line", { class: "thr", x1: x(1), x2: x(1), y1: TOP - 10, y2: H - 28 }, svg);
    rows.forEach((p, i) => {
      const y = TOP + i * ROW + 8, cx = x(p.best_ratio);
      txt(svg, { class: "lbl", x: X0 - 10, y: y + 4, "text-anchor": "end" }, p.name);
      let note = (p.best_kind === "limit" ? "poniżej " : "") + R().FMT.f2(p.best_ratio) + " · " + KIND[p.best_kind];
      if (p.best_kind === "limit") {
        el("path", { class: "pt hollow", d: `M${cx - 9} ${y} L${cx + 3} ${y - 6} L${cx + 3} ${y + 6} Z`, "stroke-width": 2 }, svg);
      } else {
        el("line", { class: "whisk", x1: x(p.best_lo), x2: x(p.best_hi), y1: y, y2: y }, svg);
        if (p.best_kind === "spectrum") {
          const model = p.musc_observed < 0.5;      // mostly model or proxy: drawn hollow
          el("rect", { class: "pt" + (model ? " hollow" : ""), x: cx - 6, y: y - 6, width: 12, height: 12, "stroke-width": 2 }, svg);
          note += `, ${Math.round(p.musc_observed * 100)}% pasma z obserwacji`;
        } else el("circle", { class: "pt", cx, cy: y, r: 6, "stroke-width": 2 }, svg);
      }
      txt(svg, { class: "lbl m", x: X1 + 20, y: y + 4 }, note);
    });
    box.replaceChildren(svg);
  }

  /* ---- detector recovery curves ---- */
  function sensitivity(box) {
    const inj = D().injection, names = Object.keys(inj);
    const W = 940, H = 380, X0 = 60, X1 = 900, Y0 = 20, Y1 = 330;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
      "aria-label": "Odsetek odzyskanych wstrzykniętych rozbłysków w funkcji energii, osobno dla każdej gwiazdy" });
    const lo = 29.5, hi = 32.5, x = (e) => X0 + (e - lo) / (hi - lo) * (X1 - X0), y = (f) => Y1 - f * (Y1 - Y0);
    [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
      el("line", { class: "grid", x1: X0, x2: X1, y1: y(f), y2: y(f) }, svg);
      txt(svg, { class: "lbl m", x: X0 - 8, y: y(f) + 4, "text-anchor": "end" }, Math.round(f * 100) + "%");
    });
    for (let e = lo; e <= hi + 1e-9; e += 0.5) {
      txt(svg, { class: "lbl m", x: x(e), y: Y1 + 20, "text-anchor": "middle" }, f1(e));
    }
    txt(svg, { class: "lbl m", x: (X0 + X1) / 2, y: Y1 + 42, "text-anchor": "middle" }, "log10 energii rozbłysku w paśmie U [erg]");
    const lines = {};
    names.forEach((n, i) => {
      const pts = Object.keys(inj[n]).sort((a, b) => a - b).map((k) => `${x(+k)},${y(inj[n][k])}`).join(" ");
      lines[n] = el("polyline", { class: `line l${(i % 8) + 1}${i >= 3 ? " d" + (((i / 3) | 0) + 1) : ""}`, points: pts }, svg);
    });
    const leg = document.createElement("div"); leg.className = "chips";
    names.forEach((n, i) => {
      const b = document.createElement("button"); b.type = "button"; b.className = "chip l" + ((i % 8) + 1);
      b.textContent = n;
      const hl = (on) => names.forEach((m) => lines[m].classList.toggle("dim", on && m !== n));
      ["mouseenter", "focus"].forEach((ev) => b.addEventListener(ev, () => hl(true)));
      ["mouseleave", "blur"].forEach((ev) => b.addEventListener(ev, () => hl(false)));
      leg.appendChild(b);
    });
    box.replaceChildren(svg, leg);
  }

  /* ---- census: relation to life x radiocarbon status ---- */
  const STATUS_ORDER = ["measured", "compound", "bulk-only", "unmeasured", "not-applicable"];
  const STATUS_PL = { measured: "zmierzone", compound: "związek", "bulk-only": "tylko bulk",
    unmeasured: "niezmierzone", "not-applicable": "nie dotyczy" };
  const REL_PL = { "made-by-life": "zrobione przez życie", "hosts-life": "gospodarz życia",
    "made-without-life": "zrobione bez życia", "not-known": "nieznane", "mixed-sources": "źródła mieszane",
    "no-life-detected": "nie wykryto życia" };

  function census(box, tableEl) {
    const m = D().census.matrix, rels = Object.keys(m);
    const tot = (r) => Object.values(m[r]).reduce((a, b) => a + b, 0);
    rels.sort((a, b) => tot(b) - tot(a));
    const W = 940, ROW = 38, X0 = 190, X1 = 760, TOP = 40, H = TOP + rels.length * ROW + 20, max = tot(rels[0]);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Klasy spisu według relacji do życia i stanu pomiaru ¹⁴C" });
    STATUS_ORDER.forEach((s, i) => {
      el("rect", { class: "seg-" + s, x: X0 + i * 112, y: 8, width: 12, height: 12 }, svg);
      txt(svg, { class: "lbl m", x: X0 + i * 112 + 17, y: 18 }, STATUS_PL[s]);
    });
    rels.forEach((r, i) => {
      const y = TOP + i * ROW; let cx = X0;
      txt(svg, { class: "lbl", x: X0 - 10, y: y + 20, "text-anchor": "end" }, REL_PL[r] || r);
      STATUS_ORDER.forEach((s) => {
        const v = m[r][s] || 0; if (!v) return;
        const w = v / max * (X1 - X0);
        el("rect", { class: "seg-" + s, x: cx, y, width: w, height: 28 }, svg);
        if (w > 22) txt(svg, { class: "seglbl", x: cx + w / 2, y: y + 19, "text-anchor": "middle" }, String(v));
        cx += w;
      });
      txt(svg, { class: "lbl m", x: cx + 8, y: y + 19 }, String(tot(r)));
    });
    box.replaceChildren(svg);
    // the same numbers as a table, for reading and for assistive technology
    tableEl.replaceChildren();
    const thead = tableEl.createTHead().insertRow();
    ["relacja"].concat(STATUS_ORDER.map((s) => STATUS_PL[s]), ["razem"]).forEach((h) => { const th = document.createElement("th"); th.textContent = h; thead.appendChild(th); });
    const tb = tableEl.createTBody();
    rels.forEach((r) => {
      const row = tb.insertRow(); row.insertCell().textContent = REL_PL[r] || r;
      STATUS_ORDER.forEach((s) => { row.insertCell().textContent = m[r][s] || 0; });
      row.insertCell().textContent = tot(r);
    });
  }

  /* ---- sortable planet table ---- */
  const COLS = [
    ["name", "planeta", (p) => p.name, "s"], ["dist_ly", "ly", (p) => p.dist_ly, "n"],
    ["r_earth", "R⊕", (p) => p.r_earth, "n"], ["s_earth", "S⊕", (p) => p.s_earth, "n"],
    ["teff", "Teff, K", (p) => p.teff, "n"], ["age_gyr", "wiek, mld lat", (p) => p.age_gyr, "n"],
    ["flares", "rozbłyski", (p) => p.flares, "n"], ["flare_ratio", "rozbłyski / próg", (p) => p.flare_ratio, "n"],
    ["boost", "potrzebny wzrost", (p) => p.boost, "n"], ["e50_log", "log E50", (p) => p.e50_log, "n"],
    ["nuv_ratio", "NUV / próg", (p) => p.nuv_ratio, "n"],
  ];
  const NUV_WHY = { "not-covered": "poza polem", "blended": "jasny sąsiad obok" };
  const cell = (key, v, p) => {
    if (key === "nuv_ratio") {
      if (p.best_kind === "spectrum") return R().FMT.f2(p.best_ratio) + " (widmo)";
      if (v != null) return (p.nuv_limit ? "< " : "") + R().FMT.f2(v);
      const why = NUV_WHY[p.nuv_status] || "brak danych";
      return p.nuv_analog_hi == null ? why : `${why}; szac. ${R().FMT.f2(p.nuv_analog_lo)}–${R().FMT.f2(p.nuv_analog_hi)}`;
    }
    if (v == null) return "";
    if (key === "flare_ratio") return v === 0 ? "0 (brak detekcji)" : R().FMT.sci(v);
    if (key === "boost") return R().FMT.int(v) + "×";
    if (typeof v !== "number") return String(v);
    if (["flares", "galex_s", "teff"].includes(key)) return R().FMT.int(v);
    return R().FMT.f2(v);
  };
  function planetTable(table) {
    let sortKey = "dist_ly", dir = 1;
    const rows = D().planets.slice();
    function draw() {
      rows.sort((a, b) => {
        const get = COLS.find((c) => c[0] === sortKey)[2], x = get(a), y = get(b);
        if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1;
        return (x < y ? -1 : x > y ? 1 : 0) * dir;
      });
      table.replaceChildren();
      const hr = table.createTHead().insertRow();
      COLS.forEach(([key, label]) => {
        const th = document.createElement("th"); th.textContent = label; th.tabIndex = 0; th.scope = "col";
        if (key === sortKey) th.setAttribute("aria-sort", dir > 0 ? "ascending" : "descending");
        const go = () => { if (sortKey === key) dir = -dir; else { sortKey = key; dir = 1; } draw(); };
        th.addEventListener("click", go);
        th.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
        hr.appendChild(th);
      });
      const tb = table.createTBody();
      rows.forEach((p) => {
        const tr = tb.insertRow();
        COLS.forEach(([key, , get]) => { tr.insertCell().textContent = cell(key, get(p), p); });
      });
    }
    draw();
  }

  /* ---- solar-type hosts with only cold giants known ---- */
  function solarTable(table) {
    table.replaceChildren();
    const hr = table.createTHead().insertRow();
    ["gwiazda", "ly", "Teff, K", "wiek, mld lat", "znane olbrzymy (masa Jowisza, okres w dniach)"].forEach((h) => {
      const th = document.createElement("th"); th.textContent = h; th.scope = "col"; hr.appendChild(th);
    });
    const tb = table.createTBody();
    D().solar_systems.forEach((s) => {
      const tr = tb.insertRow();
      tr.insertCell().textContent = s.host;
      tr.insertCell().textContent = R().FMT.int(s.dist_ly);
      tr.insertCell().textContent = R().FMT.int(s.teff);
      tr.insertCell().textContent = s.age_gyr == null ? "" : R().FMT.f1(s.age_gyr);
      tr.insertCell().textContent = s.giants.map((g) => `${g.name.replace(s.host + " ", "")}: ${R().FMT.f2(g.mjup)}, ${R().FMT.int(g.period_d)}`).join("; ");
    });
  }

  /* ---- gaps: what is known about each planet, and the weakest claims ---- */
  const OK = "ok", PART = "partial", NONE = "none";
  const MARK = { ok: "● ", partial: "◐ ", none: "○ " };
  const GAP_COLS = [
    ["planeta", (p) => [null, p.name]],
    ["masa", (p) => p.mass_kind === "measured" ? [OK, "zmierzona"] : p.mass_kind === "minimum" ? [PART, "dolna granica"] : [NONE, "z modelu"]],
    ["promień", (p) => p.radius_kind === "measured" ? [OK, "zmierzony"] : [NONE, "z modelu"]],
    ["tranzyt", (p) => p.transit ? [OK, "tak"] : [NONE, "nie"]],
    ["rozbłyski TESS", (p) => p.tess_days ? [OK, `${p.flares} w ${R().FMT.int(p.tess_days)} d`] : [NONE, "brak"]],
    ["NUV", (p) => p.best_kind === "spectrum" ? (p.musc_observed >= 0.5 ? [OK, "widmo"] : [PART, "widmo, głównie model"])
      : p.best_kind === "catalogue" ? [OK, "katalog"] : p.best_kind === "limit" ? [PART, "górne ograniczenie"] : [NONE, "tylko szacunek"]],
    ["wiek", (p) => p.age_gyr != null ? [OK, R().FMT.f1(p.age_gyr) + " mld lat"] : [NONE, "brak"]],
    ["JWST", (p) => p.jwst === "host-tso-public" ? [PART, "serie gospodarza, publiczne"] : p.jwst === "host-tso-exclusive" ? [PART, "serie gospodarza, zastrzeżone"]
      : p.jwst === "host-only" ? [NONE, "tylko inne planety (bez tranzytu)"] : p.jwst === "other" ? [NONE, "inne obserwacje"]
      : p.jwst === "none" ? [NONE, "brak"] : [NONE, "nie sprawdzono"]],
    ["atmosfera", (p) => p.atm_kind === "thin-or-none" || p.atm_kind === "heavy-or-none" ? [OK, p.atm_text]
      : p.atm_kind === "inconclusive" ? [PART, p.atm_text] : [NONE, "brak opublikowanego wyniku"]],
  ];
  const READ_ORDER = ["memory", "abstract", "partial", "full-text", "measured-here"];
  function gaps(table, box) {
    table.replaceChildren();
    const hr = table.createTHead().insertRow();
    GAP_COLS.forEach(([h]) => { const th = document.createElement("th"); th.textContent = h; th.scope = "col"; hr.appendChild(th); });
    const tb = table.createTBody(), missing = GAP_COLS.map(() => 0);
    D().planets.forEach((p) => {
      const tr = tb.insertRow();
      GAP_COLS.forEach(([, f], i) => {
        const [kind, text] = f(p), td = tr.insertCell();
        td.textContent = (kind ? MARK[kind] : "") + text;
        if (kind) { td.className = "gap-" + kind; if (kind === NONE) missing[i] += 1; }
      });
    });
    const tf = table.createTFoot().insertRow();
    GAP_COLS.forEach((_, i) => { tf.insertCell().textContent = i === 0 ? "braki (○)" : String(missing[i]); });
    box.replaceChildren();
    const G = window.GRAPH, V = window.GRAPHVIEW;
    const weak = G.nodes.filter((n) => n.parent && (n.status === "hypothesis" || n.status === "open" || n.reading === "memory" || n.reading === "abstract"));
    weak.sort((a, b) => READ_ORDER.indexOf(a.reading) - READ_ORDER.indexOf(b.reading));
    const ol = document.createElement("ol"); ol.className = "ledger";
    weak.forEach((n) => {
      const li = document.createElement("li");
      const w = document.createElement("div"); w.className = "when";
      w.textContent = `${n.id} · ${V.STATUS[n.status]} · ${V.READING[n.reading]}`;
      const t = document.createElement("div"); t.textContent = n.short;
      const c = document.createElement("div"); c.className = "closer"; c.textContent = "Rozstrzygnęłoby: " + R().resolve(n.refutes);
      li.append(w, t, c); ol.appendChild(li);
    });
    box.appendChild(ol);
  }

  /* ---- ledger of changes, from the graph's own history ---- */
  function ledger(ol) {
    const items = [];
    window.GRAPH.nodes.forEach((n) => n.history.forEach((h) => items.push({ when: h.when, change: h.change, node: n })));
    items.sort((a, b) => (a.when < b.when ? -1 : 1));
    ol.replaceChildren();
    items.forEach((it) => {
      const li = document.createElement("li");
      const w = document.createElement("div"); w.className = "when";
      w.textContent = `${it.when} · ${it.node.short} · ${window.GRAPHVIEW.STATUS[it.node.status]}`;
      const p = document.createElement("div"); p.textContent = R().resolve(it.change);
      li.append(w, p); ol.appendChild(li);
    });
  }

  window.CHARTS = { dotplot, nuvplot, sensitivity, census, planetTable, solarTable, ledger, gaps };
})();
