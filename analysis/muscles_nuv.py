"""Quiescent 200-280 nm photon flux at each planet from MUSCLES panchromatic SEDs (HST + models)."""
import sys, csv, json, math, glob, collections
import numpy as np
from astropy.io import fits
FITS_DIR, DATA = sys.argv[1], sys.argv[2]
HC = 1.98644586e-8            # erg Angstrom
S0 = 1.361e6                  # erg s-1 cm-2, solar constant
THR, ERR = 6.8e9, 3.6e9       # Rimmer et al. 2018 eq. 33
STARS = {"gj551": "Proxima Cen", "gj667c": "GJ 667 C", "l-98-59": "L 98-59", "trappist-1": "TRAPPIST-1"}
pl = list(csv.DictReader(open(DATA + '/planets500ly.csv')))
ho = {r['hostname']: r for r in csv.DictReader(open(DATA + '/hosts500ly.csv'))}
names = [l.strip() for l in open(DATA + '/hz31.txt') if l.strip()]
def f(x):
    try: return float(x)
    except: return None
out = {"threshold": THR, "threshold_err": ERR, "stars": [], "planets": []}
for key, host in STARS.items():
    path = [p for p in glob.glob(FITS_DIR + '/*_%s_*' % key) if '_const-res-sed' in p and 'adapt' not in p][0]
    h = fits.open(path); d = h[1].data
    w, w0, w1, fl, bf, inst = d['WAVELENGTH'], d['WAVELENGTH0'], d['WAVELENGTH1'], d['FLUX'], d['BOLOFLUX'], d['INSTRUMENT']
    dw = w1 - w0
    m = (w >= 2000) & (w < 2800)
    n_earth = float(np.sum(fl[m] * w[m] / HC * dw[m]) / 800.0)           # photons cm-2 s-1 A-1 at Earth
    n_per_bol = float(np.sum(bf[m] * w[m] / HC * dw[m]) / 800.0)        # same, per unit bolometric flux
    g = (w >= 1771) & (w < 2831)
    flam = float(np.sum(fl[g] * dw[g]) / np.sum(dw[g])); galex_ab = -2.5 * math.log10(flam * 2315.7 ** 2 / 2.99792458e18) - 48.6
    leg = {int(r['BITVALUE']): (str(r['TELESCOPE']).strip() + ' ' + str(r['INSTRUMENT']).strip() + ' ' + str(r['GRATING']).strip()).strip() for r in h[2].data}
    used = collections.Counter(int(x) for x in inst[m])
    parts = {}
    for code, n in used.items():
        label = " + ".join(v for b, v in leg.items() if code & b) or str(code)
        parts[label] = parts.get(label, 0) + n
    neg = float(np.mean(fl[m] < 0))
    rec = {"host": host, "file": path.split('/')[-1], "n_earth": n_earth, "galex_equiv_ab": round(galex_ab, 2),
           "band_sources": {k: round(v / m.sum(), 2) for k, v in parts.items()}, "negative_bins": round(neg, 2)}
    out["stars"].append(rec)
    print("%-12s N_Earth %.3e ; GALEX-band equivalent %.2f AB ; negative bins %.0f%% ; band from: %s" % (host, n_earth, galex_ab, neg * 100, rec["band_sources"]))
    for r in pl:
        if r['hostname'] != host or r['pl_name'] not in names: continue
        S = f(r['pl_insol']); n_toa = S * S0 * n_per_bol
        row = {"planet": r['pl_name'], "host": host, "s_earth": S, "n_toa": n_toa, "ratio": n_toa / THR,
               "ratio_lo": n_toa / (THR + ERR), "ratio_hi": n_toa / (THR - ERR)}
        hh = ho[host]; R, T, dpc = f(hh['st_rad']), f(hh['st_teff']), f(hh['sy_dist'])
        if R and T:
            a = math.sqrt(R ** 2 * (T / 5772.) ** 4 / S); row["ratio_geometric"] = n_earth * (dpc * 206264.806 / a) ** 2 / THR
        out["planets"].append(row)
        print("   %-14s S=%.2f  ratio %.3f (%.3f-%.3f)%s" % (r['pl_name'], S, row["ratio"], row["ratio_lo"], row["ratio_hi"],
              "  geometric check %.3f" % row["ratio_geometric"] if "ratio_geometric" in row else ""))
json.dump(out, open(DATA + '/muscles_nuv.json', 'w'), indent=1)
