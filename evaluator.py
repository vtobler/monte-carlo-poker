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

# BLOCK 2: FLUSH AND STRAIGHT
def is_flush(cards):
    """True if all 5 cards have the same suit."""
    suits = [suit for rank, suit in cards]  # e.g. ["d", "d", "d", "d", "d"]
    return len(set(suits)) == 1             # set() removes duplicates; 1 left = all the same


def straight_high(cards):
    """Return the top rank of a straight (e.g. 10 for 6-7-8-9-10), or 0 if it is not a straight."""
    ranks = sorted(set(rank for rank, suit in cards), reverse=True)  # different ranks, biggest first
    if len(ranks) != 5:
        return 0                 # a rank appears twice, so it can't be a straight
    if ranks[0] - ranks[4] == 4:
        return ranks[0]          # highest - lowest = 4 means no gaps, e.g. 10 9 8 7 6
    if ranks == [14, 5, 4, 3, 2]:
        return 5                 # A-2-3-4-5: the ace counts as 1, so the top card is the 5
    return 0


# TRY IT OUT
if __name__ == "__main__":
    tests = {
        "full house":  [(8, "s"), (8, "h"), (8, "d"), (13, "h"), (13, "c")],
        "two pairs":   [(13, "s"), (13, "d"), (4, "s"), (4, "h"), (11, "c")],
        "flush":       [(13, "d"), (10, "d"), (8, "d"), (4, "d"), (2, "d")],
        "straight":    [(6, "s"), (7, "h"), (8, "d"), (9, "c"), (10, "s")],
        "A-2-3-4-5":   [(14, "c"), (2, "d"), (3, "h"), (4, "s"), (5, "c")],
        "no straight": [(12, "c"), (13, "d"), (14, "s"), (2, "h"), (3, "c")],
    }
    for name, cards in tests.items():
        print(name, "| pattern:", count_pattern(cards),
              "| flush:", is_flush(cards),
              "| straight high:", straight_high(cards))
