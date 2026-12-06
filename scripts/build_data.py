#!/usr/bin/env python3
"""Build src/data/data.js from data/inputs. Every number on the page comes from here.

    python scripts/build_data.py           # write src/data/data.js
    python scripts/build_data.py --check   # fail if the file is out of date
"""
import csv
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
IN = ROOT / "data" / "inputs"
OUT = ROOT / "src" / "data" / "data.js"

THRESHOLD = 8e27          # erg/s, Rimmer et al. 2018, eq. 38 (nu in 1/s): a planet at one fixed distance
# Guenther et al. 2020 (arXiv:1901.00443, eq. 10, read in full; Rimmer is a co-author) rescale it for a planet
# kept at one Earth flux:  nu >= 25.5 / day * (1e34 erg / E_U) * (R/Rsun)^2 * (T/Tsun)^4.
# As a power: 25.5e34 erg / 86400 s per unit of stellar luminosity. A planet at insolation S receives S times
# the fluence, so its threshold is divided by S (plain geometry, not from the paper).
THRESHOLD_PER_LSUN = 25.5e34 / 86400
TSUN = 5772.0
TAU_S = 4.3e6             # reagent lifetime that eq. 38 implies, from eqs. 35-36
LY_PER_PC = 3.2616
RADIUS_PC = 153.3         # 500 light-years
SIGMA_SB, RSUN, = 5.670374e-5, 6.957e10
# Kiman et al. 2021 (arXiv:2104.01232, read in full): L_Halpha/L_bol ~ t^alpha2 for ages > T0;
# alpha2 = -0.88 (+0.20, -0.25). The authors advise against using it beyond T0 (under 10 old stars).
KIMAN_T0_GYR, KIMAN_ALPHA2, KIMAN_A2_HI, KIMAN_A2_LO = 0.776, -0.88, -0.68, -1.13
# Davenport et al. 2019 (arXiv:1901.00890, read in full), eq. 3 and Table 1:
# log nu = a log E + b,  a = a1 log t + a2 m + a3,  b = b1 log t + b2 m + b3  (t in Myr, m in Msun, nu per day).
# Calibrated on young Kepler flare stars; the authors say it over-predicts old stars.
DAV = dict(a1=-0.07, a2=0.79, a3=-1.06, b1=2.01, b2=-25.15, b3=33.99)
DAV_LOGE = 34.0            # flare energy at which the Rimmer criterion is evaluated
PROXIMA_MASS, PROXIMA_AGE_MYR = 0.12, 4850   # literature values recalled, used only for the model cross-check
# Medina et al. 2022 (arXiv:2205.02331, read in full): 219 single stars of 0.1-0.3 Msun within 15 pc.
# ln R31.5 = -1.32 +- 0.06 for the saturated regime (NATURAL log; flares per day at or above 3.16e31 erg in the
# TESS band), intrinsic scatter 0.79; flare-frequency exponent 1.984; stars leave saturation at 2.4 +- 0.3 Gyr.
MED_LN_R, MED_SCATTER, MED_ALPHA, MED_E0, MED_T_SAT_GYR = -1.32, 0.79, 1.984, 3.16e31, 2.4
SAT_EMIN, SAT_EMAX = 1e30, 1e34      # TESS-band energy range summed for the saturated total power (a choice)
FLARE_T = 9000.0                     # K, flare blackbody used to convert between bands, as in analysis/flares.py


def band(temp, lo_nm, hi_nm, n=400):
    """Relative blackbody energy between two wavelengths (trapezoid-free sum, as in analysis/flares.py)."""
    h, c, k = 6.626e-27, 2.998e10, 1.381e-16
    step = (hi_nm - lo_nm) / (n - 1)
    tot = 0.0
    for i in range(n):
        lam = (lo_nm + i * step) * 1e-7
        tot += 1 / lam ** 5 / (math.exp(h * c / (lam * k * temp)) - 1)
    return tot * step * 1e-7


U_PER_TESS = band(FLARE_T, 300, 400) / band(FLARE_T, 600, 1000)
KP_PER_TESS = band(FLARE_T, 420, 900) / band(FLARE_T, 600, 1000)


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


def census():
    r = [x for x in rows(IN / "census.csv") if x["class_id"] and not x["duplicate_of"]]
    matrix = {}
    for x in r:
        matrix.setdefault(x["relation_to_life"], {}).setdefault(x["c14_status"], 0)
        matrix[x["relation_to_life"]][x["c14_status"]] += 1
    c14 = {}
    for x in r:
        c14[x["c14_status"]] = c14.get(x["c14_status"], 0) + 1
    return {
        "classes": len(r),
        "structures": sum(1 for x in r if x["is_structure"] == "yes"),
        "c14_measured": c14.get("measured", 0),
        "c14_unmeasured": c14.get("unmeasured", 0),
        "c14_by_status": c14,
        "matrix": matrix,
    }


def galex():
    out = {}
    for line in open(IN / "galex_coverage.txt"):
        m = re.match(r"(.+?)\s+GALEX obs\s+(\d+)\s+NUV obs\s+(\d+)\s+NUV exp\s+(\d+) s", line)
        if m:
            out[m.group(1).strip()] = int(m.group(4))
    return out


R_SAT = math.exp(MED_LN_R)                                    # flares per day above MED_E0, TESS band
SAT_NU34 = R_SAT * (1e34 / (U_PER_TESS * MED_E0)) ** (-(MED_ALPHA - 1))      # per day above E_U = 1e34 erg
_k = 2 - MED_ALPHA
SAT_POWER = (R_SAT * (MED_ALPHA - 1) * MED_E0 ** (MED_ALPHA - 1) * (SAT_EMAX ** _k - SAT_EMIN ** _k) / _k
             * U_PER_TESS / 86400)                            # erg/s in the U band, all flares in the range


def solar_systems():
    """Solar-type hosts within 500 ly with only cold giants known (thresholds are this project's own)."""
    byhost = {}
    for r in rows(IN / "planets500ly.csv"):
        byhost.setdefault(r["hostname"], []).append(r)
    out = []
    for h, ps in byhost.items():
        teff, d = num(ps[0]["st_teff"]), num(ps[0]["sy_dist"])
        if not teff or not 5600 <= teff <= 5950 or d is None or d >= RADIUS_PC:
            continue
        giants = [q for q in ps if (num(q["pl_bmasse"]) or 0) >= 95 and (num(q["pl_orbper"]) or 0) >= 2000]
        inner = [q for q in ps if (num(q["pl_orbper"]) or 1e9) < 2000]
        if giants and not inner:
            out.append({"host": h, "dist_ly": round(d * LY_PER_PC, 1), "teff": teff, "age_gyr": num(ps[0]["st_age"]),
                        "giants": [{"name": q["pl_name"], "mjup": round(num(q["pl_bmasse"]) / 317.8, 2),
                                    "period_d": round(num(q["pl_orbper"]))} for q in giants]})
    return sorted(out, key=lambda x: x["dist_ly"])


def main():
    hosts_csv = {x["hostname"]: x for x in rows(IN / "hosts500ly.csv")}
    flares = {x["host"]: x for x in json.load(open(IN / "flares_out.json"))}
    inject = json.load(open(IN / "inject_out.json"))
    inject_ext = json.load(open(IN / "inject2_out.json"))   # 2 sectors x flare t1/2 of 2 and 15 min
    gal = galex()
    shore = json.load(open(IN / "shoreline.json"))       # mass/radius provenance and insolation / v_esc^4
    shore_p = {x["planet"]: x for x in shore["planets"]}
    atm = json.load(open(IN / "atmospheres.json"))["planets"]
    iso = json.load(open(IN / "carbon_isotopes.json"))     # analysis/isotope_scan.py
    bal = json.load(open(IN / "balance_params.json"))      # analysis/balance_inventory.py over the four inventories
    bmod = json.load(open(IN / "balance_model.json"))      # analysis/balance_model.py
    bcls = json.load(open(IN / "beta_classification.json"))["items"]
    bpt = bal["by_term_provenance"]
    jpath = IN / "jwst_coverage.json"
    jwst = json.load(open(jpath)) if jpath.exists() else {}
    nuv = json.load(open(IN / "galex_nuv.json"))          # GALEX catalogue NUV, Gaia-propagated positions
    nuv_planets = {x["planet"]: x for x in nuv["planets"]}
    nuv_hosts = [x["status"] for x in nuv["hosts"]]
    overrides = nuv["notes"]["distance_overrides"]       # archive distance wrong; Gaia DR3 parallax used
    musc = json.load(open(IN / "muscles_nuv.json"))       # HST-based SEDs, exact 200-280 nm band
    musc_planets = {x["planet"]: x for x in musc["planets"]}
    musc_stars = {x["host"]: x for x in musc["stars"]}
    anchor = json.load(open(IN / "trappist_anchor.json"))   # TRAPPIST-1 model fill scaled to the Swift measurement

    def host_info(h):
        x = hosts_csv.get(h, {})
        f = flares.get(h, {})
        days = f.get("days")
        power = (sum(f.get("EU", [])) / (days * 86400)) if days else None
        rad, teff = num(x.get("st_rad")), num(x.get("st_teff"))
        lum = rad ** 2 * (teff / TSUN) ** 4 if rad and teff else None
        ratio = (power / (THRESHOLD_PER_LSUN * lum)) if power is not None and lum else None   # planet at 1 Earth flux
        ratio_fixed = (power / THRESHOLD) if power is not None else None                      # superseded form
        e50 = None
        if h in inject:
            for k in sorted(inject[h], key=float):
                if inject[h][k] >= 0.5:
                    e50 = float(k)
                    break
        return {
            "host": h,
            "teff": num(x.get("st_teff")),
            "age_gyr": num(x.get("st_age")),
            "prot_d": num(x.get("st_rotp")),
            "tess_days": days,
            "flares": f.get("n_flares"),
            "lum_sun": lum,
            "power_u": power,
            "power_ratio": ratio,
            "power_ratio_fixed": ratio_fixed,
            "e50_log": e50,
            "galex_s": gal.get(h),
        }

    planets = []
    for r in rows(IN / "planets500ly.csv"):
        ins, rad, m, d = num(r["pl_insol"]), num(r["pl_rade"]), num(r["pl_bmasse"]), num(r["sy_dist"])
        if d is None or d >= RADIUS_PC:
            continue
        rocky = (rad is not None and rad <= 1.8) or (rad is None and m is not None and m <= 6)
        if not (rocky and ins is not None and 0.25 <= ins <= 1.6):
            continue
        p = {"name": r["pl_name"], "dist_ly": round(d * LY_PER_PC, 1), "r_earth": rad,
             "m_earth": m, "s_earth": ins}
        sp = shore_p[r["pl_name"]]
        p.update(mass_kind=sp["mass_kind"], radius_kind=sp["radius_kind"], transit=sp["transit"],
                 controversial=sp["controversial"], density=sp["density"], shore_metric=sp["metric"])
        jw = jwst.get(r["hostname"])
        # JWST time series on the host say nothing about a planet that does not transit, and even for a
        # transiting planet they may target a sibling: host-level coverage is not planet-level coverage.
        if jw is None:
            p["jwst"] = None
        elif jw.get("n_tso") and not sp["transit"]:
            p["jwst"] = "host-only"
        elif jw.get("n_tso"):
            p["jwst"] = "host-tso-public" if jw.get("public_tso") else "host-tso-exclusive"
        else:
            p["jwst"] = "other" if jw.get("n_obs") else "none"
        a = atm.get(r["pl_name"])
        p.update(atm_kind=a["kind"] if a else None, atm_text=a["text"] if a else None, atm_source=a["source"] if a else None)
        if r["hostname"] in overrides:
            p["dist_archive_ly"] = p["dist_ly"]
            p["dist_ly"] = round(1000 / overrides[r["hostname"]]["gaia_plx_mas"] * LY_PER_PC, 1)
        p.update(host_info(r["hostname"]))
        p["flare_ratio"] = p["power_ratio"] * ins if p["power_ratio"] is not None else None
        p["boost"] = (1 / p["flare_ratio"]) if p["flare_ratio"] else None
        # ceiling while the star was in the saturated flaring regime (Medina et al. 2022)
        if p["lum_sun"]:
            p["sat_ratio_total"] = SAT_POWER / (THRESHOLD_PER_LSUN * p["lum_sun"] / ins)
            p["sat_ratio_cross"] = SAT_NU34 / (25.5 * p["lum_sun"] / ins)
        else:
            p["sat_ratio_total"] = p["sat_ratio_cross"] = None
        n = nuv_planets.get(r["pl_name"], {})
        p.update(nuv_status=n.get("status"), nuv_ratio=n.get("ratio"), nuv_limit=n.get("limit"),
                 nuv_ratio_lo=n.get("ratio_lo"), nuv_ratio_hi=n.get("ratio_hi"))
        ms = musc_planets.get(r["pl_name"])
        if ms:
            p.update(musc_ratio=ms["ratio"], musc_ratio_lo=ms["ratio_lo"], musc_ratio_hi=ms["ratio_hi"],
                     musc_observed=musc_stars[ms["host"]]["observed_frac"])
        # best available quiescent value: spectrum, else catalogue detection, else catalogue limit
        if ms:
            p.update(best_ratio=ms["ratio"], best_lo=ms["ratio_lo"], best_hi=ms["ratio_hi"], best_kind="spectrum")
        elif p["nuv_status"] == "detected":
            p.update(best_ratio=p["nuv_ratio"], best_lo=p["nuv_ratio_lo"], best_hi=p["nuv_ratio_hi"], best_kind="catalogue")
        elif p["nuv_status"] == "upper-limit":
            p.update(best_ratio=p["nuv_ratio"], best_lo=None, best_hi=None, best_kind="limit")
        else:
            p.update(best_ratio=None, best_lo=None, best_hi=None, best_kind=None)
        planets.append(p)
    planets.sort(key=lambda p: p["dist_ly"])

    measured = [h for h, f in flares.items() if f.get("days")]
    host_rows = sorted((host_info(h) for h in measured),
                       key=lambda x: -(x["power_ratio"] or 0))
    with_fl = [x for x in host_rows if x["flares"]]
    byname = {x["host"]: x for x in host_rows}
    fl_planets = [q for q in planets if q["flare_ratio"]]
    best = max(fl_planets, key=lambda q: q["flare_ratio"])          # planet nearest the flare threshold
    pname = {q["name"]: q for q in planets}
    prox_b = pname["Proxima Cen b"]
    tr_best = max((q for q in fl_planets if q["host"] == "TRAPPIST-1"), key=lambda q: q["flare_ratio"])
    old_best = max(host_rows, key=lambda x: x["power_ratio_fixed"] or 0)

    def first_half(curve):
        for k in sorted(curve, key=float):
            if curve[k] >= 0.5:
                return float(k)
        return None

    ext_rows, spreads, unrecovered = [], [], 0
    for h, variants in inject_ext.items():
        vals = [first_half(inject[h])] + [first_half(c) for c in variants.values()]
        unrecovered += sum(1 for v in vals if v is None)
        got = [v for v in vals if v is not None]
        ext_rows.append({"host": h, "variants": len(vals), "e50_min": min(got), "e50_max": max(got)})
        spreads.append(max(got) - min(got))
    disks = json.load(open(IN / "disks.json"))          # Gaia DR3 parallaxes of named disk hosts
    d_ok = [x for x in disks if x["status"] == "ok"]
    d_in = sorted((x for x in d_ok if x["dist_ly"] <= 500), key=lambda x: x["dist_ly"])
    nuv_det = [p for p in planets if p["nuv_status"] == "detected" and p["nuv_ratio"] is not None]
    nuv_lim = [p for p in planets if p["nuv_status"] == "upper-limit" and p["nuv_ratio"] is not None]
    nuv_best = max(nuv_det, key=lambda p: p["nuv_ratio"])
    nuv_prox = [p for p in nuv_det if p["name"] == "Proxima Cen b"][0]
    dav_k = -(DAV["a1"] * DAV_LOGE + DAV["b1"])          # nu ~ t^-k at that energy, independent of mass
    dav_rate = lambda loge, t, m: 10 ** ((DAV["a1"] * math.log10(t) + DAV["a2"] * m + DAV["a3"]) * loge
                                         + DAV["b1"] * math.log10(t) + DAV["b2"] * m + DAV["b3"])
    prox = flares["Proxima Cen"]
    prox_n31 = sum(1 for e in prox["EU"] if e >= 1e31)      # direct count, not a power-law extrapolation
    prox_obs = prox_n31 / prox["days"]
    prox_model = dav_rate(math.log10(1e31 / 0.65), PROXIMA_AGE_MYR, PROXIMA_MASS)   # E_U = 0.65 E_Kp
    prox_over = prox_model / prox_obs
    prox_young = lambda t_myr: (PROXIMA_AGE_MYR / t_myr) ** dav_k
    matched = [m for h in nuv["hosts"] for m in h.get("matches", [])]
    prox_n315 = sum(1 for e in prox["EU"] if e >= U_PER_TESS * MED_E0)
    prox_r315 = prox_n315 / prox["days"]
    dav_young = dav_rate(math.log10(KP_PER_TESS * MED_E0), 1000, 0.15)       # model, 1 Gyr, 0.15 Msun
    hip = json.load(open(IN / "hip11915.json"))            # Gaia DR3 + GALEX catalogue, measured here
    solar = solar_systems()
    jup_like = [x for x in solar if any(0.3 <= g["mjup"] <= 3 and 3000 <= g["period_d"] <= 6000 for g in x["giants"])]
    # planets without NUV data: estimate by analogy with the measured hosts of the same class (Teff <= 3450 K)
    analog_by_host = {}
    for q in planets:                                       # one value per measured cool host, at Earth insolation
        if not (q["teff"] and q["teff"] <= 3450) or q["best_kind"] not in ("spectrum", "catalogue"):
            continue
        if q["best_kind"] == "spectrum" and q["musc_observed"] < 0.5:
            continue                                        # mostly model or proxy: not used as an analogue
        analog_by_host[q["host"]] = q["best_ratio"] / q["s_earth"]
    analog = list(analog_by_host.values())
    analog_ex = [v for k, v in analog_by_host.items() if k != "GJ 1061"]       # what was known before the GJ 1061 spectra
    a_lo, a_hi = min(analog), max(analog)
    for q in planets:
        if q["best_ratio"] is None:
            q["nuv_analog_lo"], q["nuv_analog_hi"] = q["s_earth"] * a_lo, q["s_earth"] * a_hi
    measured = [q for q in planets if q["best_kind"] in ("spectrum", "catalogue")]
    above = sorted((q for q in measured if q["best_ratio"] >= 1), key=lambda q: -q["best_ratio"])
    spec = [q for q in planets if q["best_kind"] == "spectrum"]
    est = [q for q in planets if q.get("nuv_analog_hi") is not None]
    est_top = max(est, key=lambda q: q["nuv_analog_hi"])
    regions = json.load(open(IN / "pp7_regions.json"))["regions"]
    reg = {x["region"]: x for x in regions}
    uvot = json.load(open(IN / "proxima_uvot.json"))["rows"]
    def spread(key):
        mags = sorted(x[key] for x in uvot if x.get(key) is not None and x[key] < 21)   # drop one spurious faint row
        med = mags[len(mags) // 2]
        flux = [10 ** (-0.4 * (m - med)) for m in mags]
        return len(mags), sum(flux) / len(flux), max(flux), sum(1 for v in flux if v > 2)
    w1, w2 = spread("uvw1_ab_mag"), spread("uvw2_ab_mag")
    visit_spread = max(10 ** (0.4 * (h["nuv_mag_faint"] - h["nuv_mag_bright"])) for h in nuv["hosts"] if h["status"] == "detected")
    gp2 = json.load(open(IN / "gp2_nuv.json"))             # gPhoton2 photon-level photometry, run here
    zp = gp2["zero_point_ab"]
    gh = []
    for x in gp2["hosts"]:
        rates = sorted(r["rate"] for r in x["rows"])
        med = rates[len(rates) // 2]
        scat = 1.4826 * sorted(abs(r - med) for r in rates)[len(rates) // 2]
        poisson = sorted(math.sqrt(max(r["raw"], 1)) / r["expt"] for r in x["rows"])[len(rates) // 2]
        gh.append({**{k: x[k] for k in ("host", "legs", "frames", "exposure_s", "flare_frames")},
                   "scatter_over_poisson": scat / poisson})
    tl = gp2["trappist1"]["legs"]
    tr_net = sum(l["net"] for l in tl)
    tr_err = math.sqrt(sum(l["err"] ** 2 for l in tl))
    tr_exp = sum(l["exposure_s"] for l in tl)
    tr_lim_ab = zp - 2.5 * math.log10(3 * tr_err / tr_exp)
    tr_model_ab = musc_stars["TRAPPIST-1"]["galex_equiv_ab"]
    tr_f = anchor["fill_share"]
    tr_swift_ab = tr_model_ab - 2.5 * math.log10((1 - tr_f) + anchor["scale"] * tr_f)
    gv = list(gal.values())
    tr_age = byname["TRAPPIST-1"]["age_gyr"]
    decline = lambda a: (tr_age / KIMAN_T0_GYR) ** (-a)
    data = {
        "meta": {
            "threshold_erg_s": THRESHOLD,
            "tau_days": round(TAU_S / 86400, 1),
            "nuv_threshold": nuv["threshold"],
            "nuv_threshold_err": nuv["threshold_err"],
            "radius_ly": 500,
            "sources": [
                "NASA Exoplanet Archive (pscomppars), query of 2026-12-06",
                "TESS SPOC 2-min light curves via MAST; flare detector in this repo's notes",
                "Rimmer et al. 2018, Science Advances (full text read)",
                "Guenther et al. 2020, AJ (equation 10 and discussion read)",
                "Davenport et al. 2019 (full text read)",
                "Medina et al. 2022 (full text read)",
                "Manara et al. 2023, PPVII chapter 15, Table 1",
                "Swift UVOT source catalogue at HEASARC",
                "Morrissey et al. 2007, GALEX calibration (zero point and survey depth read)",
                "Zahnle and Catling 2017, cosmic shoreline (abstract and figure 1 read)",
                "JWST observations via MAST, queried 2026-12-06",
                "Jaiswal et al., GALEX NUV M-dwarf flares (discussion and Table 3 read)",
                "half-life-3 census.csv (copy, CC-BY-4.0)",
                "GALEX source catalogue via MAST; Gaia DR3 via the ESA archive",
                "Kiman et al. 2021 (full text read)",
            ],
        },
        "census": census(),
        "planets": planets,
        "hosts": host_rows,
        "disks": disks,
        "solar_systems": solar,
        "disk_regions": regions,
        "injection": inject,
        "injection_ext": ext_rows,
        "galex": {"min_s": min(gv), "max_s": max(gv), "hosts_covered": len(gv)},
        "summary": {
            "planets": len(planets),
            "teff_max": max(p["teff"] for p in planets if p["teff"]),
            "hosts_measured": len(host_rows),
            "hosts_with_flares": len(with_fl),
            "hosts_zero": len(host_rows) - len(with_fl),
            "best_ratio_pct": round(best["flare_ratio"] * 100, 1),
            "best_planet": best["name"],
            "best_host": best["host"],
            "best_flares": best["flares"],
            "proxima_pct": round(prox_b["flare_ratio"] * 100, 1),
            "max_ratio": best["flare_ratio"],
            "proxima_boost": round(prox_b["boost"]),
            "trappist_best_planet": tr_best["name"],
            "trappist_boost": round(tr_best["boost"]),
            "old_best_pct": round(old_best["power_ratio_fixed"] * 100, 1),
            "planets_flare_assessed": sum(1 for q in planets if q["flare_ratio"] is not None),
            "proxima_flares": byname["Proxima Cen"]["flares"],
            "trappist_age_gyr": tr_age,
            "trappist_decline": round(decline(KIMAN_ALPHA2), 1),
            "trappist_decline_lo": round(decline(KIMAN_A2_HI), 1),
            "trappist_decline_hi": round(decline(KIMAN_A2_LO), 1),
            "kiman_t0_myr": round(KIMAN_T0_GYR * 1000),
            "planets_with_flare_data": sum(1 for p in planets if p["power_ratio"] is not None),
            "disks_checked": len(disks),
            "disks_with_distance": len(d_ok),
            "disks_inside": len(d_in),
            "disks_nearest": d_in[0]["name"],
            "disks_nearest_ly": d_in[0]["dist_ly"],
            "dist_corrected": len(overrides),
            "bal_total": bal["parameters_total"],
            "bal_measured": bal["provenance_total"].get("measured", 0),
            "bal_assumed": bal["provenance_total"].get("assumed", 0),
            "bal_literature": bal["provenance_total"].get("literature", 0),
            "bal_fitted": bal["provenance_total"].get("fitted", 0),
            "bal_measured_pct": round(100 * bal["provenance_total"].get("measured", 0) / bal["parameters_total"], 1),
            "bal_numbers": bal["measured_numbers_total"],
            "bal_ident": bal["identifiability_statements"],
            "bal_beta": bal["by_term"]["beta"],
            "bal_beta_measured": bpt["beta"].get("measured", 0),
            "bal_beta_natural": sum(1 for c in bcls if "lab" not in c["where"] and "lineage" not in c["where"]),
            "bal_beta_lab": sum(1 for c in bcls if "lab" in c["where"]),
            "bal_beta_lineage": sum(1 for c in bcls if "lineage" in c["where"]),
            "bal_lambda": bal["by_term"]["lambda"],
            "bal_lambda_measured": bpt["lambda"].get("measured", 0) + bpt["lambda"].get("fitted", 0),
            "bal_trail_beta": bal["by_repo_term"]["reasoning-trail"]["beta"],
            "bal_trail_total": sum(bal["by_repo_term"]["reasoning-trail"].values()),
            "bal_repos": len(bal["by_repo"]),
            "bm_K": bmod["K"], "bm_A": bmod["A"], "bm_M": bmod["M"],
            "bm_l1": bmod["level1"]["total"], "bm_l1_beta": bmod["level1"]["beta"],
            "bm_l2": bmod["level2"]["total"], "bm_l3": bmod["level3"]["total"], "bm_decisive": bmod["level3"]["decisive"],
            "bm_cover_pct": round(100 * bal["provenance_total"].get("measured", 0) / bmod["level1"]["total"], 1),
            "bm_gap_nuc_lo": bmod["copy_gap_orders"]["nucleotides 0.48 uM"][0],
            "bm_gap_nuc_hi": bmod["copy_gap_orders"]["nucleotides 0.48 uM"][1],
            "bm_gap_atp_lo": bmod["copy_gap_orders"]["ATP 138 pM"][0],
            "bm_gap_atp_hi": bmod["copy_gap_orders"]["ATP 138 pM"][1],
            "iso_ra_stable": iso["ra_counts"]["stable"],
            "iso_ra_isotope": iso["ra_counts"]["isotope"],
            "iso_ra_named": len(iso["ra_named_isotope_tests"]),
            "iso_ra_named_list": ", ".join(x.split("/")[-1].replace(".md", "") for x in iso["ra_named_isotope_tests"]),
            "iso_hl_rows": iso["hl_pathway_rows"],
            "iso_hl_counted": iso["hl_pathway_counted"],
            "n_transit": sum(1 for q in planets if q["transit"]),
            "n_rv_only": sum(1 for q in planets if not q["transit"]),
            "n_both_measured": sum(1 for q in planets if q["mass_kind"] == "measured" and q["radius_kind"] == "measured"
                                   and q["density"] < 15),
            "n_mass_minimum": sum(1 for q in planets if q["mass_kind"] == "minimum"),
            "n_mass_estimated": sum(1 for q in planets if q["mass_kind"] == "estimated"),
            "n_controversial": sum(1 for q in planets if q["controversial"]),
            "lp890_density": round(pname["LP 890-9 c"]["density"]),
            "shore_venus": round(shore["calibration"]["Venus"], 1),
            "shore_titan": round(shore["calibration"]["Titan"], 1),
            "shore_mars": round(shore["calibration"]["Mars"], 1),
            "shore_mercury": round(shore["calibration"]["Mercury"]),
            "shore_t1b": round(shore["tests"]["TRAPPIST-1 b"]["metric"], 1),
            "shore_t1c": round(shore["tests"]["TRAPPIST-1 c"]["metric"], 1),
            "shore_t1d": round(pname["TRAPPIST-1 d"]["shore_metric"], 1),
            "shore_max": round(max(q["shore_metric"] for q in planets), 1),
            "shore_below_mars": sum(1 for q in planets if q["shore_metric"] < shore["calibration"]["Mars"]),
            "atm_constrained": sum(1 for q in planets if q["atm_kind"] in ("thin-or-none", "heavy-or-none")),
            "atm_inconclusive": sum(1 for q in planets if q["atm_kind"] == "inconclusive"),
            "atm_unknown": sum(1 for q in planets if q["atm_kind"] is None),
            "best_planet_atm": next((q["atm_text"] for q in planets if q["name"] == best["name"] and q["atm_text"]), "nie zmierzona"),
            "jwst_checked": len(jwst),
            "jwst_hosts_tso": sum(1 for v in jwst.values() if v.get("n_tso")),
            "jwst_planets_tso": sum(1 for q in planets if q["jwst"] in ("host-tso-public", "host-tso-exclusive")),
            "jwst_planets_public": sum(1 for q in planets if q["jwst"] == "host-tso-public"),
            "jwst_planets_hostonly": sum(1 for q in planets if q["jwst"] == "host-only"),
            "jwst_hosts_tso_names": ", ".join(sorted(k for k, v in jwst.items() if v.get("n_tso"))) or "żadne",
            "musc_stars": len(musc_stars) - 1,
            "gp2_hosts": len(gh),
            "gp2_exposure_s": round(sum(x["exposure_s"] for x in gh)),
            "gp2_frames": sum(x["frames"] for x in gh),
            "gp2_flare_frames": sum(x["flare_frames"] for x in gh),
            "gp2_scatter_max": round(max(x["scatter_over_poisson"] for x in gh), 1),
            "gp2_scatter_min": round(min(x["scatter_over_poisson"] for x in gh), 1),
            "gp2_gj273_s": round([x for x in gh if x["host"] == "GJ 273"][0]["exposure_s"]),
            "gp2_gl725_s": round([x for x in gh if x["host"] == "Gl 725 B"][0]["exposure_s"]),
            "gp2_prox_s": round([x for x in gh if x["host"] == "Proxima Cen"][0]["exposure_s"]),
            "gp2_trappist_s": round(tr_exp),
            "gp2_trappist_net": round(tr_net, 1),
            "gp2_trappist_err": round(tr_err, 1),
            "gp2_trappist_limit_ab": round(tr_lim_ab, 1),
            "gp2_trappist_model_ab": tr_model_ab,
            "gp2_trappist_swift_ab": round(tr_swift_ab, 1),
            "gp2_limit_per_hour": round(3 / (sum(x["exposure_s"] for x in gh) / 3600), 1),
            "gj1061_c": round(pname["GJ 1061 c"]["musc_ratio"], 2),
            "gj1061_d": round(pname["GJ 1061 d"]["musc_ratio"], 2),
            "gj1061_c_min": round(musc_planets["GJ 1061 c"]["ratio_min"], 2),
            "gj1061_c_max": round(musc_planets["GJ 1061 c"]["ratio_max"], 2),
            "gj1061_exposures": musc_stars["GJ 1061"]["exposures"],
            "gj1061_exposure_s": musc_stars["GJ 1061"]["exposure_total_s"],
            "gj1061_prior_hi": round(pname["GJ 1061 c"]["s_earth"] * max(analog_ex), 2),
            "trappist_swift_scale": anchor["scale"],
            "trappist_swift_d": round(anchor["planets"]["TRAPPIST-1 d"]["swift_scaled"], 1),
            "trappist_swift_e": round(anchor["planets"]["TRAPPIST-1 e"]["swift_scaled"], 1),
            "trappist_swift_f": round(anchor["planets"]["TRAPPIST-1 f"]["swift_scaled"], 1),
            "trappist_swift_g": round(anchor["planets"]["TRAPPIST-1 g"]["swift_scaled"], 1),
            "musc_planets": len(spec),
            "best_measured": len(measured),
            "best_above": len(above),
            "best_above_names": ", ".join(q["name"] for q in above),
            "best_above_observed": sum(1 for q in above if q["best_kind"] == "catalogue" or q["musc_observed"] >= 0.5),
            "best_limits": sum(1 for q in planets if q["best_kind"] == "limit"),
            "best_none": sum(1 for q in planets if q["best_kind"] is None),
            "musc_trappist_d": round(pname["TRAPPIST-1 d"]["musc_ratio"], 1),
            "musc_trappist_e": round(pname["TRAPPIST-1 e"]["musc_ratio"], 1),
            "musc_trappist_f": round(pname["TRAPPIST-1 f"]["musc_ratio"], 1),
            "musc_trappist_g": round(pname["TRAPPIST-1 g"]["musc_ratio"], 2),
            "musc_trappist_obs_pct": round(musc_stars["TRAPPIST-1"]["observed_frac"] * 100),
            "musc_l9859_f": round(pname["L 98-59 f"]["musc_ratio"], 2),
            "musc_l9859_obs_pct": round(musc_stars["L 98-59"]["observed_frac"] * 100),
            "musc_gj667c_c": round(pname["GJ 667 C c"]["musc_ratio"], 2),
            "musc_gj667c_e": round(pname["GJ 667 C e"]["musc_ratio"], 2),
            "musc_gj667c_f": round(pname["GJ 667 C f"]["musc_ratio"], 2),
            "musc_proxima_b": round(prox_b["musc_ratio"], 2),
            "musc_proxima_galex_ab": musc_stars["Proxima Cen"]["galex_equiv_ab"],
            "galex_proxima_ab": round([h["nuv_mag_median"] for h in nuv["hosts"] if h["host"] == "Proxima Cen"][0], 2),
            "nuv_analog_stars": len(analog),
            "nuv_analog_lo": round(a_lo, 2),
            "nuv_analog_hi": round(a_hi, 2),
            "nuv_analog_planets": len(est),
            "nuv_analog_over_one": sum(1 for q in est if q["nuv_analog_hi"] >= 1),
            "nuv_analog_top": est_top["name"],
            "nuv_analog_top_hi": round(est_top["nuv_analog_hi"], 2),
            "disk_census_total": sum(x["n"] for x in regions),
            "disk_census_inside": sum(x["inside_500ly"] for x in regions),
            "disk_oph": reg["rOph"]["inside_500ly"],
            "disk_taurus": reg["Taurus"]["inside_500ly"],
            "disk_usco": reg["USco"]["inside_500ly"],
            "disk_lupus": reg["Lupus"]["inside_500ly"],
            "disk_cra": reg["CrA"]["inside_500ly"],
            "disk_cha": reg["ChamI"]["inside_500ly"] + reg["ChamII"]["inside_500ly"],
            "uvot_w1_n": w1[0], "uvot_w1_mean": round(w1[1], 2), "uvot_w1_max": round(w1[2], 1), "uvot_w1_gt2": w1[3],
            "uvot_w2_n": w2[0], "uvot_w2_mean": round(w2[1], 2), "uvot_w2_max": round(w2[2], 1), "uvot_w2_gt2": w2[3],
            "nuv_visit_spread": round(visit_spread, 1),
            "med_r_sat": round(R_SAT, 2),
            "med_scatter": round(math.exp(MED_SCATTER), 1),
            "med_t_sat_gyr": MED_T_SAT_GYR,
            "prox_n315": prox_n315,
            "prox_r315": round(prox_r315, 3),
            "prox_deficit": round(R_SAT / prox_r315, 1),
            "dav_vs_sat": round(dav_young / R_SAT, 1),
            "prox_b_sat_total_pct": round(prox_b["sat_ratio_total"] * 100),
            "prox_b_sat_cross_pct": round(prox_b["sat_ratio_cross"] * 100, 1),
            "tr_sat_total_pct": round(tr_best["sat_ratio_total"] * 100),
            "tr_sat_cross_pct": round(tr_best["sat_ratio_cross"] * 100, 1),
            "sat_planets_over_half": sum(1 for q in planets if (q["sat_ratio_total"] or 0) >= 0.5),
            "sat_planets_over_one": sum(1 for q in planets if (q["sat_ratio_total"] or 0) >= 1),
            "sat_power_factor": round(SAT_POWER / (R_SAT * MED_E0 * U_PER_TESS / 86400), 1),
            "solar_hosts": len(solar),
            "solar_jupiter_like": len(jup_like),
            "solar_nearest": solar[0]["host"],
            "solar_nearest_ly": solar[0]["dist_ly"],
            "hip_dist_ly": hip["dist_ly"],
            "hip_teff": float(hip["gaia"]["teff_gspphot"]),
            "hip_lum": hip["lum_sun"],
            "hip_age_gyr": float(hip["gaia"]["age_flame"]),
            "hip_nuv_ratio": round(hip["ratio"]),
            "hip_nuv_lo": round(hip["ratio_lo"]),
            "hip_nuv_hi": round(hip["ratio_hi"]),
            "hip_vs_best": round(hip["ratio"] / nuv_best["nuv_ratio"]),
            "dav_slope": round(dav_k, 2),
            "dav_trappist_100myr": round((tr_age * 1000 / 100) ** dav_k, 1),
            "dav_trappist_10myr": round((tr_age * 1000 / 10) ** dav_k, 1),
            "dav_proxima_n31": prox_n31,
            "dav_proxima_model": round(prox_model, 2),
            "dav_proxima_observed": round(prox_obs, 2),
            "dav_overpredict": round(prox_over, 1),
            "dav_proxima_100myr": round(prox_young(100), 1),
            "dav_proxima_10myr": round(prox_young(10), 1),
            "dav_proxima_real_100myr": round(prox_young(100) * prox_over),
            "dav_proxima_real_10myr": round(prox_young(10) * prox_over),
            "nuv_hosts_blended": nuv_hosts.count("blended"),
            "nuv_matched_sources": len(matched),
            "nuv_flags_exclude": sum(1 for m in matched if (m["artifact"] or 0) & 6),
            "nuv_flags_edge": sum(1 for m in matched if (m["artifact"] or 0) & 49),
            "nuv_planets_blended": sum(1 for q in planets if q["nuv_status"] == "blended"),
            "nuv_hosts_detected": nuv_hosts.count("detected"),
            "nuv_hosts_limit": nuv_hosts.count("upper-limit"),
            "nuv_hosts_not_covered": nuv_hosts.count("not-covered"),
            "nuv_planets_detected": len(nuv_det),
            "nuv_planets_above": sum(1 for p in nuv_det if p["nuv_ratio"] >= 1),
            "nuv_planets_below": sum(1 for p in nuv_det if p["nuv_ratio"] < 1),
            "nuv_limits_below": sum(1 for p in nuv_lim if p["nuv_ratio"] < 1),
            "nuv_limits_open": sum(1 for p in nuv_lim if p["nuv_ratio"] >= 1),
            "nuv_planets_unassessed": len(planets) - len(nuv_det) - len(nuv_lim),
            "nuv_best_planet": nuv_best["name"],
            "nuv_best_ratio": round(nuv_best["nuv_ratio"], 2),
            "nuv_best_ratio_lo": round(nuv_best["nuv_ratio_lo"], 2),
            "nuv_best_ratio_hi": round(nuv_best["nuv_ratio_hi"], 2),
            "nuv_best_s": nuv_best["s_earth"],
            "nuv_proxima_ratio": round(nuv_prox["nuv_ratio"], 2),
            "e50_tested": len(inject),
            "e50_variants": sum(r["variants"] for r in ext_rows),
            "e50_spread_max": max(spreads),
            "e50_unrecovered": unrecovered,
        },
    }
    text = "// Generated by scripts/build_data.py. Do not edit by hand.\nwindow.DATA = " + \
        json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + ";\n"
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text() == text
        print("data.js is up to date" if ok else "data.js is OUT OF DATE: run scripts/build_data.py")
        sys.exit(0 if ok else 1)
    OUT.write_text(text)
    print("wrote", OUT, f"({len(planets)} planets, {len(host_rows)} hosts)")


if __name__ == "__main__":
    main()
