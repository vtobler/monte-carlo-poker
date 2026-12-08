"""Bot: decide fold, check, call or raise from win chance and pot odds."""

# The plan (design first):
# Step 1 - Ask equity.py: what is my win chance?
# Step 2 - Nobody has bet (to_call = 0): checking is free, never fold.
#          Strong hand -> raise, otherwise -> check
# Step 3 - Someone has bet: compare win chance with pot odds
#          win chance < pot odds -> fold
#          very strong           -> raise
#          otherwise             -> call

from equity import equity


def decide(my_cards, board, pot, to_call, trials=1000):
    """Return "fold", "check", "call" or "raise"."""
    # Step 1: my win chance
    win = equity(my_cards, board, trials)

    # Step 2: nobody has bet, so checking is free
    if to_call == 0:
        if win > 0.6:
            return "raise", win
        return "check", win

    # Step 3: someone has bet, so compare with the pot odds
    need = to_call / (pot + to_call)   # what I pay / pot after I pay
    if win < need:
        return "fold", win
    if win > 0.65:
        return "raise", win
    return "call", win


def raise_size(win, pot):
    # rules: all-in / pot / half the pot / minimum (0)
    if win > 0.9:
        return 10000
    if win > 0.85:
        return pot
    if win > 0.75 :
        return pot // 2
    return 0

if __name__ == "__main__":
    print(decide([(14, "s"), (14, "h")], [], pot=3, to_call=1))
    print(decide([(7, "c"), (2, "d")], [(13, "s"), (13, "h"), (9, "d")], pot=10, to_call=10))
    print(decide([(13, "h"), (9, "c")], [(12, "c"), (5, "c"), (8, "h"), (8, "s")], pot=4, to_call=1))
    print(decide([(6, "d"), (4, "h")], [(14, "c"), (11, "s"), (2, "d")], pot=6, to_call=0))
