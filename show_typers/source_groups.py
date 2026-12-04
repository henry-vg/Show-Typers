from collections.abc import Sequence
from dataclasses import dataclass

from show_typers.config import WordSource


@dataclass(frozen=True)
class SourceEntry:
    """Item da lista de dicionários: um grupo de fontes ou uma fonte sem grupo."""

    name: str
    sources: tuple[WordSource, ...]
    is_group: bool


def entry_name(source: WordSource) -> str:
    return source.group or source.label


def group_sources(sources: Sequence[WordSource]) -> list[SourceEntry]:
    """Reúne as fontes de mesmo `group` em um item, na posição da primeira delas. Fontes sem
    grupo viram itens próprios."""
    entries: list[SourceEntry] = []
    group_positions: dict[str, int] = {}
    for source in sources:
        if source.group is None:
            entries.append(SourceEntry(source.label, (source,), is_group=False))
        elif source.group in group_positions:
            position = group_positions[source.group]
            group = entries[position]
            entries[position] = SourceEntry(group.name, (*group.sources, source), is_group=True)
        else:
            group_positions[source.group] = len(entries)
            entries.append(SourceEntry(source.group, (source,), is_group=True))
    return entries
