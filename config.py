"""Bot settings: change the numbers here, not in the code!"""

# --- Format of the game (set these on Friday!) ---
OPPONENTS = 1            # how many opponents are in the hand (1 = heads-up)
SURVIVAL = False         # True = tournament where busting is fatal: never go all-in
ACTIVE_OPPONENTS = True  # True = at a table, only count opponents still in the hand (heads-up: no change)

# --- Monte Carlo trials ---
TRIALS = 500            # trials per decision (depends on the time limit! check with tests.py)
TABLE_TRIALS = 2000      # trials per hand for the preflop table (precompute.py)

# --- When to raise (win chance from 0 to 1) ---
RAISE_FREE = 0.52        # raise when nobody has bet          (before "locker": 0.6)
RAISE_BET = 0.57         # raise when someone has bet         (before: 0.65)

# --- How much to raise ---
ALL_IN_WIN = 0.88        # from this win chance: all-in (not in survival mode)   (before: 0.9)
POT_WIN = 0.78           # from this win chance: raise the whole pot             (before: 0.85)
HALF_POT_WIN = 0.65      # from this win chance: raise half the pot              (before: 0.75)
ALL_IN_AMOUNT = 10000    # "as much as possible" (the translator cuts it to the limit)

# --- Reading the opponent ---
AGGRESSION_LIMIT = 0.5   # below this, the opponent counts as "careful"
RANGE_MIN = 0.5          # careful opponent bets: his hands are at least this strong
RANGE_MIN_BIG = 0.55     # careful opponent bets big: at least this strong
BIG_BET = 0.33           # a bet is big if to_call > pot * this

# --- Anti-bluff (heads-up only, flop only) ---
LOOSEN_VS_AGGRO = False  # True = vs an aggressive opponent, call a bit more often on the flop
AGGRO_LIMIT = 0.6        # above this aggression, the opponent counts as "aggressive"
CALL_MARGIN = 0.05       # then: call even if my win chance is up to 5% below the pot odds

# --- Short stacks (push/fold chart) ---
USE_PUSHFOLD = False     # True = use the push/fold chart when stacks are short (tournaments)
SHORT_STACK_BB = 12      # at or below this many big blinds (preflop): use the push/fold chart
