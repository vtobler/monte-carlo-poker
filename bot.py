"""Bot brain: decide fold, check, call or raise, and how many chips to raise.

CONTENTS
  1. TABLE          the preflop table, loaded from preflop.json (169 hands, vs 1 opponent)
  2. preflop_key    my 2 cards -> table key, e.g. "14,13,s"
  3. equity_range   my win chance when the (first) opponent only holds strong hands
  4. raise_size     win chance -> chips to raise (all-in / pot / half pot / 0)
  5. decide         the decision: returns (choice, chips)
                    win:  preflop heads-up -> TABLE
                          preflop multi-way -> equity (the table is only for 1 opponent)
                          careful opponent bets -> equity_range
                          otherwise -> equity
                    then: nobody bet -> raise or check
                          someone bet -> fold / raise / call (pot odds)
                          (anti-bluff, if switched on: heads-up flop vs an aggressive
                           opponent, call up to CALL_MARGIN below the pot odds)
  5b. opponents_in_hand  at a table: only count opponents who have not folded
  6. pushfold_move  short stacks: all-in or fold (or call/fold vs an all-in), from pushfold.json
  7. tests          run with: python bot.py  (or python tests.py for all tests)
"""

import json
import random

from cards import make_deck
from fast7 import score7   # fast version of evaluator.best_score (same results)
from equity import equity
from config import TRIALS, OPPONENTS, SURVIVAL, ACTIVE_OPPONENTS
from config import RAISE_FREE, RAISE_BET, RANGE_MIN, RANGE_MIN_BIG, BIG_BET
from config import ALL_IN_WIN, POT_WIN, HALF_POT_WIN, ALL_IN_AMOUNT
from config import LOOSEN_VS_AGGRO, CALL_MARGIN

# 1. the preflop table (and the push/fold chart for short stacks)
TABLE = json.load(open("preflop.json"))
PUSHFOLD = json.load(open("pushfold.json"))   # {"10": {"push": [...keys], "call": [...keys]}, ...}


# 2. my 2 cards -> table key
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


# 3. win chance when the opponent who bet only holds strong hands
def equity_range(my_cards, board, trials, min_strength, opponents=1):
    """Like equity, but opponent 0 (the one who bet) only gets hands >= min_strength.
    Any other opponents get random hands."""
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)

    wins = 0
    for _ in range(trials):
        # reshuffle until opponent 0 has a strong enough hand (max 30 tries)
        for _try in range(30):
            random.shuffle(deck)
            if TABLE[preflop_key(deck[0:2])] >= min_strength:
                break
        opponent_hands = [deck[2 * i: 2 * i + 2] for i in range(opponents)]
        start = 2 * opponents
        full_board = board + deck[start:start + missing]

        my_score = score7(my_cards + full_board)
        best_opp = max(score7(hand + full_board) for hand in opponent_hands)
        if my_score > best_opp:
            wins += 1
        elif my_score == best_opp:
            wins += 0.5
    return wins / trials


# 4. win chance -> chips to raise ON TOP
def raise_size(win, pot, survival=SURVIVAL):
    if win > ALL_IN_WIN and not survival:   # survival mode: never all-in
        return ALL_IN_AMOUNT
    elif win > POT_WIN:
        return pot
    elif win > HALF_POT_WIN:
        return pot // 2
    return 0


# 5. the decision
def decide(my_cards, board, pot, to_call, trials=TRIALS, careful=False, opponents=OPPONENTS,
           aggressive=False):
    # Step 1: my win chance
    if board == [] and opponents == 1:
        win = TABLE[preflop_key(my_cards)]
    elif board == []:
        win = equity(my_cards, board, trials, opponents)
    elif to_call > 0 and careful:
        if to_call > pot * BIG_BET:
            min_strength = RANGE_MIN_BIG
        else:
            min_strength = RANGE_MIN
        win = equity_range(my_cards, board, trials, min_strength, opponents)
    else:
        win = equity(my_cards, board, trials, opponents)

    # Step 2: nobody has bet, so checking is free
    if to_call == 0:
        if win > RAISE_FREE:
            return "raise", raise_size(win, pot)
        return "check", 0

    # Step 3: someone has bet
    need = to_call / (pot + to_call)    # pot odds: what I pay / pot after I pay
    margin = 0                          # anti-bluff: only heads-up, only on the flop, only if switched on
    if LOOSEN_VS_AGGRO and aggressive and opponents == 1 and len(board) == 3:
        margin = CALL_MARGIN
    if win < need - margin:             # 1. too expensive? -> fold (always check this first)
        return "fold", 0
    if win > RAISE_BET:                 # 2. worth paying, and very strong? -> raise
        return "raise", raise_size(win, pot)
    return "call", 0                    # 3. worth paying, but not very strong -> call


# 5b. at a table: how many opponents should decide() simulate?
def opponents_in_hand(still_in, seats=OPPONENTS):
    """still_in: opponents who have not folded yet. seats: opponents at the table.
    Heads-up (seats = 1) always gives 1, so nothing changes there."""
    if not ACTIVE_OPPONENTS:            # switch off -> old behaviour: always all seats
        return seats
    return max(1, min(still_in, seats))


# 6. short stacks: the game-theory push/fold chart (heads-up)
def pushfold_move(my_cards, stack_bb, facing_raise):
    """stack_bb: the smaller stack, in big blinds. facing_raise: did the opponent raise?
    Returns "push" (all-in), "call" or "fold"."""
    stack_bb = max(2, min(25, round(stack_bb)))   # the chart has 2 ... 25 big blinds
    chart = PUSHFOLD[str(stack_bb)]
    key = preflop_key(my_cards)
    if facing_raise:
        if key in chart["call"]:
            return "call"
        return "fold"
    if key in chart["push"]:
        return "push"
    return "fold"


# 7. quick tests (python tests.py has all of them)
if __name__ == "__main__":
    print(preflop_key([(13, "h"), (14, "h")]))                       # 14,13,s
    print(decide([(14, "s"), (14, "h")], [], pot=75, to_call=25))    # ('raise', ...)
    print(decide([(14, "s"), (14, "h")], [], pot=75, to_call=25, opponents=5))
