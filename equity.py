"""Equity: estimate the win chance of a hand by Monte Carlo simulation."""

# The plan (design first):
# Goal: how often do my 2 cards win against one or more random opponent hands?
# Step 1 - Build a deck WITHOUT the cards I already know (my cards + the board)
# Step 2 - Repeat many times:
#          shuffle, give each opponent 2 cards, fill the board up to 5 cards,
#          I win only if I beat the BEST opponent (a tie = half a win)
# Step 3 - Win chance = wins / trials

import random
from cards import make_deck
from fast7 import score7   # fast version of evaluator.best_score (same results)


def equity(my_cards, board, trials, opponents=1):
    """Return my win chance (0 to 1) against `opponents` random opponent hands."""
    # Step 1: deck without the known cards
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)              # how many board cards are still to come

    # Step 2: simulate
    wins = 0
    for _ in range(trials):
        random.shuffle(deck)
        # opponent 0 gets deck[0:2], opponent 1 gets deck[2:4], ...
        opponent_hands = [deck[2 * i: 2 * i + 2] for i in range(opponents)]
        start = 2 * opponents                     # the board starts after all opponents
        full_board = board + deck[start:start + missing]

        my_score = score7(my_cards + full_board)
        best_opp = max(score7(hand + full_board) for hand in opponent_hands)
        if my_score > best_opp:
            wins += 1
        elif my_score == best_opp:
            wins += 0.5               # a split pot counts as half a win

    # Step 3: the win chance
    return wins / trials


if __name__ == "__main__":
    aa = [(14, "s"), (14, "h")]
    print("A♠ A♥ vs 1 opponent: ", equity(aa, [], 2000))
    print("A♠ A♥ vs 5 opponents:", equity(aa, [], 2000, opponents=5))
