# Bot settings

RAISE_FREE = 0.6      # raise when nobody has bet
RAISE_BET = 0.65       # raise when someone has bet
ALL_IN_WIN = 0.9      # from this win chance: all-in
POT_WIN = 0.85         # from this win chance: raise the pot
HALF_POT_WIN = 0.75    # from this win chance: raise half the pot
ALL_IN_AMOUNT = 10000   # "as much as possible"
TRIALS = 50         # trials per decision in the game
TABLE_TRIALS = 10000    # trials for the preflop table

# Ranges (reading the opponent)
AGGRESSION_LIMIT = 0.5   # below this, the opponent counts as "careful"
RANGE_MIN = 0.5          # careful opponent bets: only give him hands >= this
RANGE_MIN_BIG = 0.55     # careful opponent bets BIG: only hands >= this
BIG_BET = 0.33           # a bet counts as "big" if to_call > pot * this

# Ranges (reading the opponent)
AGGRESSION_LIMIT = 0.5   # below this, the opponent counts as "careful"
RANGE_MIN = 0.5          # careful opponent bets: only give him hands >= this
RANGE_MIN_BIG = 0.55     # careful opponent bets BIG: only hands >= this
BIG_BET = 0.33           # a bet counts as "big" if to_call > pot * this