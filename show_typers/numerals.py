import random
from collections.abc import Iterable, Iterator

NUMBER_PROBABILITY = 0.12
MAX_NUMBER_DIGITS = 4


def insert_numbers(words: Iterable[str], rng: random.Random) -> Iterator[str]:
    """Intercala, aleatoriamente, números de 1 a MAX_NUMBER_DIGITS dígitos entre as palavras."""
    for word in words:
        if rng.random() < NUMBER_PROBABILITY:
            yield random_number(rng)
        yield word


def random_number(rng: random.Random) -> str:
    digits = rng.randint(1, MAX_NUMBER_DIGITS)
    lowest = 10 ** (digits - 1) if digits > 1 else 0
    return str(rng.randint(lowest, 10**digits - 1))
