import csv,sys,json,warnings,math
warnings.filterwarnings("ignore")
import numpy as np, lightkurve as lk
from scipy.ndimage import median_filter
import pathlib
D=str(pathlib.Path(__file__).resolve().parent.parent/'data'/'inputs')+'/'
pl={r['pl_name']:r for r in csv.DictReader(open(D+'planets500ly.csv'))}
ho={r['hostname']:r for r in csv.DictReader(open(D+'hosts500ly.csv'))}
names=[l.split('|')[0] for l in open(D+'hz31.txt').read().splitlines() if l]
hosts=sorted({pl[n]['hostname'] for n in names})
sig=5.670374e-5; Rsun=6.957e10; pc=3.0857e18
def planck(l,T):
    h=6.626e-27;c=2.998e10;k=1.381e-16
    return 1/l**5/(math.exp(h*c/(l*k*T))-1)
def band(T,l1,l2):
    ls=np.linspace(l1,l2,400)*1e-7; tot=np.linspace(50,30000,6000)*1e-7
    return sum(planck(l,T) for l in ls)*(ls[1]-ls[0])/(sum(planck(l,T) for l in tot)*(tot[1]-tot[0]))
out=[]
for h in hosts:
    r=ho[h]; tic=r['tic_id']
    try:
        Teff=float(r['st_teff']); R=float(r['st_rad']); d=float(r['sy_dist'])
    except: print(h,'missing stellar params'); continue
    Lbol=4*math.pi*(R*Rsun)**2*sig*Teff**4
    Ltess=Lbol*band(Teff,600,1000)
    ratioU=band(9000,300,400)/band(9000,600,1000)   # flare blackbody 9000K: U-band energy per TESS-band energy
    try:
        sr=lk.search_lightcurve(tic,author='SPOC',exptime=120)
        n=min(len(sr),6)
        if n==0: print(h,'no SPOC 2min'); out.append(dict(host=h,tic=tic,sectors=0)); continue
        lcc=sr[:n].download_all(quality_bitmask='default')
    except Exception as e:
        print(h,'ERR',str(e)[:80]); out.append(dict(host=h,tic=tic,sectors=0,err=str(e)[:80])); continue
    days=0; EU=[]
    for lc in lcc:
        lc=lc.remove_nans().normalize()
        t=lc.time.value; f=lc.flux.value
        if len(f)<500: continue
        base=median_filter(f,size=181,mode='nearest')   # ~6 h at 2 min
        res=f-base; s=1.4826*np.median(np.abs(res-np.median(res)))
        if s<=0: continue
        days+=t[-1]-t[0]
        hi=res>3*s; i=0
        while i<len(f):
            if hi[i]:
                j=i
                while j<len(f) and hi[j]: j+=1
                if j-i>=3 and res[i:j].max()>4*s:
                    ed=np.trapezoid(res[i:j]/base[i:j],t[i:j]*86400)
                    EU.append(float(ed*Ltess*ratioU))
                i=j
            else: i+=1
    out.append(dict(host=h,tic=tic,sectors=len(lcc),days=round(days,1),n_flares=len(EU),Teff=Teff,Ltess=Ltess,EU=EU,
                    maxE=max(EU) if EU else 0))
    print(h,tic,'sect',len(lcc),'days',round(days,1),'flares',len(EU),'maxE_U %.2e'%(max(EU) if EU else 0),flush=True)
json.dump(out,open(D+'flares_out.json','w'))
