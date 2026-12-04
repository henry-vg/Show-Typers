import random
import string
from collections.abc import Iterator
from dataclasses import dataclass

from show_typers.config import TextOptions

RANDOM_LABEL = "Random"
MIN_LENGTH = 2
MAX_LENGTH = 7

LOWERCASE = string.ascii_lowercase
UPPERCASE = string.ascii_uppercase
ACCENTED = "áàâãéêíóôõúüç"
DIGITS = string.digits
PUNCTUATION = ".,;:!?'\"()-"
SYMBOLS = "@#$%&*+=<>/\\|^~_"

LOWERCASE_WEIGHT = 6
UPPERCASE_WEIGHT = 2
ACCENTED_WEIGHT = 1
DIGITS_WEIGHT = 1
PUNCTUATION_WEIGHT = 1
SYMBOLS_WEIGHT = 1


@dataclass(frozen=True)
class RandomCharacters:
    """Sequências de caracteres aleatórios. As opções de texto definem quais grupos de
    caracteres entram no sorteio, além das letras minúsculas."""

    label: str = RANDOM_LABEL
    group: str | None = None

    def word_stream(self, options: TextOptions, rng: random.Random | None = None) -> Iterator[str]:
        rng = rng or random.Random()
        groups = character_groups(options)
        pools = [pool for pool, _ in groups]
        weights = [weight for _, weight in groups]
        while True:
            length = rng.randint(MIN_LENGTH, MAX_LENGTH)
            yield "".join(rng.choice(rng.choices(pools, weights)[0]) for _ in range(length))


def character_groups(options: TextOptions) -> list[tuple[str, int]]:
    """Grupos de caracteres sorteáveis e seus pesos. Cada caractere é sorteado escolhendo
    primeiro o grupo, pelo peso, e depois um caractere dele."""
    groups = [(LOWERCASE, LOWERCASE_WEIGHT)]
    if options.capitals:
        groups.append((UPPERCASE, UPPERCASE_WEIGHT))
    if options.diacritics:
        accented = ACCENTED + ACCENTED.upper() if options.capitals else ACCENTED
        groups.append((accented, ACCENTED_WEIGHT))
    if options.numbers:
        groups.append((DIGITS, DIGITS_WEIGHT))
    if options.punctuation:
        groups.append((PUNCTUATION, PUNCTUATION_WEIGHT))
    if options.symbols:
        groups.append((SYMBOLS, SYMBOLS_WEIGHT))
    return groups
