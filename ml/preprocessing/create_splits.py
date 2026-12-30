"""Return disjoint participant assignments with audited IDs in training."""
import random
from ml.config import RANDOM_SEED


def assign(ids, inspected):
    population = set(ids)
    if len(population) != len(ids):
        raise ValueError("Repeated eligible ID")
    fixed = sorted(population.intersection(inspected))
    pool = sorted(population.difference(fixed))
    random.Random(RANDOM_SEED).shuffle(pool)
    n = len(ids)
    train, val = round(.70*n), round(.15*n)
    if len(fixed) > train:
        raise ValueError("Training capacity exceeded")
    ordered = fixed + pool
    return {uid: 0 if i < train else 1 if i < train+val else 2
            for i, uid in enumerate(ordered)}
