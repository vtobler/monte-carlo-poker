"""Evaluator: decide how strong a poker hand is."""

# The plan (design first):
# Goal: give every hand a SCORE, so that a better hand always has a higher score.
#       Then one ">" decides who wins.
#
# Block 1 - Counting pattern: how often each rank appears, e.g. [3, 2] = full house
#           -> recognises pair, two pairs, three/four of a kind, full house
# Block 2 - Flush and straight: same suit? five ranks in a row?
# Block 3 - Category: 0 = high card ... 8 = straight flush
# Block 4 - Tiebreakers: the ranks that decide between equal categories (e.g. the kicker)
# Block 5 - Score: (category, tiebreakers) together; straights use only their top card
# Block 6 - Best of 7: try all 21 ways to pick 5 of your 7 cards, keep the best score
# Block 7 - Try it: deal two players and print who wins

from collections import Counter  # a ready-made tool that counts things
from itertools import combinations  # all ways to choose k items from a list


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

# BLOCK 4: TIEBREAKERS
def tiebreakers(cards):
    """Return the ranks in order of importance, e.g. [8, 14, 7, 2] for 8 8 A 7 2."""
    # Step 1: make the piles
    counts = Counter(rank for rank, suit in cards)

    # Step 2: build pairs (pile size, rank) and sort them, biggest first
    groups = []
    for rank, count in counts.items():
        groups.append((count, rank))   # swap: pile size first
    groups.sort(reverse=True)

    # Step 3: keep only the ranks
    result = []
    for count, rank in groups:
        result.append(rank)
    return result

# BLOCK 5: SCORE
def score(cards):
    """Return (category, tiebreakers). A bigger score means a better hand."""
    cat = category(cards)        # e.g. 1
    high = straight_high(cards)  # top card of a straight, or 0
    tb = tiebreakers(cards)

    if high:                     # it's a straight or a straight flush
        return (cat, [high])      # only the top card decides
    return (cat, tb)            # all other hands: the normal tiebreakers

# BLOCK 6: BEST OF 7
def best_score(seven_cards):
    """Try all 21 ways to choose 5 of the 7 cards and return the best score."""
    best = None
    for five in combinations(seven_cards, 5):
        s = score(five)
        if best is None or s > best:
            best = s
    return best

# BLOCK 7: TRY IT OUT
if __name__ == "__main__":
    import random
    from cards import make_deck, deal, cards_to_text

    deck = make_deck()
    random.shuffle(deck)
    me = deal(deck, 2)
    opponent = deal(deck, 2)
    board = deal(deck, 5)

    my_score = best_score(me + board)
    opp_score = best_score(opponent + board)

    print("Board:   ", cards_to_text(board))
    print("Me:      ", cards_to_text(me), "->", my_score)
    print("Opponent:", cards_to_text(opponent), "->", opp_score)

    if my_score > opp_score:
        print("I win!")
    elif my_score < opp_score:
        print("Opponent wins.")
    else:
        print("Split pot.")
    



