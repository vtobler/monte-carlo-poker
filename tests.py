"""Tests for the bot brain. Run with:  python tests.py

Every test prints OK or FAIL. If something says FAIL, read what it got
and what it expected, then fix that function first.
Nothing here changes your bot: it only calls your functions and checks the answers.
"""
import time

from config import TRIALS, OPPONENTS
from equity import equity
from bot import TABLE, preflop_key, equity_range, raise_size, decide, pushfold_move, opponents_in_hand

# ---- CHANGE THESE 2 THINGS FOR EACH KIT --------------------------------
TRANSLATOR = "captain"          # the name of your translator file, without .py
CARD_TESTS = [                  # (a card exactly as THIS kit sends it, the tuple you expect)
    (("K", "diamonds"), (13, "d")),
    (("10", "hearts"), (10, "h")),
    (("2", "spades"), (2, "s")),
    (("A", "clubs"), (14, "c")),
]
# -------------------------------------------------------------------------


def check(name, got, expected):
    """Print OK if got == expected, otherwise FAIL with both values."""
    if got == expected:
        print("OK   ", name)
    else:
        print("FAIL ", name, "| got:", got, "| expected:", expected)


def check_true(name, condition, info=""):
    """Print OK if the condition is True, otherwise FAIL."""
    if condition:
        print("OK   ", name)
    else:
        print("FAIL ", name, info)


# Cards used in the tests
aa = [(14, "s"), (14, "h")]
aj = [(14, "s"), (11, "h")]
weak = [(4, "h"), (3, "d")]
flop = [(13, "d"), (7, "c"), (2, "s")]


print("--- 1. TABLE ---")
check("table has 169 hands", len(TABLE), 169)
check_true("AA is about 0.85", 0.82 < TABLE["14,14,p"] < 0.88, TABLE["14,14,p"])
check_true("72o is weak", TABLE["7,2,o"] < 0.40, TABLE["7,2,o"])

print("--- 2. preflop_key ---")
check("suited, higher card first", preflop_key([(13, "h"), (14, "h")]), "14,13,s")
check("offsuit", preflop_key([(2, "d"), (7, "c")]), "7,2,o")
check("pair", preflop_key([(12, "s"), (12, "d")]), "12,12,p")
check("order does not matter", preflop_key([(14, "h"), (13, "h")]), "14,13,s")

print("--- 3. equity_range ---")
normal = equity(aj, [], 2000)
strong = equity_range(aj, [], 2000, 0.5)
check_true("vs strong hands is lower", strong < normal, f"normal {normal}, strong {strong}")

print("--- 4. raise_size ---")
check("0.95 -> all-in amount", raise_size(0.95, 20), 10000)
check("0.83 -> the pot", raise_size(0.83, 20), 20)
check("0.70 -> half the pot", raise_size(0.70, 20), 10)
check("0.60 -> 0 (minimum)", raise_size(0.60, 20), 0)

print("--- 5. decide ---")
answer = decide(aa, [], 75, 25)
check_true("returns 2 things", isinstance(answer, tuple) and len(answer) == 2, answer)
check("AA preflop raises", answer[0], "raise")
check("weak hand, expensive bet -> fold", decide(weak, flop, 100, 100), ("fold", 0))
answer = decide(aj, flop, 100, 0)
check_true("nobody bet -> never fold", answer[0] in ("check", "raise"), answer)
answer = decide(aj, flop, 100, 40, careful=True)
check_true("careful=True still gives 2 things", len(answer) == 2, answer)

print("--- 6. format: several opponents, survival mode ---")
one = equity(aa, [], 2000)
five = equity(aa, [], 2000, opponents=5)
check_true("AA vs 5 opponents wins less than vs 1", five < one - 0.2, f"vs 1: {one}, vs 5: {five}")
answer = decide(aa, [], 75, 25, opponents=5)
check_true("decide with 5 opponents still gives 2 things", len(answer) == 2, answer)
check("survival mode: 0.95 is NOT all-in", raise_size(0.95, 20, survival=True), 20)
check("normal mode: 0.95 IS all-in", raise_size(0.95, 20, survival=False), 10000)
check("table of 4: 2 still in -> 2", opponents_in_hand(2, seats=4), 2)
check("table of 4: never more than the seats", opponents_in_hand(6, seats=4), 4)
check("table of 4: never less than 1", opponents_in_hand(0, seats=4), 1)
check("heads-up: always 1", opponents_in_hand(1, seats=1), 1)
check("heads-up: always 1 (even with a wrong count)", opponents_in_hand(3, seats=1), 1)

# anti-bluff: weak hand, big bet on the flop (pot odds need 50%, my win chance is about 30%)
import bot
check("anti-bluff OFF: aggressive changes nothing", decide(weak, flop, 100, 100, aggressive=True), ("fold", 0))
saved = (bot.LOOSEN_VS_AGGRO, bot.CALL_MARGIN)
bot.LOOSEN_VS_AGGRO, bot.CALL_MARGIN = True, 0.5     # switch on, with a huge margin for a clear test
check("anti-bluff ON: aggressive -> call", decide(weak, flop, 100, 100, aggressive=True)[0], "call")
check("anti-bluff ON: not aggressive -> fold", decide(weak, flop, 100, 100), ("fold", 0))
check("anti-bluff ON: turn -> fold", decide(weak, flop + [(9, "h")], 100, 100, aggressive=True), ("fold", 0))
check("anti-bluff ON: 5 opponents -> fold", decide(weak, flop, 100, 100, aggressive=True, opponents=5), ("fold", 0))
bot.LOOSEN_VS_AGGRO, bot.CALL_MARGIN = saved           # back to the numbers in config.py

print("--- 7. push/fold chart ---")
check("AA at 10 BB: push", pushfold_move(aa, 10, False), "push")
check("72o at 10 BB: fold", pushfold_move([(7, "c"), (2, "d")], 10, False), "fold")
check("AA facing an all-in: call", pushfold_move(aa, 10, True), "call")
check("72o facing an all-in: fold", pushfold_move([(7, "c"), (2, "d")], 10, True), "fold")

print("--- 8. to_tuple in", TRANSLATOR + ".py ---")
translator = __import__(TRANSLATOR)
for card, expected in CARD_TESTS:
    check(f"to_tuple({card})", translator.to_tuple(card), expected)

print("--- 9. speed (time limit!) ---")
start = time.time()
for _ in range(10):
    decide(aj, flop, 100, 40, trials=TRIALS, careful=True)
slowest_guess = (time.time() - start) / 10
print(f"      one decision takes about {slowest_guess:.3f} s with TRIALS = {TRIALS}, OPPONENTS = {OPPONENTS}")
print("      keep this well under the game's time limit (about half of it)")
