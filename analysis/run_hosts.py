# Uses gPhoton2 (MillionConcepts/gPhoton2) installed from source; large files are kept in ~/.cache/gphoton2, not in this repository.
import math, os, sys, json, time, warnings, urllib.parse, urllib.request; warnings.filterwarnings("ignore")
import pandas as pd
from gPhoton.pipeline import execute_pipeline
from gPhoton.search.core import galex_cone_search
import os
ROOT=os.path.expanduser("~/.cache/gphoton2/work"); D=os.environ.get("TRAIL_DATA","data/inputs")+"/"
TAP="https://gea.esac.esa.int/tap-server/tap/sync"
nuv=json.load(open(D+"galex_nuv.json"))["hosts"]; ids={h["host"]:h["gaia_dr3"] for h in nuv if h.get("gaia_dr3")}
def gaia(sid):
    q="SELECT ra,dec,pmra,pmdec FROM gaiadr3.gaia_source WHERE source_id=%s"%sid
    for k in range(10):
        try:
            L=urllib.request.urlopen(TAP+"?"+urllib.parse.urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":q}),timeout=60).read().decode().strip().splitlines()
            return dict(zip(L[0].split(","),map(float,L[1].split(","))))
        except Exception as e: print("  gaia retry",k,str(e)[:30],flush=True); time.sleep(10)
year=lambda s: 1970+(s+315964800)/31556925.97
for host in sys.argv[1:]:
    g=gaia(ids[host]); print("==",host,g,flush=True)
    ec=galex_cone_search(g["ra"],g["dec"]); ec=ec[ec["nuv_has_raw6"]==True]
    print("   eclipses with NUV raw6:",list(zip(ec["eclipse"],ec["plan_type"],ec["ok_exposure_time"].round())),flush=True)
    rows=[]
    for _,e in ec.iterrows():
        dt=year(e["eclipse_start"])-2016.0
        rows.append(dict(eclipse=int(e["eclipse"]),ra=g["ra"]+g["pmra"]/3.6e6*dt/math.cos(math.radians(g["dec"])),dec=g["dec"]+g["pmdec"]/3.6e6*dt))
    cat=os.path.join(ROOT,host.replace(" ","_")+"_sources.csv"); pd.DataFrame(rows).to_csv(cat,index=False)
    for r in rows:
        try:
            execute_pipeline(r["eclipse"],"NUV",depth=20,local_root=ROOT,source_catalog_file=cat,threads=4,verbose=1,write={"image":True,"movie":False},aperture_sizes=(12.8,))
            print("   done eclipse",r["eclipse"],flush=True)
        except Exception as e: print("   FAILED eclipse",r["eclipse"],str(e)[:120],flush=True)
