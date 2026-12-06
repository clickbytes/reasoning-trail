#!/usr/bin/env node
// Structural checks for the reasoning graph. Run: node scripts/check_graph.js
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..", "src");
const ctx = { window: {}, console };
ctx.window.window = ctx.window;
vm.createContext(ctx);
for (const f of ["data/data.js", "data/graph.js", "js/resolve.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, f), "utf8"), ctx, { filename: f });
}
const { GRAPH, RT } = ctx.window;

const errors = [];
const err = (m) => errors.push(m);
const MAX_DEPTH = 4;                       // levels, root included
const STATUS = ["established", "measured", "hypothesis", "retracted", "open"];
const READING = ["measured-here", "full-text", "partial", "abstract", "memory"];
const VIEWS = ["trail", "measurements", "sensitivity", "census", "ledger", "gaps"];

const byId = new Map();
for (const n of GRAPH.nodes) {
  if (byId.has(n.id)) err("duplicate id " + n.id);
  byId.set(n.id, n);
}
const depth = (n, seen = new Set()) => {
  if (!n.parent) return 1;
  if (seen.has(n.id)) { err("cycle at " + n.id); return 99; }
  seen.add(n.id);
  const p = byId.get(n.parent);
  if (!p) { err(`${n.id}: unknown parent ${n.parent}`); return 99; }
  return 1 + depth(p, seen);
};
const roots = GRAPH.nodes.filter((n) => !n.parent);
if (roots.length !== 1) err("expected exactly one root, found " + roots.length);

for (const n of GRAPH.nodes) {
  if (depth(n) > MAX_DEPTH) err(`${n.id}: deeper than ${MAX_DEPTH} levels`);
  if (!STATUS.includes(n.status)) err(`${n.id}: bad status ${n.status}`);
  if (!READING.includes(n.reading)) err(`${n.id}: bad reading ${n.reading}`);
  if (n.view && !VIEWS.includes(n.view)) err(`${n.id}: bad view ${n.view}`);
  if (!n.refutes || !n.refutes.trim()) err(`${n.id}: empty "refutes"`);
  if (n.status === "retracted" && !n.history.length) err(`${n.id}: retracted without history`);
  for (const text of [n.summary, n.refutes, ...n.history.map((h) => h.change)]) {
    try { RT.resolve(text); } catch (e) { err(`${n.id}: ${e.message}`); }
  }
}
for (const [a, b] of GRAPH.edges) {
  if (!byId.has(a) || !byId.has(b)) err(`edge ${a}->${b}: unknown node`);
}
if (errors.length) { console.error(errors.map((e) => "FAIL " + e).join("\n")); process.exit(1); }
console.log(`graph ok: ${GRAPH.nodes.length} nodes, ${GRAPH.edges.length} cross-links, max depth ${Math.max(...GRAPH.nodes.map((n) => depth(n)))}`);
