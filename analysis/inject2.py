import csv,json,math,warnings,sys
warnings.filterwarnings("ignore")
import numpy as np, lightkurve as lk
from scipy.ndimage import median_filter
import pathlib
D=str(pathlib.Path(__file__).resolve().parent.parent/'data'/'inputs')+'/'
ho={r['hostname']:r for r in csv.DictReader(open(D+'hosts500ly.csv'))}
sig=5.670374e-5; Rsun=6.957e10
def planck(l,T):
    h=6.626e-27;c=2.998e10;k=1.381e-16
    return 1/l**5/(math.exp(h*c/(l*k*T))-1)
def band(T,l1,l2):
    ls=np.linspace(l1,l2,400)*1e-7; tot=np.linspace(50,30000,6000)*1e-7
    return sum(planck(l,T) for l in ls)*(ls[1]-ls[0])/(sum(planck(l,T) for l in tot)*(tot[1]-tot[0]))
ratioU=band(9000,300,400)/band(9000,600,1000)
def davenport(t,t0,thalf,amp):
    x=(t-t0)/thalf; f=np.zeros_like(t)
    r=(x>-1)&(x<=0); f[r]=1+1.941*x[r]-0.175*x[r]**2-2.246*x[r]**3-1.125*x[r]**4
    d=x>0; f[d]=0.6890*np.exp(-1.600*x[d])+0.3030*np.exp(-0.2783*x[d])
    return amp*f
def detect(t,f):
    base=median_filter(f,size=181,mode='nearest'); res=f-base
    s=1.4826*np.median(np.abs(res-np.median(res)));hi=res>3*s;ev=[];i=0
    while i<len(f):
        if hi[i]:
            j=i
            while j<len(f) and hi[j]:j+=1
            if j-i>=3 and res[i:j].max()>4*s: ev.append((t[i],t[j-1]))
            i=j
        else:i+=1
    return ev
hosts=sys.argv[1:]
SHAPES=(2,15); LOGES=(30.5,31,31.5,32,32.5); NINJ=20
rng=np.random.default_rng(1)
res={}
for h in hosts:
    r=ho[h];Teff=float(r['st_teff']);R=float(r['st_rad'])
    Lt=4*math.pi*(R*Rsun)**2*sig*Teff**4*band(Teff,600,1000)
    sr=lk.search_lightcurve(r['tic_id'],author='SPOC',exptime=120)
    out={}
    for si in range(min(2,len(sr))):
        lc=sr[si].download(quality_bitmask='default').remove_nans().normalize()
        t=lc.time.value;f=lc.flux.value
        for tm in SHAPES:
            thalf=tm/1440.
            tt=np.linspace(-1,40,20000)*thalf; ed_unit=np.trapezoid(davenport(tt,0,thalf,1.0),tt)*86400
            curve={}
            for logE in LOGES:
                amp=10**logE/(ratioU*Lt)/ed_unit; hit=0
                for _ in range(NINJ):
                    t0=rng.uniform(t[200],t[-200]); ev=detect(t,f+davenport(t,t0,thalf,amp))
                    hit+=any(a-0.01<=t0<=b+0.05 or a-0.01<=t0+thalf<=b+0.05 for a,b in ev)
                curve[logE]=hit/NINJ
            out["s%d_t%d"%(si,tm)]=curve
            print(h,"sector#%d"%si,"t1/2=%dmin"%tm,{k:round(v,2) for k,v in curve.items()},flush=True)
    res[h]=out
json.dump(res,open(D+'inject2_out.json','w'))
