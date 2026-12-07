"""
Generates the synthetic credit card transactions used in the notebook.

Usage: python prepare.py [OUTPUT_DIR] [--seed SEED]

Writes two CSV files to OUTPUT_DIR (default: the directory of this script):
- transactions_train.csv: transactions to learn from
- transactions_test.csv: transactions to evaluate on

Each row is one card payment with the columns:
- hour: time of day in hours (e.g., 14.5 is 14:30)
- amount: payment amount in Euros
- ratio_to_median: amount relative to the customer's median payment
- distance_from_home: distance between the customer's home and where the
  payment took place (for online payments: where the order was placed), in km
- online: 1 for online payments, 0 for payments in a shop
- chip: 1 if the card's chip was used (only possible in a shop)
- pin: 1 if a PIN was entered (only possible with the chip)
- repeat_merchant: 1 if the customer paid at this merchant before
- fraud: 1 for fraudulent payments, 0 for legitimate ones

Real transaction data is confidential, and the public datasets either
anonymize their features (making learned rules impossible to interpret) or
are hard to redistribute. So we simulate customers and fraudsters instead,
with a few simple patterns: legitimate payments mostly happen during the day,
in a shop with chip and PIN, close to home, at familiar merchants, for typical
amounts. Fraudsters mostly pay online (stolen card numbers) or in shops
without chip and PIN (stolen or copied cards), for unusually high amounts,
far from home, at unfamiliar merchants, often at night. All of these patterns
overlap, and a small fraction of labels is wrong (e.g., disputed payments that
were actually legitimate), so no classifier can be perfect.
"""
import argparse
import csv
import math
import random
from pathlib import Path

NUM_TRAIN = 3000
NUM_TEST = 1500
FRAUD_RATE = 0.06    # real fraud rates are much lower, around 0.1%
LABEL_NOISE = 0.005  # fraction of legitimate payments reported as fraud

COLUMNS = ['hour', 'amount', 'ratio_to_median', 'distance_from_home',
           'online', 'chip', 'pin', 'repeat_merchant', 'fraud']


def lognormal(rng: random.Random, median: float, sigma: float) -> float:
    return rng.lognormvariate(math.log(median), sigma)


def legitimate(rng: random.Random) -> dict:
    # most payments around noon or in the early evening, a few at any time
    kind = rng.random()
    if kind < 0.65:
        hour = rng.gauss(13, 2.5)
    elif kind < 0.95:
        hour = rng.gauss(18.5, 1.5)
    else:
        hour = rng.uniform(0, 24)
    online = rng.random() < 0.35
    chip = not online and rng.random() < 0.9
    pin = chip and rng.random() < 0.7
    # mostly close to home, sometimes travelling
    if rng.random() < 0.04:
        distance = lognormal(rng, 400, 1.0)
    else:
        distance = lognormal(rng, 5, 1.0)
    return dict(hour=hour, median=lognormal(rng, 40, 0.6), ratio=lognormal(rng, 1, 0.6),
                distance=distance, online=online, chip=chip, pin=pin,
                repeat_merchant=rng.random() < 0.75)


def fraudulent(rng: random.Random) -> dict:
    # often at night, otherwise at any time
    hour = rng.gauss(2.5, 2) if rng.random() < 0.5 else rng.uniform(0, 24)
    if rng.random() < 0.6:
        # stolen card number used online
        online, chip, pin = True, False, False
        ratio = lognormal(rng, 4, 0.8)
        distance = lognormal(rng, 300, 1.2)
        repeat_merchant = rng.random() < 0.15
    else:
        # stolen or copied card used in a shop
        online = False
        chip = rng.random() < 0.3
        pin = chip and rng.random() < 0.1
        ratio = lognormal(rng, 2.5, 0.8)
        distance = lognormal(rng, 40, 1.2)
        repeat_merchant = rng.random() < 0.3
    return dict(hour=hour, median=lognormal(rng, 40, 0.6), ratio=ratio,
                distance=distance, online=online, chip=chip, pin=pin,
                repeat_merchant=repeat_merchant)


def transaction(rng: random.Random) -> dict:
    fraud = rng.random() < FRAUD_RATE
    t = fraudulent(rng) if fraud else legitimate(rng)
    if not fraud and rng.random() < LABEL_NOISE:
        fraud = True
    amount = max(0.5, t['median'] * t['ratio'])
    return {'hour': f"{t['hour'] % 24:.2f}",
            'amount': f"{amount:.2f}",
            'ratio_to_median': f"{amount / t['median']:.2f}",
            'distance_from_home': f"{t['distance']:.1f}",
            'online': int(t['online']),
            'chip': int(t['chip']),
            'pin': int(t['pin']),
            'repeat_merchant': int(t['repeat_merchant']),
            'fraud': int(fraud)}


def write(path: Path, rows: list[dict]):
    with open(path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{path}: {len(rows)} transactions, {sum(row['fraud'] for row in rows)} fraudulent")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('output_dir', nargs='?', type=Path, default=Path(__file__).parent)
    parser.add_argument('--seed', type=int, default=2026)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write(args.output_dir / 'transactions_train.csv', [transaction(rng) for _ in range(NUM_TRAIN)])
    write(args.output_dir / 'transactions_test.csv', [transaction(rng) for _ in range(NUM_TEST)])


if __name__ == '__main__':
    main()
