import random
from collections.abc import Iterator, Sequence

from show_typers.config import TextOptions
from show_typers.numerals import insert_numbers
from show_typers.punctuation import punctuate
from show_typers.vocabulary import prepare_vocabulary


def random_words(words: Sequence[str], rng: random.Random | None = None) -> Iterator[str]:
    """Gera palavras aleatórias indefinidamente, sem repetir a mesma palavra em sequência."""
    rng = rng or random.Random()
    can_avoid_repetition = len(set(words)) > 1
    previous = None
    while True:
        word = rng.choice(words)
        if can_avoid_repetition and word == previous:
            continue
        previous = word
        yield word


def build_word_stream(
    words: Sequence[str], options: TextOptions, rng: random.Random | None = None
) -> Iterator[str]:
    """Gera as palavras do teste a partir de um vocabulário, aplicando as opções de texto.
    Entradas com mais de uma palavra são emitidas em sequência."""
    rng = rng or random.Random()
    entries = random_words(prepare_vocabulary(words, options), rng)
    tokens = (token for entry in entries for token in entry.split())
    if options.numbers:
        tokens = insert_numbers(tokens, rng)
    if options.punctuation:
        return punctuate(tokens, rng, capitalize_sentences=options.capitals)
    return tokens
