# Stack

- **Page:** static HTML, CSS and vanilla JavaScript. No framework, no bundler, no external request. Charts are plain SVG drawn by `src/js/charts.js` and `src/js/graph.js`. Opens from `file://`.
- **Data:** `scripts/build_data.py` (Python 3, standard library only) reads `data/inputs/` and writes `src/data/data.js`. `--check` fails if the file is stale.
- **Authored content:** `src/data/graph.js`. Placeholders `{{path.to.value|fmt}}` are resolved by `src/js/resolve.js`; a missing key throws.
- **Checks:** `node scripts/check_graph.js` (structure, depth at most 4 levels, placeholders resolve, retracted nodes have history); `python -m unittest discover -s tests` (data invariants).
- **Analysis (optional):** `analysis/*.py` need `lightkurve` and `scipy` in a virtual environment and network access to MAST and the NASA Exoplanet Archive. They write into `data/inputs/`; rebuild the data afterwards.
- **Visual check:** `chromium --headless=new --no-sandbox --screenshot=out.png "file://$PWD/src/index.html#trail"` (views: trail, measurements, sensitivity, census, ledger).
- **Accessibility:** tabs are real `role=tab` controls with arrow-key navigation; graph nodes are focusable buttons; census numbers are also given as a table; status is encoded by shape and text as well as colour; light and dark themes follow the system.
