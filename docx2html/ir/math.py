from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union


@dataclass(slots=True)
class MathRow:
    children: list["MathNode"] = field(default_factory=list)


@dataclass(slots=True)
class MathText:
    value: str


@dataclass(slots=True)
class MathFraction:
    numerator: "MathNode"
    denominator: "MathNode"


@dataclass(slots=True)
class MathSuperscript:
    base: "MathNode"
    superscript: "MathNode"


@dataclass(slots=True)
class MathSubscript:
    base: "MathNode"
    subscript: "MathNode"


@dataclass(slots=True)
class MathSubSup:
    base: "MathNode"
    subscript: "MathNode"
    superscript: "MathNode"


@dataclass(slots=True)
class MathRadical:
    expression: "MathNode"
    degree: "MathNode | None" = None


@dataclass(slots=True)
class MathAccent:
    expression: "MathNode"
    character: str | None = None


@dataclass(slots=True)
class MathBar:
    expression: "MathNode"
    position: str = "top"


@dataclass(slots=True)
class MathDelimiter:
    elements: list["MathNode"] = field(default_factory=list)
    separator: str | None = None
    begin: str | None = None
    end: str | None = None
    trailing_subscript: "MathNode | None" = None
    trailing_superscript: "MathNode | None" = None


@dataclass(slots=True)
class MathGroupChar:
    expression: "MathNode"
    position: str = "top"
    character: str | None = None


@dataclass(slots=True)
class MathFunction:
    name: "MathNode"
    argument: "MathNode"


@dataclass(slots=True)
class MathLimitLower:
    expression: "MathNode"
    limit: "MathNode"


@dataclass(slots=True)
class MathLimitUpper:
    expression: "MathNode"
    limit: "MathNode"


@dataclass(slots=True)
class MathNary:
    operator: str | None = None
    expression: "MathNode | None" = None
    subscript: "MathNode | None" = None
    superscript: "MathNode | None" = None
    limit_placement: str | None = None
    hide_subscript: bool = False
    hide_superscript: bool = False


@dataclass(slots=True)
class MathMatrixRow:
    cells: list["MathNode"] = field(default_factory=list)


@dataclass(slots=True)
class MathMatrix:
    rows: list[MathMatrixRow] = field(default_factory=list)


@dataclass(slots=True)
class MathEquationArray:
    rows: list["MathNode"] = field(default_factory=list)


@dataclass(slots=True)
class MathBox:
    expression: "MathNode"


@dataclass(slots=True)
class MathBorderBox:
    expression: "MathNode"


@dataclass(slots=True)
class MathPhantom:
    expression: "MathNode"


@dataclass(slots=True)
class MathPreSubSup:
    base: "MathNode"
    subscript: "MathNode"
    superscript: "MathNode"


MathNode = Union[
    MathRow,
    MathText,
    MathFraction,
    MathSuperscript,
    MathSubscript,
    MathSubSup,
    MathRadical,
    MathAccent,
    MathBar,
    MathDelimiter,
    MathGroupChar,
    MathFunction,
    MathLimitLower,
    MathLimitUpper,
    MathNary,
    MathMatrixRow,
    MathMatrix,
    MathEquationArray,
    MathBox,
    MathBorderBox,
    MathPhantom,
    MathPreSubSup,
]
