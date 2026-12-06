"""GALEX catalogue NUV photometry of the host stars, propagated by Gaia DR3 proper motion.
Photon flux density at the planet (top of atmosphere) against Rimmer et al. 2018 eq. 33."""
import csv, json, math, sys, time, warnings, urllib.parse, urllib.request
warnings.filterwarnings("ignore")
import numpy as np
from astroquery.mast import Catalogs
from astropy.coordinates import SkyCoord
import astropy.units as u
import pathlib
D=str(pathlib.Path(__file__).resolve().parent.parent/'data'/'inputs')+'/'
TAP="https://gea.esac.esa.int/tap-server/tap/sync"
LAM=2315.7               # GALEX NUV effective wavelength, Angstrom
EPH=1.98645e-8/LAM       # photon energy, erg
THR, THR_ERR = 6.8e9, 3.6e9   # photons cm-2 s-1 A-1, Rimmer 2018 eq. 33 (sulfite), 200-280 nm
T0, T1 = 2003.4, 2013.3  # GALEX NUV operations
# Gaia DR3 distances where the NASA archive composite value is wrong (checked 2026-12-06)
DIST={'GJ 273':1000/264.13,'Gl 725 B':1000/283.84}
def f(x):
    try: return float(x)
    except: return None
pl=list(csv.DictReader(open(D+'planets500ly.csv')))
ho={r['hostname']:r for r in csv.DictReader(open(D+'hosts500ly.csv'))}
names=[l.strip() for l in open(D+'hz31.txt') if l.strip()]
byname={r['pl_name']:r for r in pl}
hosts=sorted({byname[n]['hostname'] for n in names})
ONLY=sys.argv[1:]
if ONLY: hosts=[h for h in hosts if h in ONLY]; names=[n for n in names if byname[n]['hostname'] in ONLY]
def gaia(ra,dec,plx):
    q=("SELECT source_id,ra,dec,pmra,pmdec,parallax,phot_g_mean_mag FROM gaiadr3.gaia_source WHERE "
       "1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',%f,%f,0.03)) AND parallax>%f AND parallax<%f AND pmra IS NOT NULL"%(ra,dec,0.9*plx,1.1*plx))
    url=TAP+"?"+urllib.parse.urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":q})
    for k in range(5):
        try:
            L=urllib.request.urlopen(url,timeout=60).read().decode().strip().splitlines()
            return [dict(zip(L[0].split(','),x.split(','))) for x in L[1:]]
        except Exception as e:
            print("   gaia retry",k,str(e)[:40],flush=True); time.sleep(8)
    return None
def pos(g,t):
    dt=t-2016.0; d=float(g['dec'])+float(g['pmdec'])/3.6e6*dt
    return float(g['ra'])+float(g['pmra'])/3.6e6*dt/math.cos(math.radians(float(g['dec']))), d
def sep(ra1,d1,ra2,d2):
    return math.hypot((ra1-ra2)*math.cos(math.radians(d1)),d1-d2)*3600
out=[]
for h in hosts:
    r=ho[h]; d_pc=DIST.get(h,f(r['sy_dist'])); rec={"host":h,"dist_pc":d_pc}
    cands=gaia(f(r['ra']),f(r['dec']),1000/d_pc)
    if not cands: rec["status"]="no-gaia"; out.append(rec); print(h,"no Gaia match:", "service failed" if cands is None else "zero rows (plx %.1f mas)"%(1000/d_pc),flush=True); continue
    best=None
    for g in cands:
        s=min(sep(*pos(g,t),f(r['ra']),f(r['dec'])) for t in (2016.0,2015.5,2000.0))
        if best is None or s<best[0]: best=(s,g)
    s0,g=best; pm=math.hypot(float(g['pmra']),float(g['pmdec']))/1000
    rec.update(gaia_dr3=g['source_id'],pm_arcsec_yr=round(pm,3),archive_sep_arcsec=round(s0,2),n_gaia_cands=len(cands))
    ra8,de8=pos(g,2008.0)
    try:
        t=Catalogs.query_region(SkyCoord(ra8*u.deg,de8*u.deg),radius=3*u.arcmin,catalog="Galex")
    except Exception as e:
        rec["status"]="galex-query-failed"; out.append(rec); print(h,"GALEX query failed",str(e)[:50],flush=True); continue
    ts=np.arange(T0,T1+1e-9,0.1); track=[pos(g,x) for x in ts]
    matches=[]; near=0; texp=[]
    for row in t:
        m=float(row['nuv_mag']) if row['nuv_mag'] is not None and not np.ma.is_masked(row['nuv_mag']) else -999
        ra,de=float(row['ra']),float(row['dec'])
        seps=[sep(ra,de,a,b) for a,b in track]; i=int(np.argmin(seps))
        if seps[i]<120 and row['nuv_exptime'] and not np.ma.is_masked(row['nuv_exptime']): texp.append(float(row['nuv_exptime']))
        if m<=0: continue
        if seps[i]<=30: near+=1
        if seps[i]<=5.0:
            matches.append({"nuv_mag":round(m,3),"err":round(float(row['nuv_magerr']),3),"exptime_s":float(row['nuv_exptime']),
                            "survey":str(row['survey']),"sep_arcsec":round(seps[i],2),"epoch":round(float(ts[i]),1),
                            "artifact":int(row['nuv_artifact']) if not np.ma.is_masked(row['nuv_artifact']) else None})
    rec.update(n_catalog_rows=len(t),nuv_sources_within_30as=near,max_exptime_s=max(texp) if texp else 0,matches=matches)
    if matches:
        mags=[x['nuv_mag'] for x in matches]; rec.update(status="detected",nuv_mag_median=float(np.median(mags)),nuv_mag_bright=min(mags),nuv_mag_faint=max(mags))
    elif texp:
        rec.update(status="upper-limit",nuv_mag_limit=round(20.8+1.25*math.log10(max(texp)/100),2))
    else:
        rec["status"]="not-covered"
    out.append(rec)
    print("%-17s pm %.2f\"/yr arch-sep %5.2f\" rows %3d  %-11s %s"%(h,pm,s0,len(t),rec["status"],
          " ".join("%.2f(%s,%ds,%.1f\")"%(x['nuv_mag'],x['survey'],x['exptime_s'],x['sep_arcsec']) for x in matches) or ("lim %.2f"%rec.get('nuv_mag_limit') if rec.get('nuv_mag_limit') else "")),flush=True)
def nlam(mag):   # photons cm-2 s-1 A-1 at Earth
    fnu=10**(-0.4*(mag+48.6)); return fnu*2.99792458e18/LAM**2/EPH
print("\n%-20s %7s %9s %11s %9s"%("planet","NUV mag","at","N_TOA","N/thr"))
hostrec={x['host']:x for x in out}; planets=[]
for n in names:
    p=byname[n]; h=p['hostname']; rec=hostrec[h]; r=ho[h]
    R,T,S,d=f(r['st_rad']),f(r['st_teff']),f(p['pl_insol']),DIST.get(h,f(r['sy_dist']))
    row={"planet":n,"host":h,"status":rec["status"]}
    if rec["status"] in("detected","upper-limit") and R and T and S:
        L=R**2*(T/5772.)**4; a=math.sqrt(L/S); scale=(d*206264.806/a)**2
        mag=rec.get("nuv_mag_median") or rec.get("nuv_mag_limit")
        N=nlam(mag)*scale
        row.update(a_au=round(a,4),nuv_mag=mag,n_toa=N,ratio=N/THR,ratio_lo=N/(THR+THR_ERR),ratio_hi=N/(THR-THR_ERR),limit=rec["status"]=="upper-limit")
        if rec["status"]=="detected":
            row.update(ratio_bright=nlam(rec["nuv_mag_bright"])*scale/THR,ratio_faint=nlam(rec["nuv_mag_faint"])*scale/THR)
        print("%-20s %7.2f %9s %11.2e %s%8.2f"%(n,mag,"a=%.3f"%a,N,"<" if row["limit"] else " ",N/THR))
    else:
        print("%-20s %s"%(n,rec["status"]+(" (no stellar radius)" if not R else "")))
    planets.append(row)
json.dump({"threshold":THR,"threshold_err":THR_ERR,"lambda_eff_A":LAM,"hosts":out,"planets":planets},open(D+('galex_nuv_retry.json' if ONLY else 'galex_nuv.json'),'w'),indent=1)
