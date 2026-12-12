# monte-carlo-poker

A No-Limit Texas Hold'em bot in Python (heads-up by default), built on Monte Carlo simulation. I wrote it while preparing for the ETH Quant Finance Club's Monte Carlo Cup (algorithmic poker, December 2026), starting from zero poker and almost zero Python.

## Idea

Some probabilities are easy to calculate exactly; others, like the win chance of a poker hand against unknown cards, are not. Monte Carlo simulation estimates them by repeating a random experiment many times and counting how often an event happens. The error shrinks roughly like 1/√n, so 4x more trials halve the noise.

The project starts with cases where the exact answer is known (to check the simulation), then builds up to hand equity and a full decision-making bot.

## How the bot decides

1. **Win chance (equity)**
   - Preflop: looked up in a precomputed table of all 169 starting hands (`preflop.json`, 2,000–10,000 trials per hand).
   - After the flop: Monte Carlo simulation against random opponent hands (500 trials per decision), against one or more opponents.
   - Against a *careful* opponent who bets: the simulation only gives him strong hands (a simple range model).
2. **Decision**
   - Nobody has bet: raise with a strong hand, otherwise check.
   - Someone has bet: compare the win chance with the pot odds (`to_call / (pot + to_call)`): fold, call or raise.
3. **Raise size**: all-in, pot, half pot or the minimum, depending on the win chance, always cut to the legal limits.
4. **Opponent tracking**: counts how often the opponent bets after the flop. Below a threshold, he counts as careful, and his bets are read as strength.
5. **Short stacks (optional)**: a push/fold chart for 2–25 big blinds, computed as a game-theory equilibrium (both players repeatedly best-respond to each other until neither can improve). Off by default.

All tunable numbers live in `config.py`, including switches for the game format: number of opponents, a "survival mode" without all-ins (for tournaments), and the push/fold chart.

## Files

| File | What it does |
| --- | --- |
| `warmup.py` | dice and card simulations compared with exact probabilities |
| `cards.py` | deck and dealing |
| `evaluator.py` | scores 5-card hands and finds the best 5 of 7 (the readable reference version) |
| `fast7.py` | a faster best-of-7 scorer with identical results (about 7–10x faster), used in the simulations |
| `equity.py` | win chance by Monte Carlo, vs one or more opponents |
| `precompute.py` | builds the preflop table and saves it to `preflop.json` |
| `pushfold.json` | the push/fold chart for short stacks |
| `bot.py` | the brain: table lookup, range equity, decision, raise size, push/fold |
| `config.py` | all settings in one place |
| `tests.py` | checks every part of the bot and measures the time per decision |
| `sparring.py` | a small game engine with practice opponents to compare versions of the bot |

The bot plugs into a game through a small "translator" file that converts the game's format (cards, money, answers) into the bot's format.

## How to run

```
python precompute.py   # once: builds preflop.json (a few minutes)
python tests.py        # checks everything, prints OK / FAIL and the speed
python warmup.py       # the original warm-up simulations
```

## Warm-up results (`warmup.py`, 10,000 trials)

| Event | Simulated | Exact | How it is derived |
| --- | --- | --- | --- |
| Two dice sum to 7 | 0.1623 | 6/36 ≈ 0.1667 | 6 of 36 equally likely outcomes |
| Two cards are a pair | 0.0586 | 3/51 ≈ 0.0588 | after the first card, 3 of the 51 remaining match its rank |
| Two cards are suited | 0.2293 | 12/51 ≈ 0.2353 | after the first card, 12 of the 51 remaining share its suit |

## What I tested (and what didn't work)

Results are against practice opponents written for training (a tight bot, an aggressive bot, and earlier versions of my own bot), not against real players.

- Bigger raises with strong hands clearly increased winnings against both practice opponents.
- The range model plus opponent tracking beat the previous version of the bot head-to-head in every test.
- Bluffing (always, and only against opponents who fold a lot) and a simple one-step look-ahead did **not** give a clear improvement, so they are not in the bot.
- The push/fold chart beat the normal bot head-to-head at 10 big blinds in 2 of 3 runs, but did worse against a very aggressive opponent, so it is off by default.
- The fast evaluator gave identical results to the original on 50,000 random hands; a decision with 500 trials takes about 0.04 s on my laptop on battery.
- Results over a few hundred hands are noisy; tests compared versions on the same cards to reduce luck.

## Progress

To see how much the bot improved during the week, I compared an old version with the current one in my own sparring simulation (`sparring.py`: heads-up, 100 big blinds deep, every deck played twice with the seats swapped to reduce luck).

- **Old version** (8 Dec, commit `b66f6cf`): Monte Carlo equity with 50 trials per decision, always the minimum raise.
- **Current version** (`main`, commit `c8c2d1e`).

| Test | Old | New |
| --- | --- | --- |
| Mixed field (50 % simple, 30 % improved, 20 % strong bots; 3,000 hands per opponent) | −235 ± 17 BB/100 | +360 ± 24 BB/100 |
| Head-to-head (3,000 hands) | | new beats old by +560 ± 72 BB/100 |

BB/100 = big blinds won per 100 hands; ± is a 95 % range.

Main reasons for the improvement: bet sizing (`raise_size`), the preflop table, opponent tracking, and more Monte Carlo trials thanks to the fast evaluator.

Note: the opponents are my own sparring bots, not real competitors.

## How this was built

I started on 1 December 2026 with no poker knowledge and almost no Python. I used Claude
(an AI model) as a tutor: it explained what I did not know yet, and I typed the code myself,
step by step. That covers the core of this project: `warmup.py`, `cards.py`, `evaluator.py`,
`equity.py`, `precompute.py`, `bot.py`, `config.py`, `fast7.py` and `tests.py`
(commits from 1 to 10 December, midday).

In the last evening and morning before the cup I worked faster with Claude Code, which wrote
the code at my direction while I decided what to test and what to keep: `sparring.py`, the
tuned raise numbers, `ACTIVE_OPPONENTS`, `MIX_SIZES`, the 100,000-trial preflop table and the
notes `CLAUDE.md` and `ERKLAERBLATT.md`. These commits are marked "Co-Authored-By: Claude".

The cup itself, played as a team, is documented in
[monte-carlo-cup](https://github.com/vtobler/monte-carlo-cup).

## Next steps

- Counterfactual Regret Minimisation (CFR) on Kuhn poker, the algorithm behind Libratus and Pluribus
- Better opponent models: ranges that narrow with every bet across the streets
