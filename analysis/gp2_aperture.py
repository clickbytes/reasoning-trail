import sys, glob, csv, math, warnings; warnings.filterwarnings("ignore")
import numpy as np
from astropy.io import fits
import os
W=os.path.expanduser('~/.cache/gphoton2/work')
ZP=20.08            # GALEX NUV AB zero point at 1 count/s (Morrissey et al. 2007), recalled from memory
for ecl in ('e06891','e06892'):
    img=glob.glob('%s/%s/%s-nd-ffull-b02-image-g.fits.gz'%(W,ecl,ecl))[0]
    row=list(csv.DictReader(open(glob.glob('%s/%s/*b02-movie-photom-12_8.csv'%(W,ecl))[0])))[0]
    x0,y0=float(row['x_center']),float(row['y_center']); expt=float(row['exptime']); tot=float(row['aperture_sum'])
    h=fits.open(img); 
    print(ecl,"HDUs:",[(i,x.name,x.data.shape if x.data is not None else None) for i,x in enumerate(h)])
    hd=h[0].header; scale=abs(hd.get('CDELT1',hd.get('CD1_1',-0.000416667)))*3600
    print("  pixel scale arcsec:",round(scale,3),"exptime of leg:",expt)
    cnt=np.array(h[1].data if len(h)>2 else h[0].data,float)    # count image
    yy,xx=np.indices(cnt.shape); r=np.hypot(xx-x0,yy-y0)*scale
    ap=r<=12.8; ann=(r>=40)&(r<=100)
    # robust annulus background: median of pixels is ~0 for sparse counts, so use the mean after masking bright pixels
    bg_pix=cnt[ann]; thr=np.percentile(bg_pix,99.9)
    bg_mean=float(bg_pix[bg_pix<=thr].mean())
    s_ap=float(cnt[ap].sum()); n_ap=int(ap.sum())
    print("  counts in 12.8\" aperture (image): %.1f ; pipeline aperture_sum %.1f"%(s_ap,tot))
    print("  annulus 40-100\" mean counts/pixel %.4f (clipped at 99.9 pct) ; expected background in aperture %.1f counts"%(bg_mean,bg_mean*n_ap))
    net=s_ap-bg_mean*n_ap; err=math.sqrt(max(s_ap,1)+ (bg_mean*n_ap))
    print("  net counts %.1f +- %.1f  => %.4f +- %.4f counts/s (exposure %.1f s)"%(net,err,net/expt,err/expt,expt))
    if net>0: print("  NUV AB = %.2f (aperture, uncorrected)"%(ZP-2.5*math.log10(net/expt)))
    print("  3-sigma limit: counts/s %.4f -> AB > %.2f"%(3*err/expt,ZP-2.5*math.log10(3*err/expt)))
