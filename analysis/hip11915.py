import json, math, time, warnings, urllib.parse, urllib.request
warnings.filterwarnings("ignore")
import numpy as np
from astroquery.mast import Catalogs, utils
from astropy.coordinates import SkyCoord
import astropy.units as u
TAP="https://gea.esac.esa.int/tap-server/tap/sync"
LAM=2315.7; EPH=1.98645e-8/LAM; THR,ERR=6.8e9,3.6e9
def tap(q):
    url=TAP+"?"+urllib.parse.urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":q})
    for k in range(8):
        try:
            L=urllib.request.urlopen(url,timeout=90).read().decode().strip().splitlines()
            return [dict(zip(L[0].split(','),x.split(','))) for x in L[1:]]
        except Exception as e:
            print("   gaia retry",k,str(e)[:40],flush=True); time.sleep(10)
    return None
NAME="HIP 11915"
c=utils.resolve_object(NAME); print("resolved",NAME,"->",round(c.ra.deg,5),round(c.dec.deg,5))
g=tap("SELECT s.source_id,s.ra,s.dec,s.pmra,s.pmdec,s.parallax,s.parallax_error,s.phot_g_mean_mag,s.teff_gspphot,a.lum_flame,a.radius_flame,a.age_flame,a.mass_flame "
      "FROM gaiadr3.gaia_source AS s LEFT JOIN gaiadr3.astrophysical_parameters AS a ON s.source_id=a.source_id "
      "WHERE 1=CONTAINS(POINT('ICRS',s.ra,s.dec),CIRCLE('ICRS',%f,%f,0.01)) AND s.phot_g_mean_mag<11 ORDER BY s.phot_g_mean_mag"%(c.ra.deg,c.dec.deg))
print("gaia rows:",g)
g=g[0]; plx=float(g['parallax']); d_pc=1000/plx
L=float(g['lum_flame']) if g.get('lum_flame') else None
print("distance %.1f pc = %.0f ly ; G=%.2f ; Teff(gspphot)=%s ; L(flame)=%s Lsun ; R=%s ; age(flame)=%s Gyr ; mass=%s"%(d_pc,d_pc*3.2616,float(g['phot_g_mean_mag']),g['teff_gspphot'],g['lum_flame'],g['radius_flame'],g['age_flame'],g['mass_flame']))
def pos(t):
    dt=t-2016.0
    return float(g['ra'])+float(g['pmra'])/3.6e6*dt/math.cos(math.radians(float(g['dec']))), float(g['dec'])+float(g['pmdec'])/3.6e6*dt
ra8,de8=pos(2008.0)
t=Catalogs.query_region(SkyCoord(ra8*u.deg,de8*u.deg),radius=3*u.arcmin,catalog="Galex")
ts=np.arange(2003.4,2013.31,0.1); track=[pos(x) for x in ts]; m=[]
for row in t:
    if np.ma.is_masked(row['nuv_mag']) or float(row['nuv_mag'])<=0: continue
    seps=[math.hypot((float(row['ra'])-a)*math.cos(math.radians(b)),float(row['dec'])-b)*3600 for a,b in track]
    if min(seps)<=5: m.append(dict(nuv_mag=float(row['nuv_mag']),err=float(row['nuv_magerr']),exptime=float(row['nuv_exptime']),survey=str(row['survey']),sep=round(min(seps),2),artifact=int(row['nuv_artifact']),fuv_mag=float(row['fuv_mag']) if not np.ma.is_masked(row['fuv_mag']) else None))
print("GALEX rows within 3':",len(t),"; matches:",m)
out={"name":NAME,"gaia":g,"dist_ly":round(d_pc*3.2616,1),"matches":m}
if m and L:
    mag=float(np.median([x['nuv_mag'] for x in m]))
    N_E=10**(-0.4*(mag+48.6))*2.99792458e18/LAM**2/EPH
    a=math.sqrt(L)                      # AU, distance of one Earth flux
    N=N_E*(d_pc*206264.806/a)**2
    print("NUV %.2f AB -> at 1 Earth flux (a=%.3f AU): N_TOA=%.2e photons cm-2 s-1 A-1 = %.0f x threshold (range %.0f-%.0f)"%(mag,a,N,N/THR,N/(THR+ERR),N/(THR-ERR)))
    out.update(nuv_mag=mag,a_au=round(a,3),n_toa=N,ratio=N/THR,ratio_lo=N/(THR+ERR),ratio_hi=N/(THR-ERR),lum_sun=L)
json.dump(out,open(str(__import__('pathlib').Path(__file__).resolve().parent.parent/'data'/'inputs'/'hip11915.json'),'w'),indent=1)
