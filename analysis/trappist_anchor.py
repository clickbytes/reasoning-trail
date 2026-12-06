import sys, glob, json
import numpy as np
from astropy.io import fits
HC=1.98644586e-8; S0=1.361e6; THR=6.8e9
path=[p for p in glob.glob(sys.argv[1]+'/*trappist-1*') if '_const-res-sed' in p and 'adapt' not in p][0]
h=fits.open(path); d=h[1].data
w,w0,w1,fl,bf,inst=d['WAVELENGTH'],d['WAVELENGTH0'],d['WAVELENGTH1'],d['FLUX'],d['BOLOFLUX'],d['INSTRUMENT']; dw=w1-w0
leg={int(r['BITVALUE']):(str(r['TELESCOPE']).strip()+' '+str(r['INSTRUMENT']).strip()) for r in h[2].data}
m=(w>=2000)&(w<2800)
obs=np.array([any((int(c)&b) and leg[b].startswith('HST') for b in leg) for c in inst])
print("observed wavelength ranges in band:", [ (float(w[m&obs].min()),float(w[m&obs].max())) ] if (m&obs).any() else None)
phot=bf*w/HC*dw
tot=phot[m].sum(); fill=phot[m&~obs].sum(); print("share of the band's photon flux that is model fill: %.2f"%(fill/tot))
for lo,hi in ((1600,2250),(2000,2500),(2500,2800)):
    g=(w>=lo)&(w<hi); print("SED energy flux %d-%d A: %.2e erg/s/cm2"%(lo,hi,float((fl[g]*dw[g]).sum())))
K=float(sys.argv[2])
out={}
for name,S in (("TRAPPIST-1 d",1.11),("TRAPPIST-1 e",0.65),("TRAPPIST-1 f",0.37),("TRAPPIST-1 g",0.25)):
    base=S*S0*tot/800/THR; scaled=S*S0*((tot-fill)+K*fill)/800/THR
    out[name]={"model_fill":base,"swift_scaled":scaled}
    print("%s: model fill %.2f ; fill scaled by %.1f -> %.1f"%(name,base,K,scaled))
json.dump({"scale":K,"fill_share":float(fill/tot),"planets":out},open(sys.argv[3],'w'),indent=1)
