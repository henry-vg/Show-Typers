from enum import Enum, auto


class CharState(Enum):
    PENDING = auto()
    CORRECT = auto()
    INCORRECT = auto()
    EXTRA = auto()
    MISSED = auto()


def compare_word(target: str, typed: str, committed: bool) -> list[tuple[str, CharState]]:
    """Compara o texto digitado com a palavra alvo, posição a posição, e associa cada
    caractere exibido ao seu estado.

    Caracteres errados exibem o caractere esperado; caracteres além do tamanho da palavra
    exibem o que foi digitado. Caracteres não digitados ficam pendentes na palavra em
    andamento e faltantes na palavra encerrada.
    """
    cells = []
    for position, expected in enumerate(target):
        if position < len(typed):
            state = CharState.CORRECT if typed[position] == expected else CharState.INCORRECT
        else:
            state = CharState.MISSED if committed else CharState.PENDING
        cells.append((expected, state))
    cells.extend((char, CharState.EXTRA) for char in typed[len(target) :])
    return cells
