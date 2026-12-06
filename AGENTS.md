# Notes for agents

- Read [docs/BRIEF.md](docs/BRIEF.md) and [docs/STACK.md](docs/STACK.md) first. Everything in the repository is in English except the Polish texts of the page (`src/data/graph.js`, `src/index.html`, chart labels).
- **Measured results come from data.** A number this project measured (counts, ratios, boosts, exposures) must be a `{{placeholder}}` in `src/data/graph.js`, resolved from `src/data/data.js`. Constants quoted from the literature (the Rimmer threshold, a year, a temperature) may be typed, with the source named in the text.
- Never edit `src/data/data.js` by hand: run `python scripts/build_data.py`. Inputs live in `data/inputs/`.
- **Records are append-only.** A wrong claim keeps its node, its status becomes `retracted`, and a line is added to its `history` with the date and the reason. Never reword a claim to earn a better status. A retracted node without history fails the check.
- Every node states how it is known (`reading`) and what would refute it (`refutes`). Do not mark something `established` that was read only as an abstract or recalled from memory.
- Use the lab's vocabulary of verdicts. Never write that life, or its origin, was found.
- Before a commit: `python scripts/build_data.py --check`, `python -m unittest discover -s tests`, `node scripts/check_graph.js`, `node --check` on every file in `src/js/`, `bash scripts/smoke.sh`. Chromium's stderr does not report script errors, so a clean run of the browser proves nothing; the smoke test checks the rendered DOM.
- Colours only through the CSS variables at the top of `src/css/style.css`. Status is shown by shape as well as colour; keep it that way.
- Branches: work on `research/<name>`, merge to `main` by a pull request.
