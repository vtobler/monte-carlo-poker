"""Evaluator: decide how strong a poker hand is."""

# The plan (design first):
# Goal: give every hand a SCORE, so that a better hand always has a higher score.
#       Then one ">" decides who wins.
#
# Block 1 - Counting pattern: how often each rank appears, e.g. [3, 2] = full house
#           -> recognises pair, two pairs, three/four of a kind, full house
# Block 2 - Flush and straight: same suit? five ranks in a row?
# Block 3 - The score: (category, tiebreakers)
#           category: 0 = high card ... 8 = straight flush
#           tiebreakers: the ranks that decide between equal hands (e.g. the kicker)
# Block 4 - Best of 7: try all 21 ways to pick 5 of your 7 cards, keep the best score
# Block 5 - Try it: compare two hands and print who wins

from collections import Counter  # a ready-made tool that counts things


# BLOCK 1: COUNTING PATTERN
def count_pattern(cards):
    """Return how often the ranks appear, biggest group first, e.g. [3, 2] for a full house."""
    counts = Counter(rank for rank, suit in cards)  # e.g. {13: 2, 4: 2, 11: 1}
    return sorted(counts.values(), reverse=True)    # e.g. [2, 2, 1]


# TRY IT OUT
if __name__ == "__main__":
    examples = {
        "full house": [(8, "s"), (8, "h"), (8, "d"), (13, "h"), (13, "c")],
        "two pairs":  [(13, "s"), (13, "d"), (4, "s"), (4, "h"), (11, "c")],
        "one pair":   [(14, "s"), (14, "d"), (13, "h"), (7, "c"), (2, "s")],
        "nothing":    [(14, "c"), (11, "d"), (8, "s"), (5, "h"), (3, "c")],
    }
    for name, cards in examples.items():
        print(name, "->", count_pattern(cards))
