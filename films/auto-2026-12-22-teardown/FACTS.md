# Facts and numbers

The machine is an original model designed for this film; no real product is shown. The first layer labels say so on screen.
Every number on screen is read from `parts.json` (mm):

| On screen | Source |
|---|---|
| 4 holes / 2 holes / 1 hole | `wheel.holes`, `table.holes`, `funnel` |
| Ø 120 mm | `outer_d` |
| 116 mm | sum of `modules` heights (24 + 46 + 23 + 23) |

The falls and rolls are computed by `tools/sim.py` from the same file, in slow motion (gravity 900 mm/s²). The runs were
chosen from random starts for a close finish, and countries were assigned to marbles to give the winner drawn in
BRIEF.json. It is a game, not a statement about any country.
