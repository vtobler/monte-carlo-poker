"""Fast best-of-7 hand score: same results as evaluator.best_score, about 10x faster."""
from collections import Counter

def _straight_high(ranks_set):
    rs = set(ranks_set)
    if 14 in rs:
        rs.add(1)
    for top in range(14, 4, -1):
        if all((top - k) in rs for k in range(5)):
            return top
    return 0

def score7(cards):
    ranks = [r for r, s in cards]
    suits = Counter(s for r, s in cards)
    flush_suit = None
    for s, n in suits.items():
        if n >= 5:
            flush_suit = s
    if flush_suit:
        fr = sorted((r for r, s in cards if s == flush_suit), reverse=True)
        sh = _straight_high(fr)
        if sh:
            return (8, [sh])
    cnt = Counter(ranks)
    groups = sorted(((n, r) for r, n in cnt.items()), reverse=True)
    if groups[0][0] == 4:
        quad = groups[0][1]
        kicker = max(r for r in ranks if r != quad)
        return (7, [quad, kicker])
    trips = sorted([r for r, n in cnt.items() if n == 3], reverse=True)
    pairs = sorted([r for r, n in cnt.items() if n == 2], reverse=True)
    if trips and (len(trips) > 1 or pairs):
        t = trips[0]
        p = max(trips[1:] + pairs)
        return (6, [t, p])
    if flush_suit:
        fr = sorted((r for r, s in cards if s == flush_suit), reverse=True)[:5]
        return (5, fr)
    sh = _straight_high(ranks)
    if sh:
        return (4, [sh])
    if trips:
        t = trips[0]
        ks = sorted((r for r in ranks if r != t), reverse=True)[:2]
        return (3, [t] + ks)
    if len(pairs) >= 2:
        p1, p2 = pairs[0], pairs[1]
        k = max(r for r in ranks if r != p1 and r != p2)
        return (2, [p1, p2, k])
    if pairs:
        p = pairs[0]
        ks = sorted((r for r in ranks if r != p), reverse=True)[:3]
        return (1, [p] + ks)
    return (0, sorted(ranks, reverse=True)[:5])
