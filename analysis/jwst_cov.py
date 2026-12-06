import csv, json, sys, warnings, collections; warnings.filterwarnings("ignore")
from astroquery.mast import Observations
from astropy.coordinates import SkyCoord
import astropy.units as u
import pathlib
D=str(pathlib.Path(__file__).resolve().parent.parent/'data'/'inputs')+'/'
ho={r['hostname']:r for r in csv.DictReader(open(D+'hosts500ly.csv'))}
pl={r['pl_name']:r['hostname'] for r in csv.DictReader(open(D+'planets500ly.csv'))}
hosts=sorted({pl[l.strip()] for l in open(D+'hz31.txt') if l.strip()})
out={}
for h in hosts:
    c=SkyCoord(float(ho[h]['ra'])*u.deg,float(ho[h]['dec'])*u.deg)
    t=None
    for k in range(3):
        try: t=Observations.query_criteria(coordinates=c,radius=0.01*u.deg,obs_collection='JWST'); break
        except Exception as e: print(h,"retry",k,str(e)[:40],flush=True)
    if t is None: out[h]={"status":"query-failed"}; continue
    rows=[]
    for r in t:
        rows.append({"obs_id":str(r['obs_id']),"instrument":str(r['instrument_name']),"filters":str(r['filters']),"type":str(r['dataproduct_type']),
                     "proposal":str(r['proposal_id']),"rights":str(r['dataRights']),"exptime":float(r['t_exptime'] or 0),"target":str(r['target_name']),
                     "t_min":float(r['t_min']) if r['t_min'] else None})
    tso=[x for x in rows if x['type']=='timeseries']
    props=sorted({x['proposal'] for x in tso})
    out[h]={"status":"ok","n_obs":len(rows),"n_tso":len(tso),"proposals_tso":props,
            "instruments_tso":dict(collections.Counter(x['instrument'] for x in tso)),
            "public_tso":sum(1 for x in tso if x['rights']=='PUBLIC'),"rows":rows}
    print("%-17s JWST obs %3d | time-series %3d (public %3d) | %s | proposals %s"%(h,len(rows),len(tso),out[h]["public_tso"],
          dict(collections.Counter(x['instrument'] for x in tso)),props[:8]),flush=True)
json.dump(out,open(D+'jwst_coverage.json','w'),indent=1)
