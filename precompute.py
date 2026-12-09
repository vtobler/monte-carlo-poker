"""Preflop table: win chance of all 169 starting hands, saved to preflop.json."""

from equity import equity
from config import TABLE_TRIALS
import json

table = {}
for high in range(2, 15):
    for low in range(2, high + 1):
        if low == high:
            # pair, e.g. A♠ A♥
            hand = [(high, "s"), (low, "h")]
            table[str(high) + "," + str(low) + ",p"] = equity(hand, [], TABLE_TRIALS)
        else:
            # suited, e.g. A♠ K♠
            hand = [(high, "s"), (low, "s")]
            table[str(high) + "," + str(low) + ",s"] = equity(hand, [], TABLE_TRIALS)
            # offsuit, e.g. A♠ K♥
            hand = [(high, "s"), (low, "h")]
            table[str(high) + "," + str(low) + ",o"] = equity(hand, [], TABLE_TRIALS)

print(len(table))           # should be 169
print(table["14,14,p"])     # AA, about 0.85

json.dump(table, open("preflop.json", "w"))