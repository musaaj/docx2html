from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union

from .math import MathNode
from .shapes import ShapeNode


@dataclass(slots=True)
class Text:
    value: str


@dataclass(slots=True)
class Bold:
    children: list["Inline"] = field(default_factory=list)


@dataclass(slots=True)
class Italic:
    children: list["Inline"] = field(default_factory=list)


@dataclass(slots=True)
class Underline:
    children: list["Inline"] = field(default_factory=list)


@dataclass(slots=True)
class LineBreak:
    pass


@dataclass(slots=True)
class Tab:
    pass


@dataclass(slots=True)
class MathInline:
    node: MathNode


@dataclass(slots=True)
class MathDisplay:
    node: MathNode


@dataclass(slots=True)
class Image:
    src: str
    alt: str | None = None


@dataclass(slots=True)
class InlineShape:
    node: ShapeNode
    width: int
    height: int
    alt: str | None = None


Inline = Union[Text, Bold, Italic, Underline, LineBreak, Tab, MathInline, MathDisplay, Image, InlineShape]
