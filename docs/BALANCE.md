# The balance equation behind the lab's projects

Status: a proposal of this project, 2026-12-06. Nothing here is adopted by recurrent-abiogenesis, half-life-3, fate-of-carbon, origins-of-organization or Project LIFE, and the β term in particular is the additive repair that recurrent-abiogenesis D-0020 recorded and declined to make without its own decision.

## The equation

n(x, a, t) is the amount of organised material in organisation state x and age a; E are external conditions (drives).

    ∂n/∂t + ∂n/∂a = −λ(x, a, E) n + I(x, a, E)
    n(x, 0, t)    = J(x, E) + ∬ β(x | x′, a′, E) n(x′, a′, t) dx′ da′

- λ: loss (decay, washout, dilution, consumption, escape).
- J: fresh supply from outside, entering at age zero.
- I: influx of material that arrives already old (delivery, transport). Added after the recurrent-abiogenesis inventory: section 27 records that origination and influx cannot be separated by sequencing depth or dates.
- β: new material made by existing material (autocatalysis, templating, inheritance, exchange that keeps history).

Steady state without β is stock = flux × lifetime, the rule of the shared vocabulary (section 4a). With β, the threshold quantity is R = r·q·τ (production rate × fidelity × lifetime): below 1 a pattern needs supply; above 1 it keeps itself.

## Iteration 1: inventory

Four inventory passes read the projects (three by subagents, quotations checked word for word by script; one by hand for this project). Files: `data/inputs/inventories/params_*.json`, merged by `python analysis/balance_inventory.py data/inputs/inventories` into `data/inputs/balance_params.json`.

| | Parameters | Measured | Fitted | Literature | Assumed |
| --- | ---: | ---: | ---: | ---: | ---: |
| All six projects | 504 | 48 | 11 | 52 | 347 |

By term: x 32, a 15, E 42, λ 62, J 49, β 46, observation 121, mixed or other 137. 199 measured numbers, 260 recorded statements about what cannot be separated.

The six β parameters marked measured are, by hand classification (`data/inputs/beta_classification.json`): four in the laboratory (Project LIFE FR2 vesicles twice, the Chung iron catalyst, ferrihydrite exchange) and two inside existing lineages (yeast prion, genetic mimics). **None is β of pre-life material in nature.** This project's own 32 constants contain no β at all: the 500-ly survey measured drives, supply, losses, ages and observation.

## Iteration 2: how many parameters the equation has

Axes, each from a record: 9 organisation rungs (the carbon road of fate-of-carbon: atom, one-carbon, small compounds, chains, bodies, keeping, copied, variation, lineage), 6 age bins (the isotope-clock ladder of Q-051 plus labels), 5 drives (vocabulary 4a), each parameter with a baseline and a log-linear slope per drive; 6 observation lenses with 3 parameters each.

- General equation, discretised: **3636** parameters, of which the β kernel is 2916. Measured parameters across all projects cover 1.3 percent of that.
- Reductions forced or allowed by the projects' identifiability records: S and C only as a product (recurrent-abiogenesis section 25); age dependence of loss not separable from transport and rebinding (origins-of-organization Q-0006); influx not separable from origination (section 27); carry-over not separable from heredity without repeated readings of the same unit (Project LIFE FR2, OC-0003). β factorises into a rate r and a fidelity q per rung, with the fresh-structure null of half-life-3 (D-0008) as the shape of non-inherited production. Result: **243** parameters.

## Iteration 3: the rung model and what decides

Material moves up a rung at rate u, decays with lifetime τ, arrives by supply J and influx I, and from the rung "keeping" upward may produce itself at rate r with fidelity q (fate-of-carbon: material that keeps or rebuilds itself without being copied counts, since life need not replicate). Lower five rungs: 4 parameters plus 3 drive slopes each; upper four: 6 plus 4 slopes. Total **217** with observation. The origin question is decided by **6**: r, q and τ on the first two self-producing rungs at baseline.

Per rung, one designed experiment can return five identifiable quantities: the stock (J·τ), τ from a clock or label, influx (set to zero by closure), R from the response to reducing the drive (hysteresis), and q from repeated readings of the same unit.

Where the numbers stand: copying has been shown at 1–4 mM of each nucleotide, 3.3–3.9 orders of magnitude above the 0.48 µM measured in the environment and 6.9–7.5 above 138 pM ATP (recurrent-abiogenesis section 25). The Chung catalyst falls to 13.73 percent activity without supply: function held up by supply. Project LIFE FR2: the earlier-donor gain falls from 0.009918 to 0.000273 A400 once the pre-feed reading is included, below the passive null's 95th percentile.

## What D-0020 asks of β

A decision, a falsifier, and what the new parameter is measured against. Proposed: J against the fresh-structure null (half-life-3 D-0008); q against passive carry-over with repeated readings (Project LIFE); influx against closure (recurrent-abiogenesis section 27). Falsifier: in a graded series from sterile brine to biofilm, with the vessel closed and fresh supply subtracted, the appearance of new units does not rise with the amount of existing organised material. Only recurrent-abiogenesis can adopt this; it is recorded here as a proposal.

## Caveats

- Assignments of parameters to terms are the inventory agents' judgement and mine; the counts move if mixed entries are split differently.
- Axis choices set the totals. A finer organisation axis (for example the 100 natural classes of the half-life-3 census instead of 9 rungs) multiplies them; the gap between parameters and measurements does not close.
- Population balances with age structure and the error threshold for copying fidelity are recalled from general knowledge, not read for this note.
