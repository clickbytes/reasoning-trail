# Uses gPhoton2 (MillionConcepts/gPhoton2) installed from source; large files are kept in ~/.cache/gphoton2, not in this repository.
import sys, json, math, warnings; warnings.filterwarnings("ignore")
import pandas as pd
from gPhoton.search.core import galex_cone_search
name, ra, dec, pmra, pmdec = sys.argv[1], *map(float, sys.argv[2:6])
# Gaia DR3 epoch 2016.0 position, propagated to GALEX NUV epochs when each eclipse is chosen
res = galex_cone_search(ra, dec)
print(name, "type:", type(res))
try:
    df = res if hasattr(res, "columns") else pd.DataFrame(res)
    print(df.shape); print(list(df.columns)[:40])
    print(df.head(12).to_string()[:3000])
except Exception as e:
    print("could not tabulate:", e); print(str(res)[:1500])
