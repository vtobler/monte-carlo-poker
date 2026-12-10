"""Sparring: my bot plays heads-up against stronger opponents.

Run:   python sparring.py                 all opponents, 3000 hands each
       python sparring.py 600 Rivale      only the Rival, 600 hands

This file does NOT change my bot. It only calls decide() from bot.py.

CONTENTS
  1. Settings       blinds, stacks, number of hands
  2. Engine         deals cards, runs the betting, pays the winner
  3. MyBot          my bot (decide from bot.py) + the same tracking as captain.py
  4. Opponents      Anchor, Gale (old ones), Mirror, Smart tight / loose, Rival
  5. Match          3000 hands, the same cards twice with swapped seats
  6. Report         table (chips per 100 hands) + where I lose against the Rival
"""

import math
import random
import sys

import bot
from bot import decide, TABLE, preflop_key
from cards import make_deck
from fast7 import score7
from config import AGGRESSION_LIMIT, TRIALS


# ---------------------------------------------------------------------------
# 1. Settings (like Harbor Hold'em, kit 7)
# ---------------------------------------------------------------------------
HANDS = 3000
STACK = 5000          # every hand starts with 5000 chips each (= 100 big blinds)
SMALL_BLIND = 25
BIG_BLIND = 50
MAX_RAISES = 3        # raises allowed per betting round
MIN_RAISE = BIG_BLIND


# ---------------------------------------------------------------------------
# 2. Engine
# ---------------------------------------------------------------------------
# A bot is a class with act(state) -> (action, amount) or (action, amount, reason).
#   action: "fold", "check", "call" or "raise"; amount = chips ON TOP of the call.
# Optional: end_hand(history) is called after every hand (for tracking).
# history = list of (who, street, action, amount, reason), who = "me" or "opp".

def view(history, seat):
    """The history as seen by one seat: "me" for its own actions, "opp" for the other's."""
    return [("me" if who == seat else "opp", street, action, amount, reason)
            for who, street, action, amount, reason in history]


def ask(player, state):
    """Ask a bot for its move. Illegal answers count as check (if allowed) or fold."""
    answer = player.act(state)
    action, amount = answer[0], answer[1]
    reason = answer[2] if len(answer) > 2 else ""
    fallback = ("check", 0, "illegal") if "check" in state["legal"] else ("fold", 0, "illegal")
    if action not in state["legal"]:
        return fallback
    if action == "raise" and not state["min_raise"] <= amount <= state["max_raise"]:
        return fallback
    return action, amount, reason


def betting_round(bots, holes, board, stacks, street_bet, pot, first, street, button, history):
    """One betting round. Returns the seat that folded, or None."""
    raises = 0
    acted = [False, False]
    current = first
    while True:
        other = 1 - current
        if acted[0] and acted[1] and street_bet[0] == street_bet[1]:
            return None
        if stacks[current] == 0:          # all-in: this player cannot act any more
            if acted[other] or stacks[other] == 0:
                return None
            current = other
            continue
        to_call = min(street_bet[other] - street_bet[current], stacks[current])
        max_raise = min(stacks[current] - to_call, stacks[other])
        can_raise = raises < MAX_RAISES and max_raise > 0
        legal = ["check"] if to_call == 0 else ["fold", "call"]
        if can_raise:
            legal.append("raise")
        state = {
            "street": street,
            "hole": holes[current],
            "board": list(board),
            "pot": pot[0],
            "to_call": to_call,
            "my_bet": street_bet[current],
            "opp_bet": street_bet[other],
            "my_stack": stacks[current],
            "opp_stack": stacks[other],
            "legal": legal,
            "min_raise": min(MIN_RAISE, max_raise) if can_raise else 0,
            "max_raise": max_raise if can_raise else 0,
            "button": current == button,
            "history": view(history, current),
        }
        action, amount, reason = ask(bots[current], state)
        history.append((current, street, action, amount, reason))
        if action == "fold":
            return current
        pay = to_call + (amount if action == "raise" else 0)
        stacks[current] -= pay
        street_bet[current] += pay
        pot[0] += pay
        if action == "raise":
            raises += 1
            acted[other] = False
        acted[current] = True
        current = other


def play_hand(bots, deck, button):
    """Play one hand with a fixed deck. Returns (chips won by seat 0, info about the hand)."""
    holes = [deck[0:2], deck[2:4]]
    all_board = deck[4:9]
    stacks = [STACK, STACK]
    history = []
    small, big = button, 1 - button
    stacks[small] -= SMALL_BLIND
    stacks[big] -= BIG_BLIND
    pot = [SMALL_BLIND + BIG_BLIND]
    street_bet = [0, 0]
    street_bet[small], street_bet[big] = SMALL_BLIND, BIG_BLIND

    folder = None
    end_street = "showdown"
    for street, n_cards, first in [("preflop", 0, small), ("flop", 3, big),
                                   ("turn", 4, big), ("river", 5, big)]:
        board = all_board[:n_cards]
        if street != "preflop":
            street_bet = [0, 0]
        if min(stacks) == 0 and street != "preflop":
            continue                      # someone is all-in: just deal the cards
        folder = betting_round(bots, holes, board, stacks, street_bet, pot,
                               first, street, button, history)
        if folder is not None:
            end_street = street
            break

    put_in_0 = STACK - stacks[0]
    if folder is not None:
        result = pot[0] - put_in_0 if folder == 1 else -put_in_0
    else:
        score0 = score7(holes[0] + all_board)
        score1 = score7(holes[1] + all_board)
        if score0 > score1:
            result = pot[0] - put_in_0
        elif score0 < score1:
            result = -put_in_0
        else:
            result = pot[0] / 2 - put_in_0

    for seat in (0, 1):
        if hasattr(bots[seat], "end_hand"):
            bots[seat].end_hand(view(history, seat))

    info = {"folder": folder, "end_street": end_street, "history": history,
            "holes": holes, "board": all_board}
    return result, info


# ---------------------------------------------------------------------------
# 3. My bot: decide() from bot.py, with the same tracking and raise rules as captain.py
# ---------------------------------------------------------------------------
class MyBot:
    def __init__(self, name="Mein Bot", settings=None):
        self.name = name
        self.settings = settings or {}    # other numbers than config.py (for the variants)
        self.turns = 0
        self.opp_bets = 0

    def brain(self, cards, board, pot, to_call, careful):
        """Call decide(). For the variants: use other numbers, then put the old ones back."""
        old = {}
        for name, value in self.settings.items():
            old[name] = getattr(bot, name)
            setattr(bot, name, value)
        try:
            return decide(cards, board, pot, to_call, trials=TRIALS, careful=careful)
        finally:
            for name, value in old.items():
                setattr(bot, name, value)

    def act(self, s):
        to_call = s["to_call"]
        # tracking: only count after the flop (same as captain.py)
        if s["board"] != []:
            self.turns += 1
            if to_call > 0:
                self.opp_bets += 1
        careful = self.turns > 0 and self.opp_bets / self.turns < AGGRESSION_LIMIT

        choice, amount = self.brain(s["hole"], s["board"], s["pot"], to_call, careful)

        if choice == "raise":
            if "raise" in s["legal"]:
                amount = min(amount, s["max_raise"])
                amount = max(amount, s["min_raise"])     # raise 0 -> minimum raise
                return "raise", amount
            if "call" in s["legal"]:
                return "call", 0
            return "check", 0
        if choice in s["legal"]:
            return choice, 0
        if "check" in s["legal"]:
            return "check", 0
        return "fold", 0


# ---------------------------------------------------------------------------
# 4. Opponents
# ---------------------------------------------------------------------------
def legal_amount(s, chips):
    """Cut a raise to the allowed limits."""
    return max(s["min_raise"], min(int(chips), s["max_raise"]))


class Anchor:
    """Old sparring partner (kit 7): only fights with good cards."""
    def __init__(self):
        self.name = "Anchor (alt)"

    def act(self, s):
        (a, _), (b, _) = s["hole"]
        if s["board"] == []:
            strong = a == b or min(a, b) >= 10
        else:
            board_ranks = [rank for rank, suit in s["board"]]
            strong = a in board_ranks or b in board_ranks or a == b
        if strong:
            if "raise" in s["legal"] and random.random() < 0.5:
                return "raise", s["min_raise"]
            return ("call", 0) if "call" in s["legal"] else ("check", 0)
        if "check" in s["legal"]:
            return "check", 0
        if s["to_call"] <= 25:
            return "call", 0
        return "fold", 0


class Gale:
    """Old sparring partner (kit 7): raises big and often."""
    def __init__(self):
        self.name = "Gale (alt)"

    def act(self, s):
        if "raise" in s["legal"] and random.random() < 0.6:
            top = max(s["min_raise"], min(s["max_raise"], 300))
            return "raise", random.randint(s["min_raise"], top)
        return ("call", 0) if "call" in s["legal"] else ("check", 0)


# The Smart variants: my bot with other numbers (only the raise numbers can change,
# because my bot folds and calls purely by pot odds).
TIGHT = {"RAISE_FREE": 0.70, "RAISE_BET": 0.75,
         "HALF_POT_WIN": 0.80, "POT_WIN": 0.88, "ALL_IN_WIN": 0.93}
LOOSE = {"RAISE_FREE": 0.52, "RAISE_BET": 0.57,
         "HALF_POT_WIN": 0.65, "POT_WIN": 0.78, "ALL_IN_WIN": 0.88}


# ---- helpers for the Rival ----
def _strength_list():
    """All 1326 starting hands, as preflop strengths, strongest first."""
    combos = []
    for key, value in TABLE.items():
        count = {"p": 6, "s": 4, "o": 12}[key.split(",")[2]]
        combos += [value] * count
    combos.sort(reverse=True)
    return combos


STRENGTHS = _strength_list()


def top_threshold(fraction):
    """Strength of the weakest hand in the top `fraction` of all hands (e.g. 0.2 = top 20%)."""
    fraction = max(0.05, min(1.0, fraction))
    return STRENGTHS[int(fraction * len(STRENGTHS)) - 1]


def range_equity(my_cards, board, trials, min_strength):
    """My win chance when the opponent only holds hands with preflop strength >= min_strength."""
    known = my_cards + board
    deck = [card for card in make_deck() if card not in known]
    missing = 5 - len(board)
    wins = 0
    for _ in range(trials):
        for _try in range(50):
            random.shuffle(deck)
            if min_strength <= 0 or TABLE[preflop_key(deck[0:2])] >= min_strength:
                break
        full_board = board + deck[2:2 + missing]
        mine = score7(my_cards + full_board)
        theirs = score7(deck[0:2] + full_board)
        if mine > theirs:
            wins += 1
        elif mine == theirs:
            wins += 0.5
    return wins / trials


def has_flush_draw(hole, board):
    """4 cards of one suit (at least one of them mine), before the river."""
    if len(board) >= 5:
        return False
    cards = hole + board
    for suit in "shdc":
        if sum(1 for r, s in cards if s == suit) == 4 and any(s == suit for r, s in hole):
            return True
    return False


def has_straight_draw(hole, board):
    """Open-ended: 4 ranks in a row (with one of my cards), before the river."""
    if len(board) >= 5:
        return False
    ranks = {r for r, s in hole + board}
    if 14 in ranks:
        ranks.add(1)
    mine = {r for r, s in hole} | ({1} if any(r == 14 for r, s in hole) else set())
    for low in range(2, 11):          # low..low+3 in a row, both ends still open
        run = set(range(low, low + 4))
        if run <= ranks and run & mine and low - 1 not in ranks and low + 4 not in ranks:
            return True
    return False


class Rival:
    """What a good team could build with AI in 2 hours.

    - Preflop: strength from the table, opens wide on the button, re-raises strong hands.
    - Reads the opponent: if he raises rarely, his raises mean a strong hand
      (win chance against only his top hands).
    - Monte Carlo + pot odds after the flop.
    - Semi-bluffs with flush and straight draws.
    - Continuation bet: bets the flop after raising preflop.
    - Adapts: the more often the opponent folds, the more it bluffs.
    """
    def __init__(self, trials=300):
        self.name = "Rivale"
        self.trials = trials
        self.my_bets = 6          # my bets/raises that the opponent answered (start: 3 of 6 = 50%)
        self.opp_folds = 3        # ... and how often he folded
        self.pre_chances, self.pre_raises = 10, 3      # opponent preflop: raise rate (start 30%)
        self.post_chances, self.post_raises = 10, 3    # opponent after the flop

    def fold_rate(self):
        return self.opp_folds / self.my_bets

    def opponent_range(self, history):
        """How strong is the opponent? Raises -> only his top hands (his raise rate)."""
        if any(who == "opp" and act == "raise" and st != "preflop" for who, st, act, _, _ in history):
            return top_threshold(self.post_raises / self.post_chances)
        if any(who == "opp" and act == "raise" and st == "preflop" for who, st, act, _, _ in history):
            return top_threshold(self.pre_raises / self.pre_chances)
        return 0

    def act(self, s):
        if s["street"] == "preflop":
            return self.preflop(s)
        return self.postflop(s)

    def preflop(self, s):
        strength = TABLE[preflop_key(s["hole"])]
        to_call, legal = s["to_call"], s["legal"]
        opp_raised = any(who == "opp" and act == "raise" for who, _, act, _, _ in s["history"])
        if not opp_raised:
            if to_call > 0:                                   # button, first to act
                open_limit = 0.42 - 0.15 * (self.fold_rate() - 0.5)
                if strength >= open_limit and "raise" in legal:
                    return "raise", legal_amount(s, 2 * BIG_BLIND), "open"
                return "fold", 0
            if strength >= 0.56 and "raise" in legal:         # big blind after a call
                return "raise", legal_amount(s, 2 * BIG_BLIND), "value"
            return "check", 0

        win = range_equity(s["hole"], [], self.trials, self.opponent_range(s["history"]))
        need = to_call / (s["pot"] + to_call)
        my_raises = sum(1 for who, _, act, _, _ in s["history"] if who == "me" and act == "raise")
        if win >= 0.62 and "raise" in legal:
            if my_raises >= 1:
                return "raise", s["max_raise"], "value"        # 4-bet: all-in
            return "raise", legal_amount(s, s["pot"] + to_call), "value"
        if win >= need + 0.03:
            return "call", 0
        return "fold", 0

    def postflop(self, s):
        hole, board, pot, to_call, legal = s["hole"], s["board"], s["pot"], s["to_call"], s["legal"]
        win = range_equity(hole, board, self.trials, self.opponent_range(s["history"]))
        draw = has_flush_draw(hole, board) or has_straight_draw(hole, board)
        fold_rate = self.fold_rate()
        can_raise = "raise" in legal

        if to_call == 0:
            preflop_raiser = [who for who, st, act, _, _ in s["history"]
                              if st == "preflop" and act == "raise"]
            i_raised_last = preflop_raiser != [] and preflop_raiser[-1] == "me"
            value_limit = 0.62 if fold_rate > 0.4 else 0.56   # he calls a lot -> bet thinner
            if can_raise and win >= 0.85:
                return "raise", legal_amount(s, pot), "value"
            if can_raise and win >= value_limit:
                return "raise", legal_amount(s, pot * 0.6), "value"
            if can_raise and draw and random.random() < 0.7:
                return "raise", legal_amount(s, pot * 0.66), "semi-bluff"
            if (can_raise and s["street"] == "flop" and i_raised_last
                    and random.random() < max(0.3, min(0.9, fold_rate * 1.4))):
                return "raise", legal_amount(s, pot * 0.5), "c-bet"
            if can_raise and random.random() < max(0.0, fold_rate - 0.45):
                return "raise", legal_amount(s, pot * 0.66), "bluff"
            return "check", 0

        need = to_call / (pot + to_call)
        if can_raise and win >= 0.80:
            return "raise", legal_amount(s, pot + to_call), "value"
        if (can_raise and draw and s["street"] == "flop" and fold_rate > 0.35
                and random.random() < 0.35):
            return "raise", legal_amount(s, pot + to_call), "semi-bluff"
        if win >= need or (draw and win + 0.05 >= need):
            return "call", 0
        return "fold", 0

    def end_hand(self, history):
        """Tracking: how often does he fold to my bets? How often does he raise?"""
        for i, (who, street, act, _, _) in enumerate(history):
            if who == "me" and act == "raise":
                answers = [a for w, _, a, _, _ in history[i + 1:] if w == "opp"]
                if answers:
                    self.my_bets += 1
                    if answers[0] == "fold":
                        self.opp_folds += 1
            if who == "opp":
                if street == "preflop":
                    self.pre_chances += 1
                    self.pre_raises += act == "raise"
                else:
                    self.post_chances += 1
                    self.post_raises += act == "raise"


OPPONENTS = {
    "Anchor": lambda: Anchor(),
    "Gale": lambda: Gale(),
    "Spiegel": lambda: MyBot("Spiegel"),
    "Eng": lambda: MyBot("Smart eng", TIGHT),
    "Locker": lambda: MyBot("Smart locker", LOOSE),
    "Rivale": lambda: Rival(),
}


# ---------------------------------------------------------------------------
# 5. Match: every deck is played twice, the second time with swapped seats.
#    So both players get exactly the same cards: less luck in the result.
# ---------------------------------------------------------------------------
def match(me, opponent, hands=HANDS):
    pair_results = []      # my result for each deck (2 hands)
    records = []           # (my seat, chips, info) for every hand
    for i in range(hands // 2):
        deck = make_deck()
        random.shuffle(deck)
        button = i % 2
        first, info1 = play_hand([me, opponent], deck, button)      # I sit in seat 0
        second, info2 = play_hand([opponent, me], deck, button)     # I get his cards & seat
        records.append((0, first, info1))
        records.append((1, -second, info2))
        pair_results.append(first - second)
    return pair_results, records


# ---------------------------------------------------------------------------
# 6. Report
# ---------------------------------------------------------------------------
def per_100(pair_results):
    """Chips per 100 hands, and the 95% uncertainty (+/-)."""
    n = len(pair_results)
    mean = sum(pair_results) / n                     # per deck = per 2 hands
    var = sum((x - mean) ** 2 for x in pair_results) / (n - 1)
    return mean * 50, 1.96 * math.sqrt(var / n) * 50


def where_i_lose(records):
    """Sort every hand into a category and add up my chips."""
    hands = len(records)
    totals, counts = {}, {}
    folded_better = 0
    rival_reasons = {}
    for my_seat, chips, info in records:
        folder, street = info["folder"], info["end_street"]
        if folder == my_seat:
            name = "Ich folde (" + street + ")"
            # what did the Rival do just before I folded?
            his = [r for w, st, a, amt, r in info["history"] if w != my_seat and a == "raise"]
            reason = his[-1] if his else "(nichts)"
            rival_reasons[reason] = rival_reasons.get(reason, 0) + 1
            mine = score7(info["holes"][my_seat] + info["board"])
            his_score = score7(info["holes"][1 - my_seat] + info["board"])
            if mine > his_score:
                folded_better += 1
        elif folder is not None:
            name = "Rivale foldet (" + street + ")"
        else:
            name = "Showdown " + ("gewonnen" if chips > 0 else "verloren" if chips < 0 else "split")
        totals[name] = totals.get(name, 0) + chips
        counts[name] = counts.get(name, 0) + 1

    print("\nWo gewinne / verliere ich gegen den Rivalen?  (Chips pro 100 Hände)")
    print(f"  {'Situation':<28}{'wie oft':>9}{'Chips/100':>12}")
    for name in sorted(totals, key=lambda k: totals[k]):
        print(f"  {name:<28}{counts[name] / hands:>8.0%}{totals[name] / hands * 100:>+12.0f}")
    my_folds = sum(rival_reasons.values())
    print(f"\n  Ich folde in {my_folds / hands:.0%} der Hände. Was der Rivale davor gemacht hat:")
    for reason, n in sorted(rival_reasons.items(), key=lambda x: -x[1]):
        print(f"    {reason:<12} {n / my_folds:>5.0%}")
    print(f"  Bei {folded_better / max(my_folds, 1):.0%} meiner Folds hätte ich am Ende gewonnen.")


if __name__ == "__main__":
    hands = int(sys.argv[1]) if len(sys.argv) > 1 else HANDS
    names = sys.argv[2:] or list(OPPONENTS)
    print(f"{hands} Hände pro Gegner, Blinds {SMALL_BLIND}/{BIG_BLIND}, Stack {STACK}\n")
    print(f"{'Gegner':<16}{'Chips/100':>11}{'BB/100':>9}{'+/- (95%)':>12}")
    for name in names:
        me = MyBot()
        opponent = OPPONENTS[name]()
        pair_results, records = match(me, opponent, hands)
        chips, error = per_100(pair_results)
        print(f"{opponent.name:<16}{chips:>+11.0f}{chips / BIG_BLIND:>+9.1f}{error:>12.0f}", flush=True)
        if name == "Rivale":
            where_i_lose(records)
