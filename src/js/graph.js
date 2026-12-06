// Interactive reasoning graph: a left-to-right tree plus dashed cross-links. Vanilla SVG.
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const STATUS = {
    established: "ustalone", measured: "zmierzone, z zastrzeżeniami", hypothesis: "hipoteza",
    retracted: "wycofane", open: "otwarte",
  };
  const READING = {
    "measured-here": "zmierzone tutaj", "full-text": "przeczytane w pełnym tekście",
    partial: "przeczytane częściowo", abstract: "tylko streszczenie", memory: "z pamięci, niezweryfikowane",
  };
  const COL = [{ x: 10, w: 200, chars: 22 }, { x: 250, w: 190, chars: 21 }, { x: 480, w: 310, chars: 36 }];
  const LEAF_GAP = 58, TOP = 20;

  const el = (name, attrs, parent) => {
    const e = document.createElementNS(NS, name);
    for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const wrap = (text, n) => {
    const out = []; let cur = "";
    for (const w of text.split(" ")) {
      if ((cur + " " + w).trim().length > n && cur) { out.push(cur); cur = w; } else cur = (cur + " " + w).trim();
    }
    if (cur) out.push(cur);
    return out;
  };

  function marker(status, cx, cy, parent) {
    const g = el("g", { class: "mark s-" + status }, parent);
    if (status === "established") el("circle", { cx, cy, r: 6, class: "mark solid" }, g);
    else if (status === "measured") el("rect", { x: cx - 6, y: cy - 6, width: 12, height: 12, class: "mark solid" }, g);
    else if (status === "hypothesis") el("path", { d: `M${cx} ${cy - 7} L${cx + 7} ${cy + 6} L${cx - 7} ${cy + 6} Z`, class: "mark" }, g);
    else if (status === "retracted") {
      el("circle", { cx, cy, r: 6.5, class: "mark" }, g);
      el("path", { d: `M${cx - 4} ${cy - 4} L${cx + 4} ${cy + 4} M${cx + 4} ${cy - 4} L${cx - 4} ${cy + 4}`, class: "mark" }, g);
    } else el("circle", { cx, cy, r: 6.5, class: "mark", "stroke-dasharray": "3 2" }, g);
    return g;
  }

  function layout(nodes) {
    const byId = {}, kids = {};
    nodes.forEach((n) => { byId[n.id] = n; kids[n.id] = []; });
    nodes.forEach((n) => { if (n.parent) kids[n.parent].push(n.id); });
    const level = (n) => (n.parent ? 1 + level(byId[n.parent]) : 0);
    let leaf = 0;
    const place = (id) => {
      const n = byId[id]; n.level = level(n);
      if (!kids[id].length) { n.y = TOP + leaf++ * LEAF_GAP + 20; return; }
      kids[id].forEach(place);
      const ys = kids[id].map((k) => byId[k].y);
      n.y = (Math.min(...ys) + Math.max(...ys)) / 2;
    };
    place(nodes.find((n) => !n.parent).id);
    return { byId, kids, height: TOP * 2 + leaf * LEAF_GAP };
  }

  function init(svg, panel, chipsBox, onNavigate) {
    const G = window.GRAPH, R = window.RT;
    const { byId, kids, height } = layout(G.nodes);
    svg.setAttribute("viewBox", `0 0 960 ${height}`);
    const active = new Set(Object.keys(STATUS));
    let selected = null;

    const box = (n) => {
      const c = COL[n.level]; const lines = wrap(n.short, c.chars);
      return { x: c.x, w: c.w, h: lines.length * 17 + 16, lines };
    };
    G.nodes.forEach((n) => { n.box = box(n); });

    const edgeLayer = el("g", {}, svg), nodeLayer = el("g", {}, svg);
    G.nodes.forEach((n) => {
      if (!n.parent) return;
      const p = byId[n.parent], x1 = p.box.x + p.box.w, x2 = n.box.x, mx = (x1 + x2) / 2;
      el("path", { class: "edge", d: `M${x1} ${p.y} C${mx} ${p.y} ${mx} ${n.y} ${x2} ${n.y}` }, edgeLayer);
    });
    G.edges.forEach(([a, b, label], i) => {
      const A = byId[a], B = byId[b], xr = A.box.x + A.box.w, off = 18 + (i % 3) * 9;
      const path = el("path", { class: "edge cross",
        d: `M${xr} ${A.y} C${xr + off} ${A.y} ${xr + off} ${B.y} ${B.box.x + B.box.w} ${B.y}` }, edgeLayer);
      path.setAttribute("data-from", a); path.setAttribute("data-to", b);
      const t = el("text", { class: "edgelabel", x: xr + off + 6, y: (A.y + B.y) / 2 + 4, "data-from": a, "data-to": b }, edgeLayer);
      t.textContent = label;
    });

    G.nodes.forEach((n) => {
      const b = n.box;
      const g = el("g", { class: "node " + n.status, tabindex: 0, role: "button",
        "aria-label": `${n.short}. ${STATUS[n.status]}.`, "data-id": n.id }, nodeLayer);
      el("rect", { class: "box", x: b.x, y: n.y - b.h / 2, width: b.w, height: b.h, rx: 6 }, g);
      marker(n.status, b.x + 16, n.y, g);
      b.lines.forEach((ln, i) => {
        const t = el("text", { class: "t", x: b.x + 32, y: n.y - (b.lines.length - 1) * 8.5 + i * 17 + 5 }, g);
        t.textContent = ln;
      });
      g.addEventListener("click", () => select(n.id));
      g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(n.id); } });
    });

    // chips
    Object.keys(STATUS).forEach((s) => {
      const c = document.createElement("button");
      c.className = "chip"; c.type = "button"; c.setAttribute("aria-pressed", "true");
      const m = el("svg", { width: 16, height: 16, viewBox: "0 0 16 16", "aria-hidden": "true" });
      marker(s, 8, 8, m); c.appendChild(m);
      c.appendChild(document.createTextNode(STATUS[s]));
      c.addEventListener("click", () => {
        if (active.has(s)) active.delete(s); else active.add(s);
        c.setAttribute("aria-pressed", String(active.has(s))); refresh();
      });
      chipsBox.appendChild(c);
    });

    function refresh() {
      // a cross-link and its label light up only for the selected node, so labels never pile up
      svg.querySelectorAll(".edge.cross, .edgelabel").forEach((e) => {
        e.classList.toggle("on", e.getAttribute("data-from") === selected || e.getAttribute("data-to") === selected);
      });
      svg.querySelectorAll(".node").forEach((g) => {
        const n = byId[g.getAttribute("data-id")];
        g.classList.toggle("dim", !active.has(n.status));
        g.classList.toggle("sel", n.id === selected);
        g.classList.toggle("retracted", n.status === "retracted");
      });
    }

    function line(parent, tag, text) { const e = document.createElement(tag); e.textContent = text; parent.appendChild(e); return e; }

    function select(id) {
      selected = id; const n = byId[id]; refresh();
      panel.replaceChildren();
      const badge = document.createElement("span"); badge.className = "badge s-" + n.status;
      const ms = el("svg", { width: 16, height: 16, viewBox: "0 0 16 16", "aria-hidden": "true" }); marker(n.status, 8, 8, ms);
      badge.appendChild(ms); badge.appendChild(document.createTextNode(STATUS[n.status]));
      panel.appendChild(badge);
      line(panel, "h3", n.short);
      line(panel, "p", R.resolve(n.summary));
      const dl = document.createElement("dl"); panel.appendChild(dl);
      line(dl, "dt", "Skąd to wiemy"); line(dl, "dd", READING[n.reading]);
      line(dl, "dt", "Co by to obaliło"); line(dl, "dd", R.resolve(n.refutes));
      if (n.history.length) {
        line(dl, "dt", "Historia zmian");
        const dd = document.createElement("dd"); const ul = document.createElement("ul"); ul.className = "hist";
        n.history.forEach((h) => line(ul, "li", `${h.when}: ${R.resolve(h.change)}`));
        dd.appendChild(ul); dl.appendChild(dd);
      }
      const rel = [];
      if (n.parent) rel.push([n.parent, "nadrzędny"]);
      kids[id].forEach((k) => rel.push([k, "podrzędny"]));
      G.edges.forEach(([a, b, l]) => { if (a === id) rel.push([b, l + " →"]); if (b === id) rel.push([a, "← " + l]); });
      if (rel.length) {
        line(dl, "dt", "Powiązane");
        const dd = document.createElement("dd"); dd.className = "rel";
        rel.forEach(([rid, how], i) => {
          const a = document.createElement("a"); a.tabIndex = 0; a.textContent = byId[rid].short;
          a.addEventListener("click", () => select(rid));
          a.addEventListener("keydown", (e) => { if (e.key === "Enter") select(rid); });
          dd.appendChild(a); dd.appendChild(document.createTextNode(` (${how})` + (i < rel.length - 1 ? "; " : "")));
        });
        dl.appendChild(dd);
      }
      if (n.view) {
        const btn = document.createElement("button"); btn.className = "chip"; btn.type = "button";
        btn.textContent = "Pokaż dane"; btn.addEventListener("click", () => onNavigate(n.view));
        panel.appendChild(btn);
      }
    }
    select(G.nodes[0].id);
    return { select: (id) => { if (byId[id]) select(id); } };
  }

  window.GRAPHVIEW = { init, STATUS, READING };
})();
