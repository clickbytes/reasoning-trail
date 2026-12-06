"""NUV flare search in gPhoton2 forced-photometry light curves (20 s frames), with per-leg annulus background."""
import sys, glob, csv, math, json, warnings; warnings.filterwarnings("ignore")
import numpy as np
from astropy.io import fits
import os
W=os.path.expanduser('~/.cache/gphoton2/work'); ZP=20.08; PIX=1.5
def leg_background(imgpath,x0,y0):
    h=fits.open(imgpath); cnt=np.array(h[1].data,float); expt_img=None
    yy,xx=np.indices(cnt.shape); r=np.hypot(xx-x0,yy-y0)*PIX
    ap=r<=12.8; ann=(r>=40)&(r<=100); pix=cnt[ann]
    pix=pix[pix<=np.percentile(pix,99.9)]
    return float(pix.mean()), int(ap.sum())
def run(host,eclipses):
    out=[]; legs=0; exp_tot=0.0; frames=[]
    for ecl in eclipses:
        e='e%05d'%ecl
        for f in sorted(glob.glob('%s/%s/%s-nd-f0020-b*-movie-photom-12_8.csv'%(W,e,e))):
            leg=f.split('-b')[-1].split('-')[0]
            r=list(csv.DictReader(open(f)))
            if not r or not r[0]['aperture_sum_0'] and not r[0]['aperture_sum']: continue
            r=r[0]
            img='%s/%s/%s-nd-ffull-b%s-image-g.fits.gz'%(W,e,e,leg)
            try:
                hh=fits.open(img); ny,nx=hh[1].data.shape; xc,yc=float(r['x_center']),float(r['y_center'])
                cov=np.array(hh[4].data,float) if len(hh)>4 else None
                inside=(30<=xc<=nx-30) and (30<=yc<=ny-30)                      # aperture fully on the image
                covered=(cov is None) or (cov[int(yc)-3:int(yc)+4,int(xc)-3:int(xc)+4].mean()>0) if inside else False
                if not (inside and covered):
                    print("  skipped %s leg %s: source off the usable detector area (x=%.0f, y=%.0f)"%(e,leg,xc,yc)); continue
                bg,npix=leg_background(img,xc,yc)
            except Exception as ex: continue
            n=0
            while 'aperture_sum_%d'%n in r: n+=1
            legs+=1
            for i in range(n):
                s=r['aperture_sum_%d'%i]; ex=float(r['expt_%d'%i] or 0)
                if not s or ex<8: continue
                raw=float(s); net=raw-bg*npix*(ex/max(float(r['exptime'] or ex),1e-9))*0   # background below is per-frame
                frames.append(dict(eclipse=ecl,leg=leg,t0=float(r['t0_%d'%i]),expt=ex,raw=raw,
                                   bg_counts=bg*npix*ex/ (float(r['exptime']) if float(r['exptime'])>0 else ex) *0 + None if False else None,
                                   artifact=int(r['artifact_flag_%d'%i] or 0)))
            # per-frame background: image mean counts/pixel is for the whole leg exposure -> scale to the frame
            legexp=float(r['exptime']) or 1.0
            for fr in frames:
                if fr['eclipse']==ecl and fr['leg']==leg and fr['bg_counts'] is None:
                    fr['bg_counts']=bg*npix*fr['expt']/legexp
            exp_tot+=sum(fr['expt'] for fr in frames if fr['eclipse']==ecl and fr['leg']==leg)
    rows=[]
    for fr in frames:
        net=fr['raw']-fr['bg_counts']; sig=math.sqrt(max(fr['raw'],1.0))
        rows.append(dict(fr,net=net,sig=sig,rate=net/fr['expt'],z=net/sig))
    return rows,legs,exp_tot
if __name__=="__main__":
    host=sys.argv[1]; eclipses=[int(x) for x in sys.argv[2:]]
    rows,legs,exp_tot=run(host,eclipses)
    if not rows: print(host,"no usable frames"); sys.exit()
    net=sum(r['net'] for r in rows); expt=sum(r['expt'] for r in rows); err=math.sqrt(sum(r['raw'] for r in rows))
    rate=net/expt; mag=ZP-2.5*math.log10(rate) if rate>0 else float('nan')
    print("%s: %d legs, %d frames, %.0f s ; net %.1f +- %.1f counts => %.4f cps (NUV AB %.2f, uncorrected)"%(host,legs,len(rows),expt,net,err,rate,mag))
    rates=np.array([r['rate'] for r in rows]); med=float(np.median(rates)); mad=float(1.4826*np.median(np.abs(rates-med)))
    zs=np.array([r['z'] for r in rows]); 
    print("  frame rate median %.3f cps, robust scatter %.3f; Poisson expectation per 20 s frame ~ %.3f"%(med,mad,float(np.median([math.sqrt(max(r['raw'],1))/r['expt'] for r in rows]))))
    # flares: frame brighter than median by > 4 sigma (Poisson), neighbours allowed
    fl=[r for r in rows if (r['rate']-med)/ (math.sqrt(max(r['raw'],1))/r['expt']) > 4.0 and r['artifact']==0]
    print("  frames > 4 sigma above the median: %d of %d ; peak ratio to median: %s"%(len(fl),len(rows),"%.1fx"%max(r['rate']/med for r in fl) if fl and med>0 else "n/a"))
    for r in sorted(fl,key=lambda r:-r['rate'])[:6]: print("     eclipse %d leg %s t0 %.0f : %.2f cps = %.1fx median (z %.1f)"%(r['eclipse'],r['leg'],r['t0'],r['rate'],r['rate']/med if med>0 else float('nan'),(r['rate']-med)/(math.sqrt(max(r['raw'],1))/r['expt'])))
    json.dump({"host":host,"legs":legs,"frames":len(rows),"exposure_s":expt,"net_counts":net,"net_err":err,"rate_cps":rate,"nuv_ab":mag,
               "median_rate":med,"flare_frames":len(fl),"rows":rows},open(os.environ.get('TRAIL_DATA','data/inputs')+'/gp2_%s.json'%host.replace(' ','_'),'w'),default=float)
