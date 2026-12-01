# monte-carlo-poker

Estimating poker probabilities with Monte Carlo simulation in Python, built while preparing for the ETH Quant Finance Club's Monte Carlo Cup (algorithmic poker, December 2026).

## Idea

Some probabilities are easy to calculate exactly, others (like the win chance of a poker hand against unknown cards) are not. Monte Carlo simulation estimates them by repeating a random experiment many times and counting how often an event happens.

This project starts with cases where the exact answer is known, to check that the simulation works, and builds up to poker hand equity.

## Warm-up (`warmup.py`)

Three simulations, each compared with the exact probability:

| Event | Exact | How it is derived |
|---|---|---|
| Two dice sum to 7 | 6/36 ≈ 0.1667 | 6 of 36 equally likely outcomes |
| Two cards are a pair | 3/51 ≈ 0.0588 | after the first card, 3 of the 51 remaining match its rank |
| Two cards are suited | 12/51 ≈ 0.2353 | after the first card, 12 of the 51 remaining share its suit |

Example run with 10,000 trials:

```
Dice sum 7:   0.1623   exact: 0.1667
Pocket pair:  0.0586   exact: 0.0588
Suited:       0.2293   exact: 0.2353
```

The estimates get closer to the exact values as the number of trials grows.

## How to run

```
python warmup.py
```

Then enter the number of trials.

## Next steps

- [ ] `cards.py`: deck and dealing
- [ ] `evaluator.py`: compare poker hands
- [ ] `equity.py`: win probability of any hand by simulation
