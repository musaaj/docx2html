from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union


@dataclass(slots=True)
class MathRow:
    children: list["MathNode"] = field(default_factory=list)


@dataclass(slots=True)
class MathText:
    value: str
    normal: bool = False
    style: str | None = None
    script: str | None = None
    literal: bool = False


@dataclass(slots=True)
class MathFraction:
    numerator: "MathNode"
    denominator: "MathNode"
    fraction_type: str | None = None
    small: bool = False


@dataclass(slots=True)
class MathSuperscript:
    base: "MathNode"
    superscript: "MathNode"
    align_scripts: bool = False


@dataclass(slots=True)
class MathSubscript:
    base: "MathNode"
    subscript: "MathNode"
    align_scripts: bool = False


@dataclass(slots=True)
class MathSubSup:
    base: "MathNode"
    subscript: "MathNode"
    superscript: "MathNode"
    align_scripts: bool = False


@dataclass(slots=True)
class MathRadical:
    expression: "MathNode"
    degree: "MathNode | None" = None
    hide_degree: bool = False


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
    grow: bool = True
    shape: str | None = None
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
class MathMatrixColumn:
    count: int = 1
    justification: str | None = None


@dataclass(slots=True)
class MathMatrix:
    rows: list[MathMatrixRow] = field(default_factory=list)
    columns: list[MathMatrixColumn] = field(default_factory=list)
    base_justification: str | None = None
    row_spacing: int | None = None
    row_spacing_rule: str | None = None
    column_gap: int | None = None
    column_gap_rule: str | None = None
    hide_placeholders: bool = False


@dataclass(slots=True)
class MathEquationArray:
    rows: list["MathNode"] = field(default_factory=list)
    base_justification: str | None = None
    row_spacing: int | None = None
    row_spacing_rule: str | None = None


@dataclass(slots=True)
class MathParagraph:
    expression: "MathNode"
    justification: str | None = None


@dataclass(slots=True)
class MathBox:
    expression: "MathNode"
    breakable: bool = False
    alignment: str | None = None
    operator_emulator: bool = False
    differential: bool = False


@dataclass(slots=True)
class MathBorderBox:
    expression: "MathNode"
    hide_top: bool = False
    hide_bottom: bool = False
    hide_left: bool = False
    hide_right: bool = False
    strike_horizontal: bool = False
    strike_vertical: bool = False
    strike_top_left_to_bottom_right: bool = False
    strike_bottom_left_to_top_right: bool = False


@dataclass(slots=True)
class MathPhantom:
    expression: "MathNode"
    show: bool = False
    zero_ascent: bool = False
    zero_descent: bool = False
    zero_width: bool = False


@dataclass(slots=True)
class MathPreSubSup:
    base: "MathNode"
    subscript: "MathNode"
    superscript: "MathNode"
    align_scripts: bool = False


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
    MathMatrixColumn,
    MathMatrix,
    MathEquationArray,
    MathParagraph,
    MathBox,
    MathBorderBox,
    MathPhantom,
    MathPreSubSup,
]
