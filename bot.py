"""Bot brain: decide fold, check, call or raise, and how much to raise."""

# The plan (design first):
# Step 1 - My win chance:
#          preflop                          -> look it up in the table (preflop.json)
#          careful opponent bets (postflop) -> equity_range (he only holds strong hands)
#          otherwise                        -> equity (he holds random hands)
# Step 2 - Nobody has bet (to_call = 0): checking is free, never fold.
#          Strong hand -> raise, otherwise -> check
# Step 3 - Someone has bet: compare win chance with pot odds
#          win chance < pot odds -> fold
#          very strong           -> raise
#          otherwise             -> call
# Raise size: all-in / pot / half the pot / minimum, depending on the win chance

import json
from cards import make_deck
import random
from evaluator import best_score
from equity import equity
from config import TRIALS
from config import BIG_BET, RANGE_MIN, RANGE_MIN_BIG, RAISE_FREE, RAISE_BET
from config import ALL_IN_WIN, POT_WIN, HALF_POT_WIN, ALL_IN_AMOUNT


TABLE = json.load(open("preflop.json"))

def preflop_key(cards):
    (rank0, suit0), (rank1, suit1) = cards
    high = max(rank0, rank1)
    low = min(rank0, rank1)

    if high == low:
        key = str(high) + "," + str(low) + ",p"
    elif suit0 == suit1:
        key = str(high) + "," + str(low) + ",s"
    else:
        key = str(high) + "," + str(low) + ",o"

    return key

def equity_range(my_cards, board, trials, min_strength):
    """Return my win chance (0 to 1) against one random opponent hand."""
    # Step 1: deck without the known cards
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)          # how many board cards are still to come

    # Step 2: simulate
    wins = 0
    for _ in range(trials):
        for _try in range(30): 
            random.shuffle(deck)
            if TABLE[preflop_key(deck[0:2])] >= min_strength:
                break

        opponent = deck[0:2]                      # 2 random cards for the opponent
        full_board = board + deck[2:2 + missing]  # complete the board to 5 cards

        my_score = best_score(my_cards + full_board)
        opp_score = best_score(opponent + full_board)
        if my_score > opp_score:
            wins += 1
        elif my_score == opp_score:
            wins += 0.5               # a split pot counts as half a win

    # Step 3: the win chance
    return wins / trials


def decide(my_cards, board, pot, to_call, trials = TRIALS, careful=False):

    if board == []:
        win = TABLE[preflop_key(my_cards)]
    elif careful and to_call > 0:
        if to_call > pot * BIG_BET:
            min_strength = RANGE_MIN_BIG
        else:
            min_strength = RANGE_MIN
        win = equity_range(my_cards, board, trials, min_strength)
    else:
        win = equity(my_cards, board, trials)

    if to_call == 0:
        if win > RAISE_FREE:
            return "raise", raise_size(win, pot)
        else:
            return "check", 0
    if to_call > 0:
        need = to_call / (pot + to_call)
        if win < need:
            return "fold", 0
        if win > RAISE_BET:
            return "raise", raise_size(win, pot)
        return "call", 0

def raise_size(win, pot):
    if win > ALL_IN_WIN:
        return ALL_IN_AMOUNT
    elif win > POT_WIN:
        return pot
    elif win > HALF_POT_WIN:
        return pot // 2
    return 0





         
     
