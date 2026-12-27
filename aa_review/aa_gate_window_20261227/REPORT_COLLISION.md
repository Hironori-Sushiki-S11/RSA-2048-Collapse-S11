# Collision state in Select, combined score

Scope first: supplied centre-containing window, placement from generated
centre; p,q construction/scoring only. Responses computed; structure is
held collision state -> Select -> closure. Window acquisition not
measured; next connection remains obtaining the window/colliding state
from N.

Combined score retains two axes without collapsing to one: survival
proportion plus mean collision-group size among survivors, normalised.
Collision groups are signature classes of remaining candidates.

All closed, centre matched:
- Balanced 60-bit width 300,000: proportion 14 axes, collision-only 19,
  combined 15.
- Skewed ratio about 99 width 60,000: 12 / 18 / 12.
- Balanced 2048-bit width 3,000,000: 18 / 23 / 18.

Combined Select ranking is rewritten by held collision state from the
second selection (initial ranks 27, 40, 29, ... / 93, 34, 10, ... /
32, 28, 13, ...), while axis count returns to the proportion level.
Measuring in this structure determines the centre inside the window;
acquisition of the window itself is the remaining piece.
