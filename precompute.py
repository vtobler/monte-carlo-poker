from equity import equity
from config import TABLE_TRIALS
import json

table = {}     # an empty box with drawers, nothing inside yet

for high in range(2, 15):
    for low in range(2, high+1):
        if high == low:
            hand = [(high, "s"), (low, "h")]
            table[str(high) + "," + str(low) + ",p"] = equity(hand, [], TABLE_TRIALS)

        else:
            hand = [(high, "s"), (low, "s")]
            table[str(high) + "," + str(low) + ",s"] = equity(hand, [], TABLE_TRIALS)

            hand = [(high, "s"), (low, "h")]
            table[str(high) + "," + str(low) + ",o"] = equity(hand, [], TABLE_TRIALS)


print(len(table))
json.dump(table, open("preflop.json", "w"))