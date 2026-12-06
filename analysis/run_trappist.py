# Uses gPhoton2 (MillionConcepts/gPhoton2) installed from source; large files are kept in ~/.cache/gphoton2, not in this repository.
import math, os, sys, warnings; warnings.filterwarnings("ignore")
import pandas as pd
from gPhoton.pipeline import execute_pipeline
import os
ROOT=os.path.expanduser("~/.cache/gphoton2/work")
os.makedirs(ROOT, exist_ok=True)
# Gaia DR3 TRAPPIST-1 (epoch 2016.0); proper motion mas/yr
RA16, DEC16, PMRA, PMDE = 346.62270, -5.04140, 930.5, -479.3
# GALEX eclipse start seconds -> decimal year (GALEX time = unix - 315964800)
def year(galex_s): return 1970 + (galex_s + 315964800) / 31556925.97
rows=[]
for ecl, t0 in ((6891, 7.763490e8), (6892, 7.763549e8)):
    y = year(t0); dt = y - 2016.0
    dec = DEC16 + PMDE/3.6e6*dt; ra = RA16 + PMRA/3.6e6*dt/math.cos(math.radians(DEC16))
    rows.append(dict(eclipse=ecl, ra=ra, dec=dec)); print(ecl, "epoch %.3f"%y, "ra %.6f dec %.6f"%(ra,dec), flush=True)
cat=os.path.join(ROOT,"trappist1_sources.csv"); pd.DataFrame(rows).to_csv(cat,index=False)
for ecl in (6891, 6892):
    print("== eclipse", ecl, flush=True)
    out = execute_pipeline(ecl, "NUV", depth=20, local_root=ROOT, source_catalog_file=cat, threads=4, verbose=2,
                           write={"image": True, "movie": False}, aperture_sizes=(12.8,))
    print("pipeline returned", out, flush=True)
