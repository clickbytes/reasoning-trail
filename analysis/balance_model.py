"""Count the parameters of the balance equation at three levels of detail, on axes taken from the lab projects.

Axes (each from a named record):
  x  organisation rungs: the nine steps of the carbon road in fate-of-carbon (atom ... lineage)
  a  age bins: the isotope-clock ladder of recurrent-abiogenesis Q-051 (five clocks) plus labels (hours to days)
  E  drives: the five drives of the shared vocabulary, section 4a (light, chemical disequilibrium,
     radiolysis, wet-dry, freeze-thaw)
Observation: six lenses (radiocarbon, other clocks, pathway isotopes, chirality, distribution, labels),
each with a detection limit, a blank or offset, and a sensitivity.

Writes data/inputs/balance_model.json. Run: python analysis/balance_model.py
"""
import json
import pathlib

RUNGS = ["atom", "one-carbon", "small-compounds", "chains", "bodies", "keeping", "copied", "variation", "lineage"]
GRADE = {"atom": "calculation", "one-carbon": "found where nothing lives", "small-compounds": "found where nothing lives",
         "chains": "found beyond the Earth (one report, not confirmed)", "bodies": "laboratory without life",
         "keeping": "laboratory without life", "copied": "laboratory without life", "variation": "only with life",
         "lineage": "only with life"}
AGE_BINS = ["hours-days (labels)", "decades (bomb 14C, 137Cs)", "~150 y (210Pb)", "~50 ky (14C)",
            "10^5 y (U-Th)", "longer (10Be, 36Cl)"]
DRIVES = ["light", "chemical disequilibrium", "radiolysis", "wet-dry", "freeze-thaw"]
LENSES = ["radiocarbon", "other clocks", "pathway isotopes", "chirality", "distribution", "labels"]
OBS_PER_LENS = 3
K, A, M = len(RUNGS), len(AGE_BINS), len(DRIVES)
E1 = 1 + M                      # a baseline plus one log-linear slope per drive

# Level 1: the general equation, discretised. beta is a kernel from (x', a') to x.
level1 = {"lambda": K * A * E1, "J": K * E1, "beta": K * K * A * E1, "influx": K * A * E1}
level1["observation"] = len(LENSES) * OBS_PER_LENS
level1["total"] = sum(level1.values())

# Level 2: reductions that the projects' own identifiability records force or allow.
#  beta = r(x',E) * survival(a') * [q delta + (1-q) m],  m = shape of fresh supply (fresh-structure null)
#  lambda = lambda0(x) psi(E): age dependence not separable from transport/rebinding (origins Q-0006)
#  influx: not separable from origination (recurrent-abiogenesis section 27); kept as one nuisance per rung
#  S and C: only their product is identifiable (section 25 audit), so no separate biosphere factors
level2 = {"lambda": K * E1, "J": K * E1, "beta": K * 2 * E1, "influx": K}
level2["observation"] = level1["observation"]
level2["total"] = sum(level2.values())

# Level 3: rung ladder with an upward-flow term; beta exists only from the rung where material is
# kept or rebuilt (fate-of-carbon: "life need not replicate"), i.e. keeping, copied, variation, lineage.
BETA_FROM = RUNGS.index("keeping")
lower = BETA_FROM                       # rungs without self-production: I, J, u, tau and slopes of J, u, tau
upper = K - BETA_FROM                   # rungs with r and q as well, and slopes of r
per_lower = 4 + 3 * M
per_upper = 6 + 4 * M
level3 = {"lower_rungs": lower * per_lower, "upper_rungs": upper * per_upper, "observation": level1["observation"]}
level3["total"] = sum(level3.values())
# the parameters that decide the origin question: r, q, tau on the first two self-producing rungs, at the baseline
level3["decisive"] = 3 * 2

# per experiment and setting, what one designed measurement can return per rung
identifiable_per_rung = ["J*tau (stock)", "tau (clock or label)", "influx (closure sets it to zero)",
                         "R = r*q*tau_eff (response to reducing the drive)", "q (repeated readings of the same unit)"]

# the concentration gap for copying: demonstrated templated extension against environmental pools
copy_mM = (1.0, 4.0)                    # mM of each nucleotide (recurrent-abiogenesis section 25, audit reading)
env_M = {"nucleotides 0.48 uM": 0.48e-6, "ATP 138 pM": 138e-12}
gap = {k: [round(__import__("math").log10(c * 1e-3 / v), 1) for c in copy_mM] for k, v in env_M.items()}

out = {"axes": {"rungs": RUNGS, "grades": GRADE, "age_bins": AGE_BINS, "drives": DRIVES, "lenses": LENSES},
       "K": K, "A": A, "M": M, "level1": level1, "level2": level2, "level3": level3,
       "identifiable_per_rung": identifiable_per_rung, "copy_gap_orders": gap}
json.dump(out, open(pathlib.Path(__file__).resolve().parent.parent / "data" / "inputs" / "balance_model.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("K", "A", "M", "level1", "level2", "level3", "copy_gap_orders")}, indent=1))
