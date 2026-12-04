import random
from collections.abc import Iterable, Iterator

MIN_SENTENCE_WORDS = 3
MAX_SENTENCE_WORDS = 12

SENTENCE_ENDINGS = (".", "?", "!")
SENTENCE_ENDING_WEIGHTS = (8, 1, 1)

CLAUSE_MARKS = (",", ";", ":")
CLAUSE_MARK_WEIGHTS = (8, 1, 1)
CLAUSE_MARK_PROBABILITY = 0.15
OPTIONALLY_CAPITALIZING_MARKS = frozenset({";", ":"})
CAPITALIZE_AFTER_CLAUSE_PROBABILITY = 0.5

WRAPPERS = (('"', '"'), ("(", ")"))
WRAP_PROBABILITY = 0.04


def punctuate(
    words: Iterable[str], rng: random.Random, capitalize_sentences: bool
) -> Iterator[str]:
    """Agrupa as palavras em frases de tamanho aleatório, com vírgulas, ponto e vírgula,
    dois-pontos, aspas e parênteses ocasionais e um sinal de fim de frase.

    Com `capitalize_sentences`, a primeira palavra de cada frase ganha maiúscula, e a
    palavra após ponto e vírgula ou dois-pontos ganha maiúscula aleatoriamente.
    """
    sentence_length = _sentence_length(rng)
    position = 0
    capitalize_next = capitalize_sentences
    for word in words:
        position += 1
        if capitalize_next:
            word = word[:1].upper() + word[1:]
        word = _maybe_wrap(word, rng)

        if position == sentence_length:
            mark = rng.choices(SENTENCE_ENDINGS, SENTENCE_ENDING_WEIGHTS)[0]
            capitalize_next = capitalize_sentences
            sentence_length = _sentence_length(rng)
            position = 0
        elif rng.random() < CLAUSE_MARK_PROBABILITY:
            mark = rng.choices(CLAUSE_MARKS, CLAUSE_MARK_WEIGHTS)[0]
            capitalize_next = (
                capitalize_sentences
                and mark in OPTIONALLY_CAPITALIZING_MARKS
                and rng.random() < CAPITALIZE_AFTER_CLAUSE_PROBABILITY
            )
        else:
            mark = ""
            capitalize_next = False

        yield word + mark


def _sentence_length(rng: random.Random) -> int:
    return rng.randint(MIN_SENTENCE_WORDS, MAX_SENTENCE_WORDS)


def _maybe_wrap(word: str, rng: random.Random) -> str:
    if rng.random() >= WRAP_PROBABILITY:
        return word
    opening, closing = rng.choice(WRAPPERS)
    return f"{opening}{word}{closing}"
