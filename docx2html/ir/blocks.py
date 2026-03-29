from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union

from .inlines import Inline


@dataclass(slots=True)
class Paragraph:
    inlines: list[Inline] = field(default_factory=list)
    style: str | None = None
    list_level: int | None = None
    list_kind: str | None = None
    list_style: str | None = None


@dataclass(slots=True)
class Heading:
    level: int
    inlines: list[Inline] = field(default_factory=list)


@dataclass(slots=True)
class TableCell:
    blocks: list["Block"] = field(default_factory=list)
    grid_span: int = 1
    v_merge: str | None = None


@dataclass(slots=True)
class TableRow:
    cells: list[TableCell] = field(default_factory=list)


@dataclass(slots=True)
class Table:
    rows: list[TableRow] = field(default_factory=list)


@dataclass(slots=True)
class ListItem:
    blocks: list["Block"] = field(default_factory=list)


@dataclass(slots=True)
class ListBlock:
    kind: str
    style: str | None = None
    items: list[ListItem] = field(default_factory=list)


Block = Union[Paragraph, Heading, Table, ListBlock]
