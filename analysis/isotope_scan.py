"""Scan the lab repositories for how stable carbon isotopes (12C/13C) are treated, against radiocarbon.
Writes data/inputs/carbon_isotopes.json. Paths are this machine's lab layout."""
import csv, json, pathlib, re
import os
RA = pathlib.Path(os.environ.get("RA_REPO", "../recurrent-abiogenesis"))
HL = pathlib.Path(os.environ.get("HL3_REPO", "../half-life-3")) / "data"
DIRS = ["claims", "register", "questions", "conjectures", "threads"]
PAT = {"stable": r"¹²C|\b12C\b|¹³C|\b13C\b|δ13C|δ¹³C|fractionat", "radiocarbon": r"¹⁴C|\b14C\b|radiocarbon",
       "isotope": r"isotop"}
def count(p):
    n = 0
    for d in DIRS:
        for f in (RA / d).rglob("*.md"):
            n += len(re.findall(p, f.read_text(errors="ignore"), flags=re.I))
    return n
named = [str(f.relative_to(RA)) for d in DIRS for f in sorted((RA / d).rglob("*.md"))
         if re.search(r"by their isotopes|Chirality, isotopes", f.read_text(errors="ignore"))]
lenses = [r for r in csv.DictReader(l for l in open(HL / "lenses.csv") if not l.startswith("#"))]
census = {r["class_id"]: r for r in csv.DictReader(l for l in open(HL / "census.csv") if not l.startswith("#"))}
out = {"ra_counts": {k: count(v) for k, v in PAT.items()}, "ra_named_isotope_tests": named,
       "hl_pathway_rows": sum(1 for r in lenses if r["lens"] == "pathway-isotopes"),
       "hl_pathway_counted": sum(1 for r in lenses if r["lens"] == "pathway-isotopes" and r["counted"] == "yes"),
       "hl_ds17_c14": census["DS17"]["c14_status"], "hl_ds17_next": census["DS17"]["next_measurement"]}
json.dump(out, open(pathlib.Path(__file__).resolve().parent.parent / "data" / "inputs" / "carbon_isotopes.json", "w"), indent=1)
print(json.dumps(out, indent=1))
