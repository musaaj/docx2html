from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union


@dataclass(slots=True)
class ShapeStyle:
    fill: str | None = None
    stroke: str | None = None
    stroke_width: int | None = None


@dataclass(slots=True)
class PrimitiveShape:
    kind: str
    width: int
    height: int
    x: int = 0
    y: int = 0
    style: ShapeStyle = field(default_factory=ShapeStyle)


@dataclass(slots=True)
class ShapeGroup:
    width: int
    height: int
    x: int = 0
    y: int = 0
    children: list["ShapeNode"] = field(default_factory=list)


ShapeNode = Union[PrimitiveShape, ShapeGroup]
