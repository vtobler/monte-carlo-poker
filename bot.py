"""Bot brain: decide fold, check, call or raise, and how many chips to raise.

CONTENTS
  1. TABLE          the preflop table, loaded from preflop.json (169 starting hands)
  2. preflop_key    my 2 cards -> table key, e.g. "14,13,s"
  3. equity_range   my win chance when the opponent only holds strong hands
  4. raise_size     win chance -> chips to raise (all-in / pot / half pot / 0)
  5. decide         the decision: returns (choice, chips)
                    win:  preflop -> TABLE
                          careful opponent bets -> equity_range
                          otherwise -> equity
                    then: nobody bet -> raise or check
                          someone bet -> fold / raise / call (pot odds)
  6. tests          run with: python bot.py
"""
import json
import random
from cards import make_deck
from evaluator import best_score
from equity import equity
from config import ALL_IN_WIN, ALL_IN_AMOUNT, POT_WIN, HALF_POT_WIN, TRIALS, BIG_BET, RANGE_MIN, RANGE_MIN_BIG
from config import RAISE_FREE, RAISE_BET

TABLE = json.load(open("preflop.json"))

def preflop_key(cards):
    (rank0, suit0), (rank1, suit1) = cards

    high = max(rank0, rank1)
    low = min(rank0, rank1)

    if rank0 == rank1:
        key = str(high) + "," + str(low) + ",p"
    elif suit0 == suit1:
        key = str(high) + "," + str(low) + ",s"
    else:
        key = str(high) + "," + str(low) + ",o"
    return key

def equity_range(my_cards, board, trials, min_strength):
    """Return my win chance (0 to 1) against one careful opponent hand."""
    # Step 1: deck without the known cards
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)          # how many board cards are still to come

    # Step 2: simulate
    wins = 0
    for _ in range(trials):
        for _ in range(30):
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

def raise_size(win, pot):
    if win >= ALL_IN_WIN:
        return ALL_IN_AMOUNT
    elif win > POT_WIN:
        return pot
    elif win > HALF_POT_WIN:
        return pot // 2
    return 0

def decide(my_cards, board, pot, to_call, trials=TRIALS, careful=False):
    # Step 1: my win chance
    if board == []:
        win = TABLE[preflop_key(my_cards)]
    elif to_call > 0 and careful:
        if to_call > pot * BIG_BET:
            min_strength = RANGE_MIN_BIG
        else:
            min_strength = RANGE_MIN
        win = equity_range(my_cards, board, trials, min_strength)
    else:
        win = equity(my_cards, board, trials)

    # Step 2: nobody has bet, so checking is free
    if to_call == 0:
        if win > RAISE_FREE:
            return "raise", raise_size(win, pot)
        return "check", 0

    # Step 3: someone has bet
    need = to_call / (pot + to_call)    # pot odds: what I pay / pot after I pay
    if win < need:                      # 1. too expensive? → fold (ALWAYS check this first)
        return "fold", 0
    if win > RAISE_BET:                 # 2. worth paying, and very strong? → raise
        return "raise", raise_size(win, pot)
    return "call", 0                    # 3. worth paying, but not very strong → call

