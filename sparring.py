"""Sparring: my bot plays heads-up against stronger opponents.

Run:   python sparring.py                 all opponents, 3000 hands each
       python sparring.py 600 Rivale      only the Rival, 600 hands
       python sparring.py feld            heads-up vs the whole field, 1500 hands per type
       python sparring.py tisch           5-player tables with opponents from the field, 3000 hands
       python sparring.py feld 3000 locker   the same, but "me" = the locker variant

This file does NOT change my bot. It only calls decide() from bot.py.

CONTENTS
  1. Settings       blinds, stacks, number of hands
  2. Engine         deals cards, runs the betting, pays the winner
  3. MyBot          my bot (decide from bot.py) + the same tracking as captain.py
  4. Opponents      Anchor, Gale (old ones), Mirror, Smart tight / loose, Rival
  5. Match          3000 hands, the same cards twice with swapped seats
  6. Report         table (chips per 100 hands) + where I lose against the Rival
  7. Field          50% simple, 30% improved, 20% strong opponents; heads-up and 5-player
                    table; a Guard counts crashes, illegal moves and thinking time
"""

import math
import random
import sys
import time
import traceback
from multiprocessing import Pool

import bot
from bot import decide, TABLE, preflop_key
from cards import make_deck
from equity import equity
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
            "active_opponents": 1,                    # heads-up: always 1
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
    def __init__(self, name="Mein Bot", settings=None, opponents=None, active=False):
        self.name = name
        self.settings = settings or {}    # other numbers than config.py (for the variants)
        self.opponents = opponents        # None = OPPONENTS from config.py (5-player table: 4)
        self.active = active              # True = only count opponents still in the hand
        self.turns = 0
        self.opp_bets = 0

    def brain(self, cards, board, pot, to_call, careful, opponents):
        """Call decide(). For the variants: use other numbers, then put the old ones back."""
        old = {}
        for name, value in self.settings.items():
            old[name] = getattr(bot, name)
            setattr(bot, name, value)
        try:
            if opponents is None:
                return decide(cards, board, pot, to_call, trials=TRIALS, careful=careful)
            return decide(cards, board, pot, to_call, trials=TRIALS, careful=careful,
                          opponents=opponents)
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

        opponents = self.opponents
        if self.active and opponents is not None:           # new: only the ones still in
            opponents = bot.opponents_in_hand(s["active_opponents"], opponents)
        choice, amount = self.brain(s["hole"], s["board"], s["pot"], to_call, careful, opponents)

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


class Shover:
    """Goes all-in in every hand, as soon as it can."""
    def __init__(self):
        self.name = "Shover"

    def act(self, s):
        if "raise" in s["legal"]:
            return "raise", s["max_raise"], "all-in"
        return ("call", 0) if "call" in s["legal"] else ("check", 0)


OPPONENTS = {
    "Shover": lambda: Shover(),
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


def hand_name(key):
    """ "14,13,s" -> "AKs",  "9,9,p" -> "99" """
    letters = {14: "A", 13: "K", 12: "Q", 11: "J", 10: "T"}
    high, low, kind = key.split(",")
    name = letters.get(int(high), high) + letters.get(int(low), low)
    return name if kind == "p" else name + kind


def shover_report(records):
    """With which starting hands do I call the Shover's all-in?"""
    calls, folds = {}, {}          # hand -> how often
    other = 0                      # I folded before his all-in, or I went all-in first
    for my_seat, chips, info in records:
        history = info["history"]
        shoves = [i for i, (who, _, action, _, _) in enumerate(history)
                  if who != my_seat and action == "raise"]
        answers = [action for who, _, action, _, _ in history[shoves[0] + 1:]
                   if who == my_seat] if shoves else []
        if not answers:
            other += 1
            continue
        key = preflop_key(info["holes"][my_seat])
        counter = calls if answers[0] == "call" else folds
        counter[key] = counter.get(key, 0) + 1

    n_calls, n_folds = sum(calls.values()), sum(folds.values())
    print(f"\nGegen das All-in des Shovers: {n_calls} Calls, {n_folds} Folds "
          f"(Call-Quote {n_calls / max(n_calls + n_folds, 1):.0%}). "
          f"Andere Hände (kein All-in gegen mich): {other}")
    by_strength = sorted(set(calls) | set(folds), key=lambda k: -TABLE[k])
    always = [hand_name(k) for k in by_strength if k not in folds]
    never = [hand_name(k) for k in by_strength if k not in calls]
    mixed = [f"{hand_name(k)} {calls[k]}/{calls[k] + folds[k]}"
             for k in by_strength if k in calls and k in folds]
    print("\n  Immer gecallt:\n   ", " ".join(always))
    print("\n  Manchmal gecallt (Calls/Mal gesehen):\n   ", ", ".join(mixed))
    print("\n  Nie gecallt:\n   ", " ".join(never))
    if calls:
        print(f"\n  Schwächste gecallte Hand: {hand_name(min(calls, key=lambda k: TABLE[k]))}")


# ---------------------------------------------------------------------------
# 7. Field simulation: a mix of opponents, like at the Cup (my guess)
# ---------------------------------------------------------------------------
class PotOdds:
    """A simple AI bot: Monte Carlo win chance (vs 1 random hand) + pot odds."""
    def __init__(self, name, raise_at, bet_size, bluff=0.0, trials=200):
        self.name = name
        self.raise_at = raise_at      # raise from this win chance
        self.bet_size = bet_size      # bet this part of the pot
        self.bluff = bluff            # after the flop: bet without a hand this often
        self.trials = trials

    def act(self, s):
        win = equity(s["hole"], s["board"], self.trials)
        legal, pot, to_call = s["legal"], s["pot"], s["to_call"]
        if to_call == 0:
            if "raise" in legal and win > self.raise_at:
                return "raise", legal_amount(s, pot * self.bet_size), "value"
            if "raise" in legal and s["board"] != [] and random.random() < self.bluff:
                return "raise", legal_amount(s, pot * self.bet_size), "bluff"
            return "check", 0
        need = to_call / (pot + to_call)
        if win < need:
            return "fold", 0
        if "raise" in legal and win > self.raise_at + 0.1:
            return "raise", legal_amount(s, (pot + to_call) * self.bet_size), "value"
        return "call", 0


class Station:
    """Calling Station: never raises, never folds."""
    def __init__(self):
        self.name = "Calling Station"

    def act(self, s):
        return ("call", 0) if "call" in s["legal"] else ("check", 0)


# (group, name, weight): 50% simple, 30% small improvements, 20% strong
FIELD = [
    ("einfach", "PotOdds einfach", 0.5 / 3),
    ("einfach", "PotOdds aggressiv", 0.5 / 3),
    ("einfach", "Calling Station", 0.5 / 3),
    ("verbessert", "Smart eng", 0.1),
    ("verbessert", "Smart locker", 0.1),
    ("verbessert", "PotOdds + Bluff", 0.1),
    ("stark", "Rivale", 0.1),
    ("stark", "Spiegel", 0.1),
]


def build(name, opponents=None):
    """Make a new opponent. opponents=4 at the 5-player table (for the copies of my bot)."""
    if name == "PotOdds einfach":
        return PotOdds(name, raise_at=0.70, bet_size=0.5)
    if name == "PotOdds aggressiv":
        return PotOdds(name, raise_at=0.60, bet_size=1.0)
    if name == "Calling Station":
        return Station()
    if name == "Smart eng":
        return MyBot(name, TIGHT, opponents)
    if name == "Smart locker":
        return MyBot(name, LOOSE, opponents)
    if name == "PotOdds + Bluff":
        return PotOdds(name, raise_at=0.65, bet_size=0.66, bluff=0.25)
    if name == "Rivale":
        return Rival()
    if name == "Spiegel":
        return MyBot(name, None, opponents)
    raise ValueError(name)


class Guard:
    """Wraps a bot and counts: decisions, crashes, illegal moves, thinking time."""
    def __init__(self, player):
        self.player = player
        self.name = player.name
        self.stats = {"decisions": 0, "crashes": 0, "illegal": 0, "slow": 0, "max_ms": 0.0,
                      "total_ms": 0.0, "error": ""}

    def act(self, s):
        self.stats["decisions"] += 1
        start = time.perf_counter()
        try:
            answer = self.player.act(s)
        except Exception:
            self.stats["crashes"] += 1
            self.stats["error"] = self.stats["error"] or traceback.format_exc()
            answer = ("fold", 0)
        ms = (time.perf_counter() - start) * 1000
        self.stats["max_ms"] = max(self.stats["max_ms"], ms)
        self.stats["total_ms"] += ms
        self.stats["slow"] += ms > 300                # 0.3 s, the limit of kit 7
        action, amount = answer[0], answer[1]
        if (action not in s["legal"] or not isinstance(amount, int)
                or (action == "raise" and not s["min_raise"] <= amount <= s["max_raise"])):
            self.stats["illegal"] += 1
        return answer

    def end_hand(self, history):
        if hasattr(self.player, "end_hand"):
            self.player.end_hand(history)


def add_stats(total, name, stats):
    """Add up the Guard counts of all runs, per bot name."""
    old = total.setdefault(name, {"decisions": 0, "crashes": 0, "illegal": 0,
                                  "slow": 0, "max_ms": 0.0, "total_ms": 0.0, "error": ""})
    for key in ("decisions", "crashes", "illegal", "slow", "total_ms"):
        old[key] += stats[key]
    old["max_ms"] = max(old["max_ms"], stats["max_ms"])
    old["error"] = old["error"] or stats["error"]


def print_checks(total):
    print(f"\nKontrolle: {'Bot':<18}{'Entscheid.':>11}{'Abstürze':>10}{'ungültig':>10}"
          f"{'Ø ms':>7}{'max ms':>8}{'> 0.3 s':>9}")
    for name, st in total.items():
        print(f"           {name:<18}{st['decisions']:>11}{st['crashes']:>10}{st['illegal']:>10}"
              f"{st['total_ms'] / max(st['decisions'], 1):>7.1f}{st['max_ms']:>8.0f}{st['slow']:>9}")
    for name, st in total.items():
        if st["error"]:
            print(f"\nErster Absturz von {name}:\n{st['error']}")


def summary(values):
    """Chips per 100 hands and the 95% uncertainty, from one result per hand."""
    n = len(values)
    mean = sum(values) / n
    var = sum((x - mean) ** 2 for x in values) / (n - 1)
    return mean * 100, 1.96 * math.sqrt(var / n) * 100


# ---- heads-up against every type of the field ----
def hero(kind, opponents=None):
    """Who plays as "me": my bot as it is, or the locker variant (for comparing)."""
    if kind == "locker":
        return MyBot("Held: locker", LOOSE, opponents)
    if kind == "aktiv":
        return MyBot("Mein Bot (aktiv)", None, opponents, active=True)
    if kind == "locker-aktiv":
        return MyBot("Held: locker (aktiv)", LOOSE, opponents, active=True)
    return MyBot("Mein Bot", None, opponents)


def field_worker(job):
    """One heads-up match (runs in its own process, so all types play at the same time)."""
    name, hands, kind = job
    me, opponent = Guard(hero(kind)), Guard(build(name))
    pair_results, _ = match(me, opponent, hands)
    return name, pair_results, me.stats, opponent.stats


def run_field(hands_per_type, kind="normal"):
    print(f"FELD heads-up: {hands_per_type} Hände pro Gegnertyp, Held: {kind}\n")
    with Pool() as pool:
        results = pool.map(field_worker, [(name, hands_per_type, kind) for _, name, _ in FIELD])
    checks = {}
    print(f"{'Gruppe':<12}{'Gegner':<19}{'Gewicht':>8}{'Chips/100':>11}{'BB/100':>9}{'+/- (95%)':>11}")
    groups = {}
    for (group, name, weight), (_, pairs, my_stats, opp_stats) in zip(FIELD, results):
        chips, error = per_100(pairs)
        print(f"{group:<12}{name:<19}{weight:>8.0%}{chips:>+11.0f}{chips / BIG_BLIND:>+9.1f}{error:>11.0f}")
        groups.setdefault(group, []).append((weight, chips, error))
        add_stats(checks, "Held (" + kind + ")", my_stats)
        add_stats(checks, name, opp_stats)

    # average weighted by how often each type appears (uncertainties add like this, too)
    print()
    for label, rows in list(groups.items()) + [("FELD gesamt", sum(groups.values(), []))]:
        total_weight = sum(w for w, _, _ in rows)
        chips = sum(w * c for w, c, _ in rows) / total_weight
        error = math.sqrt(sum((w * e) ** 2 for w, _, e in rows)) / total_weight
        print(f"{'Durchschnitt ' + label:<39}{chips:>+11.0f}{chips / BIG_BLIND:>+9.1f}{error:>11.0f}")
    print_checks(checks)


# ---- 5-player table ----
def play_table_hand(bots, button):
    """One hand at a table with len(bots) players. Returns the chips each seat won."""
    n = len(bots)
    deck = make_deck()
    random.shuffle(deck)
    holes = [deck[2 * i: 2 * i + 2] for i in range(n)]
    all_board = deck[2 * n: 2 * n + 5]
    stacks = [STACK] * n
    folded = [False] * n
    history = []
    pot = 0
    small, big = (button + 1) % n, (button + 2) % n
    street_bet = [0] * n
    for seat, blind in ((small, SMALL_BLIND), (big, BIG_BLIND)):
        stacks[seat] -= blind
        street_bet[seat] = blind
        pot += blind

    for street, n_cards in (("preflop", 0), ("flop", 3), ("turn", 4), ("river", 5)):
        board = all_board[:n_cards]
        if street != "preflop":
            street_bet = [0] * n
            if sum(1 for i in range(n) if not folded[i] and stacks[i] > 0) <= 1:
                continue                  # (almost) everyone all-in: just deal the cards
        current = (big + 1) % n if street == "preflop" else (button + 1) % n
        acted = [False] * n
        raises = 0
        while True:
            alive = [i for i in range(n) if not folded[i]]
            top = max(street_bet)
            waiting = [i for i in alive if stacks[i] > 0 and (not acted[i] or street_bet[i] < top)]
            if len(alive) == 1 or not waiting:
                break
            if current not in waiting:
                current = (current + 1) % n
                continue
            to_call = min(top - street_bet[current], stacks[current])
            others = [i for i in alive if i != current]
            max_raise = min(stacks[current] - to_call,
                            max(stacks[i] + street_bet[i] - top for i in others))
            can_raise = raises < MAX_RAISES and max_raise > 0
            legal = ["check"] if to_call == 0 else ["fold", "call"]
            if can_raise:
                legal.append("raise")
            state = {
                "street": street, "hole": holes[current], "board": list(board), "pot": pot,
                "to_call": to_call, "my_bet": street_bet[current], "opp_bet": top,
                "my_stack": stacks[current], "opp_stack": max(stacks[i] for i in others),
                "legal": legal, "min_raise": min(MIN_RAISE, max_raise) if can_raise else 0,
                "max_raise": max_raise if can_raise else 0, "button": current == button,
                "history": view(history, current),
                "active_opponents": len(others),      # opponents who have not folded
            }
            action, amount, reason = ask(bots[current], state)
            history.append((current, street, action, amount, reason))
            if action == "fold":
                folded[current] = True
            else:
                pay = to_call + (amount if action == "raise" else 0)
                stacks[current] -= pay
                street_bet[current] += pay
                pot += pay
                if action == "raise":
                    raises += 1
                    acted = [False] * n
            acted[current] = True
            current = (current + 1) % n
        if sum(not f for f in folded) == 1:
            break

    alive = [i for i in range(n) if not folded[i]]
    result = [-(STACK - stacks[i]) for i in range(n)]
    if len(alive) == 1:
        winners = alive
    else:
        scores = {i: score7(holes[i] + all_board) for i in alive}
        best = max(scores.values())
        winners = [i for i in alive if scores[i] == best]
    for i in winners:
        result[i] += pot / len(winners)
    for seat in range(n):
        if hasattr(bots[seat], "end_hand"):
            bots[seat].end_hand(view(history, seat))
    return result


def table_worker(job):
    """One table: me + 4 opponents drawn from the field, random seats, `hands` hands."""
    seed, hands, kind = job
    random.seed(seed)
    names = random.choices([n for _, n, _ in FIELD], weights=[w for _, _, w in FIELD], k=4)
    players = [Guard(hero(kind, opponents=4))] + [Guard(build(n, opponents=4)) for n in names]
    random.shuffle(players)
    chips = {}
    for h in range(hands):
        result = play_table_hand(players, button=h % 5)
        assert abs(sum(result)) < 1e-6, "chips not conserved"
        for player, won in zip(players, result):
            chips.setdefault(player.name, []).append(won)
    return chips, [(p.name, p.stats) for p in players]


def run_table(hands, kind="normal", per_table=50):
    print(f"5-SPIELER-TISCH: {hands} Hände, alle {per_table} Hände ein neuer Tisch "
          f"(4 Gegner zufällig aus dem Feld), Held: {kind}\n")
    random.seed(2026)      # fixed start: every run plays at the same tables (fair before/after)
    jobs = [(random.randrange(10 ** 9), per_table, kind) for _ in range(hands // per_table)]
    with Pool() as pool:
        results = pool.map(table_worker, jobs)
    chips, checks = {}, {}
    for table_chips, table_stats in results:
        for name, values in table_chips.items():
            chips.setdefault(name, []).extend(values)
        for name, stats in table_stats:
            add_stats(checks, name, stats)
    print(f"{'Spieler':<19}{'Sitz-Hände':>11}{'Chips/100':>11}{'BB/100':>9}{'+/- (95%)':>11}")
    for name in sorted(chips, key=lambda k: -summary(chips[k])[0]):
        value, error = summary(chips[name])
        mark = "  <-- ich" if name.startswith(("Mein Bot", "Held")) else ""
        print(f"{name:<19}{len(chips[name]):>11}{value:>+11.0f}{value / BIG_BLIND:>+9.1f}{error:>11.0f}{mark}")
    print_checks(checks)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] in ("feld", "tisch"):
    count = int(sys.argv[2]) if len(sys.argv) > 2 else (1500 if sys.argv[1] == "feld" else 3000)
    kind = sys.argv[3] if len(sys.argv) > 3 else "normal"       # normal, locker, aktiv, locker-aktiv
    if sys.argv[1] == "feld":
        run_field(count, kind)
    else:
        run_table(count, kind)
elif __name__ == "__main__":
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
        if name == "Shover":
            shover_report(records)
