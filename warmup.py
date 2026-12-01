"""Warm-up: estimate probabilities by simulation and compare with the exact answer."""
import random  # like #include <random> in C++


def simulate_dice_seven(trials):
    """Roll two dice "trials" times and return the share of rolls that sum to 7."""
    hits = 0
    for _ in range(trials):
        if random.randint(1, 6) + random.randint(1, 6) == 7:
            hits += 1
    return hits / trials


def simulate_pocket_pair(trials):
    """Deal 2 cards "trials" times and return the share that are a pair."""
    # deck = { (r, s) | r in {2, ..., 14}, s in {spades, hearts, diamonds, clubs} }
    deck = [(rank, suit) for rank in range(2, 15) for suit in "shdc"]
    hits = 0
    for _ in range(trials):
        card1, card2 = random.sample(deck, 2)
        if card1[0] == card2[0]:
            hits += 1
    return hits / trials


def simulate_suited(trials):
    """Deal 2 cards "trials" times and return the share that are suited."""
    deck = [(rank, suit) for rank in range(2, 15) for suit in "shdc"]
    hits = 0
    for _ in range(trials):
        card1, card2 = random.sample(deck, 2)
        if card1[1] == card2[1]:
            hits += 1
    return hits / trials


if __name__ == "__main__":
    trials = int(input("How many trials? "))

    print("Dice sum 7:  ", simulate_dice_seven(trials), "  exact:", round(6 / 36, 4))
    print("Pocket pair: ", simulate_pocket_pair(trials), "  exact:", round(3 / 51, 4))
    print("Suited:      ", simulate_suited(trials), "  exact:", round(12 / 51, 4))
