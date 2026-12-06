"""Quiescent 200-280 nm photon flux of GJ 1061 from raw HST STIS G230L x1d spectra."""
import sys, glob, json, csv, math
import numpy as np
from astropy.io import fits
D=sys.argv[1]; HC=1.98644586e-8; THR,ERR=6.8e9,3.6e9
files=sorted(glob.glob(D+'/**/*_x1d.fits',recursive=True))
res=[]
for f in files:
    h=fits.open(f); hd=h[0].header
    if 'G230L' not in str(hd.get('OPT_ELEM','')): continue
    d=h[1].data
    for row in d:
        w=np.array(row['WAVELENGTH'],float); fl=np.array(row['FLUX'],float); er=np.array(row['ERROR'],float); dq=np.array(row['DQ'])
        m=(w>=2000)&(w<2800)
        if not m.any(): continue
        dw=np.gradient(w)
        n=float(np.sum(fl[m]*w[m]/HC*dw[m])/800.0)
        sn=float(np.sum(fl[m]*dw[m])/np.sqrt(np.sum((er[m]*dw[m])**2)))
        res.append({"file":f.split('/')[-1],"date":str(hd.get('TDATEOBS')),"exptime":float(hd.get('TEXPTIME',0)),"n_earth":n,"band_sn":sn,
                    "frac_positive":float(np.mean(fl[m]>0)),"wmin":float(w[m].min()),"wmax":float(w[m].max())})
        print("%s %s exp %.0f s : N_Earth %.3e photons/cm2/s/A  band S/N %.1f  positive bins %.0f%%"%(f.split('/')[-1],hd.get('TDATEOBS'),hd.get('TEXPTIME',0),n,sn,100*np.mean(fl[m]>0)))
json.dump(res,open(sys.argv[2],'w'),indent=1)
