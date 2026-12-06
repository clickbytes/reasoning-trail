import csv, json, warnings, sys; warnings.filterwarnings("ignore")
from astroquery.mast import Observations
from astropy.coordinates import SkyCoord
import astropy.units as u
import pathlib
D=str(pathlib.Path(__file__).resolve().parent.parent/'data'/'inputs')+'/'
ho={r['hostname']:r for r in csv.DictReader(open(D+'hosts500ly.csv'))}
c=SkyCoord(float(ho['GJ 1061']['ra'])*u.deg,float(ho['GJ 1061']['dec'])*u.deg)
t=Observations.query_criteria(coordinates=c,radius=0.02*u.deg,obs_collection='HST',instrument_name='STIS/NUV-MAMA')
print("STIS NUV-MAMA observations:",len(t),flush=True)
for r in t: print("  ",r['obs_id'],r['filters'],round(float(r['t_exptime'])),r['target_name'],r['proposal_id'],flush=True)
p=Observations.get_product_list(t)
x=p[[str(f).endswith('_x1d.fits') for f in p['productFilename']]]
print("x1d products:",len(x),flush=True)
m=Observations.download_products(x,download_dir=D+'hst_gj1061',mrp_only=False,cache=True)
print(m['Local Path'] if m is not None else None)
