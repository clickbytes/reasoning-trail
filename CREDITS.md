# Credits

This project is in the public domain (CC0 1.0, see [`LICENSE`](LICENSE)). It stands on the work of others, listed here with the licence under which their material is used. Their material is **not** in the public domain: it keeps its own licence, and the files that hold it are marked in [`REUSE.toml`](REUSE.toml).

## Material held in this repository

| Who | What | Where in this repository | Licence |
|---|---|---|---|
| NASA Exoplanet Archive; MAST; MUSCLES; Swift UVOT (HEASARC); Gaia; Half-Life 3 (census copy) | numbers, catalogue rows and coverage tables read from these sources, as JSON, CSV and text (28 files) | `data/inputs/` | LicenseRef-not-verified; the Half-Life 3 README states CC-BY-4.0 for its census copy, not re-checked here |

## Works this project builds on (cited, not copied)

- MAST, the Mikulski Archive for Space Telescopes (STScI): the archive of the MUSCLES spectra (the FITS files are not kept here; download them from MAST) and of the TESS light curves read by `analysis/flares.py`.
- MUSCLES Treasury Survey: the M-dwarf spectra behind `data/inputs/muscles_nuv.json` (200 to 280 nm flux).
- Half-Life 3 project (a sibling project of the lab): `data/inputs/census.csv` is a copy of its census, `data/census.csv`.
- Rimmer et al. (2018): the flare criterion and the quiescent NUV threshold against which the 500 ly measurements are read (cited in the README).
- Morrissey et al. (2007), arXiv:0706.0755: the GALEX NUV zero point used in `data/inputs/gp2_nuv.json`.
- Manara et al. (2023), Protostars and Planets VII, chapter 15, table 1: the regions and their distances, `data/inputs/pp7_regions.json`.
- Gaia Collaboration, Gaia DR3: source identifiers, proper motions and parallaxes of the hosts (`data/inputs/hip11915.json`, `data/inputs/galex_nuv.json`, `data/inputs/disks.json`).
- Swift UVOT Serendipitous Source Catalogue, HEASARC: `data/inputs/proxima_uvot.json`.
- The published papers whose results are recorded in `data/inputs/` (JWST atmospheres, balance parameters and the census): one citation per record, in the files themselves.

## Acknowledgement

This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.
