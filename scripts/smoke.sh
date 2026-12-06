#!/usr/bin/env bash
# Render every view in headless Chromium and assert on the DOM. A syntax error in any script
# leaves the page empty, which the counts below catch (Chromium's stderr does not).
set -u
cd "$(dirname "$0")/.."
PAGE="file://$PWD/src/index.html"
BROWSER="${BROWSER:-chromium}"
fail=0
dom() { timeout 90 "$BROWSER" --headless=new --no-sandbox --disable-gpu --virtual-time-budget=4000 --dump-dom "$PAGE#$1" 2>/dev/null; }
expect() { # label, actual, minimum
  if [ "$2" -ge "$3" ]; then echo "ok   $1: $2"; else echo "FAIL $1: $2 (expected at least $3)"; fail=1; fi
}
NODES=$(node -e 'const vm=require("vm"),fs=require("fs");const c={window:{}};vm.createContext(c);vm.runInContext(fs.readFileSync("src/data/graph.js","utf8"),c);console.log(c.window.GRAPH.nodes.length)')
T=$(dom trail)
expect "graph nodes drawn" "$(grep -o 'class="node ' <<<"$T" | wc -l)" "$NODES"
expect "verdict filled" "$(grep -o '<p class="verdict" id="verdict">[^<]\{40,\}' <<<"$T" | wc -l)" 1
expect "detail panel filled" "$(grep -o '<dt>Co by to obaliło</dt>' <<<"$T" | wc -l)" 1
M=$(dom measurements)
expect "planet rows" "$(grep -o '<tr><td>' <<<"$M" | wc -l)" 31
expect "flare plot points" "$(grep -o 'class="pt' <<<"$M" | wc -l)" 40
expect "sensitivity curves" "$(dom sensitivity | grep -o '<polyline' | wc -l)" 8
expect "census bars" "$(dom census | grep -o 'class="seg-' | wc -l)" 15
expect "gap matrix rows" "$(dom gaps | grep -o '<td class="gap-[a-z]*">' | wc -l)" 248
expect "ledger entries" "$(dom ledger | grep -o 'class="when"' | wc -l)" 5
# no unresolved {{placeholder}} may reach the page, in any view or for any selected node
RAW=0
for v in trail measurements sensitivity census ledger gaps; do RAW=$((RAW + $(dom "$v" | grep -o '{{' | wc -l))); done
IDS=$(node -e 'const vm=require("vm"),fs=require("fs");const c={window:{}};vm.createContext(c);vm.runInContext(fs.readFileSync("src/data/graph.js","utf8"),c);console.log(c.window.GRAPH.nodes.map(n=>n.id).join(" "))')
for id in $IDS; do RAW=$((RAW + $(dom "trail:$id" | grep -o '{{' | wc -l))); done
if [ "$RAW" -eq 0 ]; then echo "ok   unresolved placeholders: 0"; else echo "FAIL unresolved placeholders on the page: $RAW"; fail=1; fi
exit $fail
