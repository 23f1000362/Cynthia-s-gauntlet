# Cynthia's Gauntlet submission

## Team (40 points)
Hoothoot, Primeape, Electivire, Ambipom, Lombre, Murkrow - chosen by a seeded local search over thousands of
simulated battles against Cynthia's roster (Roserade, Milotic, Giratina-Altered, Lucario, Gastrodon, Garchomp, Spiritomb).
The simulator's damage was calibrated against real battle logs (Cynthia's hits ~1.14x, ours ~0.85x the standard formula).

## Policy
`policy.py` is a species-agnostic matchup policy built on top of the organizers' example `best_policy.py`
(type chart, stat tables, damage formula). Each turn it simulates the expected head-to-head race (speed, priority,
accuracy, PP) for the active Pokemon and for every bench Pokemon, takes guaranteed KOs, and switches only when the
active Pokemon loses the duel and a bench Pokemon wins clearly. It also picks the best replacement after a faint.
It uses no imports, no files and no hidden information.

## Research and references
- **Organizer materials:** `SIMULATOR_SPEC.md`, `mechanics.json`, `unsupported_moves.json`, the data CSVs (`pokemon.csv`, `moves.csv`, `learnsets.csv`, `type_chart.csv`, `costs.csv`) and the example `best_policy.py` (type chart, stat tables, damage-formula layout).
- **Damage model:** Gen 4 level-50 damage formula from the spec, compared against real battle logs from the practice simulator. Cynthia's damage came out about 14% above the standard formula and ours about 15% below, so the policy and our local simulator use those factors.
- **Local simulator:** we built our own battle simulator (turn order, PP, accuracy, crits, status) to run thousands of battles on the public Cynthia roster instead of guessing.
- **Team search:** seeded local search over the legal, supported moves (checked against `unsupported_moves.json`), scored by win rate on fixed seeds and then re-checked on fresh seeds to avoid overfitting.
- **Iteration:** 0% (default policy) -> 30% -> 40% on 100 seeds in the portal. Each round used the portal's logs and attrition charts to fix the model.
- **Lessons learned:** the battle policy mattered more than the team, and Ice and Fighting coverage matters against Giratina, Garchomp and Lucario.
- **Tools:** Python (pandas) for analysis and code.

## How to run
python -m sim.validate team.json
python -m engine.policy --check policy.py
