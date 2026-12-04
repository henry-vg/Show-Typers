import dataclasses
import json
from pathlib import Path

from show_typers.keystrokes import KeystrokeEvent, KeystrokeKind


class KeystrokeLog:
    """Armazena os eventos de teclado de uma rodada em um arquivo JSON Lines."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def clear(self) -> None:
        self.path.write_text("", encoding="utf-8")

    def append(self, event: KeystrokeEvent) -> None:
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(dataclasses.asdict(event), ensure_ascii=False) + "\n")

    def read(self) -> list[KeystrokeEvent]:
        if not self.path.exists():
            return []
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [_parse(line) for line in lines if line]


def _parse(line: str) -> KeystrokeEvent:
    record = json.loads(line)
    return KeystrokeEvent(**{**record, "kind": KeystrokeKind(record["kind"])})
