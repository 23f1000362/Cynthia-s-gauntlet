# Cynthia's Gauntlet submission

## Team (40 points)
Ambipom, Kadabra, Sneasel, Staraptor, Gliscor, Hoppip - chosen by a seeded search over thousands of
simulated battles against Cynthia's known roster (Spiritomb, Roserade, Gastrodon, Lucario, Milotic, Garchomp, Giratina-Altered).

## Policy
`policy.py` is a species-agnostic matchup policy built on top of the organizers' example `best_policy.py`
(type chart, stat tables, damage formula). Each turn it simulates the expected head-to-head race (speed, priority,
accuracy, PP) for the active Pokemon and for every bench Pokemon, takes guaranteed KOs, and switches only when the
active Pokemon loses the duel and a bench Pokemon wins clearly. It also picks the best replacement after a faint.
It uses no imports, no files and no hidden information.

## How to run
python -m sim.validate team.json
python -m engine.policy --check policy.py

## Credits
Team and policy developed with help from Claude (Anthropic); built on the organizers' example policy.
Who did what: <add your names>
