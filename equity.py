"""Equity: estimate the win chance of a hand by Monte Carlo simulation."""

# The plan (design first):
# Goal: how often do my 2 cards win against ONE random opponent hand?
# Step 1 - Build a deck WITHOUT the cards I already know (my cards + the board)
# Step 2 - Repeat many times:
#          shuffle, give the opponent 2 cards, fill the board up to 5 cards,
#          compare best_score of me and the opponent, count wins (a tie = half a win)
# Step 3 - Win chance = wins / trials

import random
from cards import make_deck
from evaluator import best_score


def equity(my_cards, board, trials):
    """Return my win chance (0 to 1) against one random opponent hand."""
    # Step 1: deck without the known cards
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)          # how many board cards are still to come

    # Step 2: simulate
    wins = 0
    for _ in range(trials):
        random.shuffle(deck)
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


if __name__ == "__main__":
    print("A♠ A♥ preflop:", equity([(14, "s"), (14, "h")], [], 1000))
    print("7♣ 2♦ preflop:", equity([(7, "c"), (2, "d")], [], 1000))
    print("K♥ 9♣ on Q♣ 5♣ 8♥ 8♠:",
          equity([(13, "h"), (9, "c")], [(12, "c"), (5, "c"), (8, "h"), (8, "s")], 1000))
