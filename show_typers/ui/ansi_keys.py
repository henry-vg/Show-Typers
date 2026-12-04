import curses

from show_typers.ui.terminal import Key

ESCAPE = "\x1b"
CONTROL_SEQUENCE_INTRODUCER = ESCAPE + "["
SINGLE_SHIFT_THREE = ESCAPE + "O"
FINAL_BYTES = range(0x40, 0x7F)

SEQUENCES: dict[str, Key] = {
    "\x1b[A": curses.KEY_UP,
    "\x1b[B": curses.KEY_DOWN,
    "\x1b[C": curses.KEY_RIGHT,
    "\x1b[D": curses.KEY_LEFT,
    "\x1bOA": curses.KEY_UP,
    "\x1bOB": curses.KEY_DOWN,
    "\x1bOC": curses.KEY_RIGHT,
    "\x1bOD": curses.KEY_LEFT,
    "\x1b[Z": curses.KEY_BTAB,
}


def parse_keys(data: str) -> list[Key]:
    """Converte o que um terminal envia nas mesmas teclas que o curses devolve: sequências
    de escape conhecidas viram as constantes `curses.KEY_*`, sequências desconhecidas são
    descartadas e um ESC que não inicia uma sequência é a própria tecla Escape."""
    keys: list[Key] = []
    position = 0
    while position < len(data):
        if data.startswith(ESCAPE, position):
            sequence = _escape_sequence_at(data, position)
            if sequence in SEQUENCES:
                keys.append(SEQUENCES[sequence])
            elif sequence == ESCAPE:
                keys.append(ESCAPE)
            position += len(sequence)
        else:
            keys.append(data[position])
            position += 1
    return keys


def _escape_sequence_at(data: str, start: int) -> str:
    if data.startswith(CONTROL_SEQUENCE_INTRODUCER, start):
        end = start + len(CONTROL_SEQUENCE_INTRODUCER)
        while end < len(data) and ord(data[end]) not in FINAL_BYTES:
            end += 1
        return data[start : end + 1]
    if data.startswith(SINGLE_SHIFT_THREE, start):
        return data[start : start + len(SINGLE_SHIFT_THREE) + 1]
    return ESCAPE
