"""Cards: build a deck, shuffle it and deal cards."""

# The plan (design first):
# - Build the deck once, with a function, so we never repeat that line again (DRY)
# - Shuffle the deck and take cards off the top, like a real dealer
#   (instead of random.sample, so no card can be dealt twice)
# - A small translator from (14, "h") to "A♥"

import random

RANKS = range(2, 15)  # 2 to 14, where 11 = J, 12 = Q, 13 = K, 14 = A
SUITS = "shdc"        # spades, hearts, diamonds, clubs

# Dictionaries (dict): look up a key, get a value, e.g. RANK_NAMES[12] -> "Q"
RANK_NAMES = {11: "J", 12: "Q", 13: "K", 14: "A"}
SUIT_SYMBOLS = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}


# BUILD THE DECK
def make_deck():
    """Return a list of all 52 cards as (rank, suit) tuples."""
    return [(rank, suit) for rank in RANKS for suit in SUITS]


# DEAL THE CARDS
def deal(deck, n):
    """Take n cards off the top of the deck and return them."""
    # deck.pop() removes the last card from the list and gives it back
    return [deck.pop() for _ in range(n)]


# SHOW CARDS AS TEXT
def card_to_text(card):
    """Turn a card like (14, "h") into readable text like "A♥"."""
    rank, suit = card  # unpacks the card into rank and suit
    # Look up the rank; if it's not in the dict (2-10), use the number as text
    return RANK_NAMES.get(rank, str(rank)) + SUIT_SYMBOLS[suit]


def cards_to_text(cards):
    """Turn a list of cards into one line like "A♥ K♠ 7♦"."""
    return " ".join(card_to_text(card) for card in cards)


# TRY IT OUT
if __name__ == "__main__":
    deck = make_deck()
    print("Cards in deck:", len(deck))

    random.shuffle(deck)
    my_hand = deal(deck, 2)
    opponent = deal(deck, 2)
    board = deal(deck, 5)

    print("My hand:      ", cards_to_text(my_hand))
    print("Opponent:     ", cards_to_text(opponent))
    print("Table:        ", cards_to_text(board))
    print("Cards left:   ", len(deck))
