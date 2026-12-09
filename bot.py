"""Bot: decide fold, check, call or raise from win chance and pot odds."""

# The plan (design first):
# Step 1 - My win chance: preflop from the table, later from equity.py
# Step 2 - Nobody has bet (to_call = 0): checking is free, never fold.
#          Strong hand -> raise, otherwise -> check
# Step 3 - Someone has bet: compare win chance with pot odds
#          win chance < pot odds -> fold
#          very strong           -> raise
#          otherwise             -> call

from equity import equity
from config import RAISE_FREE, RAISE_BET, ALL_IN_WIN, POT_WIN, HALF_POT_WIN, ALL_IN_AMOUNT
from config import RANGE_MIN, RANGE_MIN_BIG, BIG_BET
import json
import random
from cards import make_deck
from evaluator import best_score

TABLE = json.load(open("preflop.json"))


def preflop_key(my_cards):
    """Turn 2 cards into a table key, e.g. "14,13,s"."""
    (rank1, suit1), (rank2, suit2) = my_cards
    high = max(rank1, rank2)
    low = min(rank1, rank2)
    if high == low:
        return str(high) + "," + str(low) + ",p"
    if suit1 == suit2:
        return str(high) + "," + str(low) + ",s"
    return str(high) + "," + str(low) + ",o"


def equity_range(my_cards, board, trials, min_strength):
    """Win chance when the opponent only holds hands with table value >= min_strength."""
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)
    wins = 0
    for _ in range(trials):
        # NEW: reshuffle until the opponent has a strong enough hand (max 30 tries)
        for _try in range(30):
            random.shuffle(deck)
            if TABLE[preflop_key(deck[0:2])] >= min_strength:
                break
        opponent = deck[0:2]
        full_board = board + deck[2:2 + missing]
        my_score = best_score(my_cards + full_board)
        opp_score = best_score(opponent + full_board)
        if my_score > opp_score:
            wins += 1
        elif my_score == opp_score:
            wins += 0.5
    return wins / trials


def decide(my_cards, board, pot, to_call, trials=1000, careful=False):
    """Return the choice ("fold", "check", "call" or "raise") and the win chance."""
    # Step 1: my win chance
    if board == []:
        win = TABLE[preflop_key(my_cards)]
    elif careful and to_call > 0:
        if to_call > pot * BIG_BET:
            strength = RANGE_MIN_BIG
        else:
            strength = RANGE_MIN
        win = equity_range(my_cards, board, trials, strength)
    else:
        win = equity(my_cards, board, trials)

    # Step 2: nobody has bet, so checking is free
    if to_call == 0:
        if win > RAISE_FREE:
            return "raise", win
        return "check", win

    # Step 3: someone has bet, so compare with the pot odds
    need = to_call / (pot + to_call)   # what I pay / pot after I pay
    if win < need:
        return "fold", win
    if win > RAISE_BET:
        return "raise", win
    return "call", win



def raise_size(win, pot):
    """How many chips to raise: all-in / pot / half the pot / minimum (0)."""
    if win > ALL_IN_WIN:
        return ALL_IN_AMOUNT
    if win > POT_WIN:
        return pot
    if win > HALF_POT_WIN:
        return pot // 2
    return 0


if __name__ == "__main__":
    print(preflop_key([(13, "h"), (14, "h")]))   # 14,13,s
    print(preflop_key([(2, "d"), (7, "c")]))     # 7,2,o
    print(preflop_key([(12, "s"), (12, "d")]))   # 12,12,p
    print(decide([(14, "s"), (14, "h")], [], pot=3, to_call=1))   # raise, from the table
    print(raise_size(0.95, 20), raise_size(0.88, 20), raise_size(0.8, 20), raise_size(0.7, 20))  # 10000 20 10 0
    aj = [(14, "s"), (11, "h")]
    print(equity(aj, [], 2000))               # vs ANY hand: about 0.64
    print(equity_range(aj, [], 2000, 0.5))    # vs GOOD hands: lower!
    flop = [(13, "d"), (7, "c"), (2, "s")]
    print(decide(aj, flop, pot=20, to_call=10, careful=False))
    print(decide(aj, flop, pot=20, to_call=10, careful=True))