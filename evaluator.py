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

# BLOCK 3: CATEGORY
def category(cards):
    """Return the hand category: 0 = high card ... 8 = straight flush."""
    pattern = count_pattern(cards)
    flush = is_flush(cards)
    high = straight_high(cards)   # 0 means: no straight

    if flush and high:
        return 8   # straight flush   
    if pattern == [4, 1]:
        return 7   # four of a kind
    if pattern == [3, 2]:
        return 6   # full house
    if flush:
        return 5   # flush
    if high:
        return 4   # straight
    if pattern == [3, 1, 1]:
        return 3   # three of a kind
    if pattern == [2, 2, 1]:
        return 2   # two pairs
    if pattern == [2, 1, 1, 1]:
        return 1   # one pair
    return 0       # high card


# TRY IT OUT
if __name__ == "__main__":
    tests = {
        "straight flush":  [(5, "h"), (6, "h"), (7, "h"), (8, "h"), (9, "h")],
        "four of a kind":  [(7, "s"), (7, "h"), (7, "d"), (7, "c"), (13, "s")],
        "full house":      [(8, "s"), (8, "h"), (8, "d"), (13, "h"), (13, "c")],
        "flush":           [(13, "d"), (10, "d"), (8, "d"), (4, "d"), (2, "d")],
        "straight":        [(6, "s"), (7, "h"), (8, "d"), (9, "c"), (10, "s")],
        "A-2-3-4-5":       [(14, "c"), (2, "d"), (3, "h"), (4, "s"), (5, "c")],
        "three of a kind": [(5, "s"), (5, "h"), (5, "d"), (14, "c"), (9, "s")],
        "two pairs":       [(13, "s"), (13, "d"), (4, "s"), (4, "h"), (11, "c")],
        "one pair":        [(14, "s"), (14, "d"), (13, "h"), (7, "c"), (2, "s")],
        "high card":       [(14, "c"), (11, "d"), (8, "s"), (5, "h"), (3, "c")],
    }
    for name, cards in tests.items():
        print(name, "->", category(cards))
