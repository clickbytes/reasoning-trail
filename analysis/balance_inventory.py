"""Merge the parameter inventories of the lab projects and count parameters per term of the balance equation.

    dn/dt + dn/da = -lambda(x, a, E) n
    n(x, 0, t)    = J(x, E) + integral beta(x | x', a', E) n(x', a', t) dx' da'

Inputs are the JSON files written by the inventory passes (one per repository group); the output is
data/inputs/balance_params.json, read by scripts/build_data.py. Run: python analysis/balance_inventory.py DIR
where DIR holds params_*.json.
"""
import collections
import json
import pathlib
import sys

TERMS = ["x", "a", "E", "lambda", "J", "beta", "O"]
SRC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "inputs" / "balance_params.json"


def norm_term(t):
    t = (t or "other").strip().lower()
    t = {"λ": "lambda", "β": "beta", "obs": "o", "observation": "o"}.get(t, t)
    for k in TERMS:
        if t == k.lower():
            return k
    if t.startswith("lambda"):
        return "lambda"
    if t.startswith("beta"):
        return "beta"
    return "other"


def norm_prov(p):
    p = (p or "unknown").lower()
    for k in ("measured", "fitted", "literature", "assumed", "derived", "definition"):
        if k in p:
            return k
    return "other"


def params_of(doc):
    """Yield (repo, name, term, provenance, value) from any of the inventory layouts."""
    repo = doc.get("repo") or doc.get("repos")
    if isinstance(repo, dict):
        repo = str(repo.get("name", "repo")).split(" ")[0]
    if isinstance(repo, list):
        repo = "+".join(str(r.get("name", r)) if isinstance(r, dict) else str(r) for r in repo)
    for m in doc.get("models", []) or []:
        for p in m.get("parameters", []) or []:
            yield (m.get("repo") or repo, p.get("name"), norm_term(p.get("term")), norm_prov(p.get("provenance")),
                   p.get("value"), m.get("model"))
    for p in doc.get("parameters", []) or []:
        yield (p.get("repo") or repo, p.get("name"), norm_term(p.get("term")), norm_prov(p.get("provenance")),
               p.get("value"), None)
    for p in doc.get("constants", []) or []:
        yield (repo, p.get("name"), norm_term(p.get("term")), norm_prov(p.get("provenance")), p.get("value"), None)


def measured_of(doc):
    repo = doc.get("repo")
    if isinstance(repo, dict):
        repo = str(repo.get("name", "repo")).split(" ")[0]
    for key in ("measured_numbers", "datasets"):
        for m in doc.get(key, []) or []:
            yield (m.get("repo") or repo, m.get("quantity") or m.get("name"), norm_term(m.get("constrains_term")))


def main():
    rows, meas, ident = [], [], []
    for f in sorted(SRC.glob("params_*.json")):
        doc = json.load(open(f))
        rows += [dict(zip(("repo", "name", "term", "provenance", "value", "model"), r)) for r in params_of(doc)]
        meas += [dict(zip(("repo", "quantity", "term"), m)) for m in measured_of(doc)]
        ident += [dict(i, file=f.name) for i in doc.get("identifiability_statements", []) or []]
    by_term = collections.Counter(r["term"] for r in rows)
    grid = collections.defaultdict(collections.Counter)
    for r in rows:
        grid[r["term"]][r["provenance"]] += 1
    out = {
        "parameters_total": len(rows),
        "by_term": {t: by_term.get(t, 0) for t in TERMS + ["other"]},
        "by_term_provenance": {t: dict(grid[t]) for t in TERMS + ["other"]},
        "by_repo": dict(collections.Counter(str(r["repo"]) for r in rows)),
        "by_repo_term": {repo: {tm: sum(1 for r in rows if str(r["repo"]) == repo and r["term"] == tm) for tm in TERMS + ["other"]}
                         for repo in sorted({str(r["repo"]) for r in rows})},
        "provenance_total": dict(collections.Counter(r["provenance"] for r in rows)),
        "measured_numbers_total": len(meas),
        "measured_by_term": {t: sum(1 for m in meas if m["term"] == t) for t in TERMS + ["other"]},
        "identifiability_statements": len(ident),
        "beta_parameters": [r for r in rows if r["term"] == "beta"],
        "beta_measured_numbers": [m for m in meas if m["term"] == "beta"],
        "identifiability": ident,
    }
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    print(json.dumps({k: out[k] for k in ("parameters_total", "by_term", "measured_numbers_total",
                                          "measured_by_term", "identifiability_statements")}, indent=1))


if __name__ == "__main__":
    main()
