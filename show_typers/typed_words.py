from collections.abc import Sequence


class TypedWords:
    """Texto digitado em uma rodada: as palavras encerradas e a palavra em andamento."""

    def __init__(self) -> None:
        self._committed: list[str] = []
        self._current = ""

    @property
    def committed(self) -> Sequence[str]:
        return self._committed

    @property
    def current(self) -> str:
        return self._current

    @property
    def current_index(self) -> int:
        return len(self._committed)

    def text_at(self, index: int) -> str:
        if index < self.current_index:
            return self._committed[index]
        if index == self.current_index:
            return self._current
        return ""

    def add_char(self, char: str) -> None:
        self._current += char

    def commit(self) -> None:
        self._committed.append(self._current)
        self._current = ""

    def backspace(self) -> None:
        """Apaga o último caractere da palavra em andamento ou, se ela estiver vazia, volta
        para a palavra anterior."""
        if self._current:
            self._current = self._current[:-1]
        elif self._committed:
            self._current = self._committed.pop()
