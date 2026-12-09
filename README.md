# Reasoning Trail

An interactive infographic of **how we reasoned** about one question: *do we have more signatures of the origin of life than we thought, especially around the stars within about 500 light-years?* It is a static site (HTML and JavaScript, no libraries, no network).

The point is the trail, not only the answer. Each step is a node with a status, how it is known (measured here, read in full text, abstract only, from memory), what would refute it, and its history. A wrong claim is struck through and dated, never deleted.

**This is a map of reasoning, not evidence.** Nothing here is a detection of life or of its origin. Unpublished, not peer reviewed.

## Open it

Open `src/index.html` in a browser. It works from a file; there is no server and no build step for the page.

| View | What it shows |
| --- | --- |
| Ślad rozumowania | the reasoning graph: 50 nodes, 25 cross-links, filter by status, a detail panel per node; `#trail:C6` links straight to a node |
| Pomiary 500 ly | flare power of each host star against the flare criterion of Rimmer et al. 2018, quiescent NUV at each planet against their quiescent threshold, and the 31 planets in a sortable table |
| Czułość detektora | what the flare detector can and cannot see, from injected artificial flares |
| Spis half-life-3 | the census of classes by relation to life and radiocarbon status (copy from half-life-3, public domain) |
| Luki | per planet, where each value comes from (measured, partial, model or missing), and the claims that rest on the weakest knowledge, with what would settle them |
| Księga zmian | the append-only ledger of what changed along the way, with reasons |

## What it holds

- `src/data/graph.js` is the authored reasoning (Polish). `src/data/data.js` is **generated** from `data/inputs/` by `scripts/build_data.py`; every measured number on the page comes from it.
- `analysis/` holds the scripts that produced the measurements: `hz.py` (planet selection), `flares.py` (flare detection in TESS light curves), `inject.py` and `inject2.py` (detector sensitivity), `galex_nuv.py` (GALEX catalogue NUV with Gaia proper motions), `muscles_nuv.py` (200 to 280 nm flux from MUSCLES spectra; the FITS files are not kept here, download them from MAST), `hip11915.py`. They were written in a scratch directory and adapted to repository paths; they have not been re-run from here. They need `lightkurve` (see [docs/STACK.md](docs/STACK.md)).
- `docs/FORMULA-SEARCH.md` records how the balance equation was found, step by step with the wrong turns, and where it now lives: the public project [clickbytes/FORMULA-OF-LIFE](https://github.com/clickbytes/FORMULA-OF-LIFE).
- `docs/BALANCE.md` sets out the balance equation that would join the lab's projects, with three iterations of its parameter count (from 3636 to 217, of which 6 decide the origin question) and the measurements each term needs.
- `docs/BRIEF.md` states what the page claims, what it measured, and what it did not.

## Checks

```bash
python scripts/build_data.py --check
python -m unittest discover -s tests
node scripts/check_graph.js
bash scripts/smoke.sh        # renders every view in headless Chromium and checks the DOM
for f in src/js/*.js; do node --check "$f"; done
```

## Related

Sibling projects in the lab: [Recurrent Abiogenesis](../recurrent-abiogenesis/), [Half-Life 3](../../earth-science/half-life-3/) and [Fate of Carbon](../../earth-science/fate-of-carbon/). The census on the page is a copy of Half-Life 3's `data/census.csv`.

## Licence

Public domain. Everything written for this project (text, data and code) is dedicated to the public domain under [CC0 1.0](LICENSE): no rights are claimed, and anyone may copy, change and use it for any purpose without asking. Third-party material keeps its own licence; it is listed in [`CREDITS.md`](CREDITS.md) and marked file by file in [`REUSE.toml`](REUSE.toml).

If you think I deserve a contribution, please put my name somewhere in credits list. That should warm my heart <3
