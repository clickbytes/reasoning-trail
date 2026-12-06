# How the balance equation was found

This note records the search that led from the 500 light-year survey of this project to the balance equation, now a project of its own, [FORMULA-OF-LIFE](https://github.com/clickbytes/FORMULA-OF-LIFE). It keeps the order of the steps and the wrong turns, as the ledger of the page does for its claims. The equation itself and its parameter counts are in [BALANCE.md](BALANCE.md); graph branch H holds the same steps as nodes.

## The steps

1. **The survey kept finding drives and no balance.** The 500 ly survey measured ultraviolet light, flares, ages and atmospheres: the supply and the drive. Each conclusion stayed ambiguous, because a drive alone decides nothing. The first sign was Rimmer et al.: their criterion was the one quantitative tool that worked, and it is a balance of a light-driven rate against a dark rate that destroys intermediates.
2. **The author named the gap: "an equation that stabilises, as in Einstein's equations".** Read against the repositories, every project measures one term, and none writes the equation that joins them:
   - recurrent-abiogenesis has a rate model (N = n·v·p·T, p = p₀(1+S)(1−C)),
   - half-life-3 and the shared vocabulary have "stock = flux × lifetime",
   - origins-of-organization has autocatalysis and inheritance (H1, H2),
   - fate-of-carbon has the rungs.

   The missing piece was a term for material that makes more of itself.
3. **The author asked for a multidimensional form covering molecularity, the age of matter (decay) and external conditions.** That gave the age-structured balance n(x, a, t), with loss λ, supply J and production by existing material β. Its threshold reduces to one number, R.
4. **Three iterations on the data of all projects ([BALANCE.md](BALANCE.md)).**
   - Three subagents and one manual pass made inventories, and their quotations were checked by script.
   - Result: 504 parameters, of which 48 are measured. No β of pre-life material is measured in nature.
   - The parameter count fell from 3636 to 243, then to 217, of which 6 decide the origin question.
5. **Two corrections came from the inventories.**
   - The equation lacked influx of material that arrives already old. recurrent-abiogenesis section 27 says origination and influx cannot be separated, so a term I was added.
   - The β term is exactly the additive repair that recurrent-abiogenesis decision D-0020 recorded and declined to make without its own decision, falsifier and reference. It is therefore offered to that project, not written into it.
6. **The formula became a project.** At the author's request, FORMULA-OF-LIFE was started from the lab's research boilerplate in `~/git/formula` and published under clickbytes.
   - Its first iteration (I-0001) asked whether the formulation can be refuted at all, and fixed a prediction before computing.
   - The decisive parameters are identifiable from five designed measurements.
   - Closure (no influx) is necessary.
   - One of the six predictions failed.
   - Decision D-0002 adopts the formulation, subject to the author's merge of [pull request 1](https://github.com/clickbytes/FORMULA-OF-LIFE/pull/1).

## Wrong turns kept on record

- I first wrote the threshold term g(S) as a single function. The user's request for several dimensions showed that it has to depend on composition, age and conditions together.
- My first formula had no influx term (step 5).
- My first claim that the formula was "the missing term" ignored that recurrent-abiogenesis had already named and deferred it (D-0020).

## Where things live

| What | Where |
| --- | --- |
| The search, and the parameter count on this project's data | `docs/BALANCE.md`, `analysis/balance_inventory.py`, `analysis/balance_model.py`, `data/inputs/inventories/` |
| The formulation, its records, the identifiability test and the maquette | [clickbytes/FORMULA-OF-LIFE](https://github.com/clickbytes/FORMULA-OF-LIFE) (local copy `~/git/formula`) |
| The deferred repair | recurrent-abiogenesis decision D-0020; FORMULA-OF-LIFE task T-0002 (the author's decision) |
