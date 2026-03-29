from __future__ import annotations

from lxml import etree

from ..ir.math import (
    MathAccent,
    MathBar,
    MathBorderBox,
    MathBox,
    MathDelimiter,
    MathEquationArray,
    MathFraction,
    MathFunction,
    MathGroupChar,
    MathLimitLower,
    MathLimitUpper,
    MathMatrix,
    MathMatrixRow,
    MathNode,
    MathNary,
    MathPhantom,
    MathPreSubSup,
    MathRadical,
    MathRow,
    MathSubscript,
    MathSubSup,
    MathSuperscript,
    MathText,
)

MATH_NS = {
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}


def parse_oMath(node: etree._Element) -> MathNode:
    return _parse_math_container(node)


def parse_oMathPara(node: etree._Element) -> MathNode:
    children: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "oMath"):
            children.append(parse_oMath(child))
    return _row_or_single(children)


def _parse_math_container(node: etree._Element) -> MathNode:
    children: list[MathNode] = []
    for child in node:
        parsed = _parse_math_element(child)
        if parsed is not None:
            children.append(parsed)
    return _row_or_single(children)


def _parse_math_element(node: etree._Element) -> MathNode | None:
    if node.tag == _qname("m", "r"):
        return _parse_math_run(node)
    if node.tag == _qname("m", "f"):
        numerator = _parse_child_container(node, "num")
        denominator = _parse_child_container(node, "den")
        return MathFraction(numerator=numerator, denominator=denominator)
    if node.tag == _qname("m", "acc"):
        return MathAccent(
            expression=_parse_child_container(node, "e"),
            character=_property_value(node, "accPr", "chr"),
        )
    if node.tag == _qname("m", "bar"):
        return MathBar(
            expression=_parse_child_container(node, "e"),
            position=_property_value(node, "barPr", "pos") or "top",
        )
    if node.tag == _qname("m", "d"):
        elements = _parse_delimiter_elements(node)
        trailing_subscript, trailing_superscript = _extract_trailing_delimiter_scripts(elements)
        return MathDelimiter(
            elements=elements,
            separator=_property_value(node, "dPr", "sepChr"),
            begin=_property_value(node, "dPr", "begChr"),
            end=_property_value(node, "dPr", "endChr"),
            trailing_subscript=trailing_subscript,
            trailing_superscript=trailing_superscript,
        )
    if node.tag == _qname("m", "groupChr"):
        return MathGroupChar(
            expression=_parse_child_container(node, "e"),
            position=_property_value(node, "groupChrPr", "pos") or "top",
            character=_property_value(node, "groupChrPr", "chr"),
        )
    if node.tag == _qname("m", "func"):
        return MathFunction(
            name=_parse_child_container(node, "fName"),
            argument=_parse_child_container(node, "e"),
        )
    if node.tag == _qname("m", "limLow"):
        return MathLimitLower(
            expression=_parse_child_container(node, "e"),
            limit=_parse_child_container(node, "lim"),
        )
    if node.tag == _qname("m", "limUpp"):
        return MathLimitUpper(
            expression=_parse_child_container(node, "e"),
            limit=_parse_child_container(node, "lim"),
        )
    if node.tag == _qname("m", "nary"):
        return MathNary(
            operator=_property_value(node, "naryPr", "chr"),
            expression=_optional_child_container(node, "e"),
            subscript=None if _on_off_property(node, "naryPr", "subHide") else _optional_child_container(node, "sub"),
            superscript=None if _on_off_property(node, "naryPr", "supHide") else _optional_child_container(node, "sup"),
            limit_placement=_property_value(node, "naryPr", "limLoc"),
            hide_subscript=_on_off_property(node, "naryPr", "subHide"),
            hide_superscript=_on_off_property(node, "naryPr", "supHide"),
        )
    if node.tag == _qname("m", "m"):
        return MathMatrix(rows=_parse_matrix_rows(node))
    if node.tag == _qname("m", "mr"):
        return _parse_matrix_row(node)
    if node.tag == _qname("m", "eqArr"):
        return MathEquationArray(rows=_parse_equation_array_rows(node))
    if node.tag == _qname("m", "box"):
        return MathBox(expression=_parse_child_container(node, "e"))
    if node.tag == _qname("m", "borderBox"):
        return MathBorderBox(expression=_parse_child_container(node, "e"))
    if node.tag == _qname("m", "phant"):
        return MathPhantom(expression=_parse_child_container(node, "e"))
    if node.tag == _qname("m", "sPre"):
        return MathPreSubSup(
            base=_parse_child_container(node, "e"),
            subscript=_parse_child_container(node, "sub"),
            superscript=_parse_child_container(node, "sup"),
        )
    if node.tag == _qname("m", "sSup"):
        return MathSuperscript(
            base=_parse_child_container(node, "e"),
            superscript=_parse_child_container(node, "sup"),
        )
    if node.tag == _qname("m", "sSub"):
        return MathSubscript(
            base=_parse_child_container(node, "e"),
            subscript=_parse_child_container(node, "sub"),
        )
    if node.tag == _qname("m", "sSubSup"):
        return MathSubSup(
            base=_parse_child_container(node, "e"),
            subscript=_parse_child_container(node, "sub"),
            superscript=_parse_child_container(node, "sup"),
        )
    if node.tag == _qname("m", "rad"):
        degree_element = node.find("m:deg", namespaces=MATH_NS)
        degree = _parse_math_container(degree_element) if degree_element is not None and len(degree_element) else None
        return MathRadical(
            expression=_parse_child_container(node, "e"),
            degree=degree,
        )
    if node.tag in {_qname("m", "e"), _qname("m", "num"), _qname("m", "den"), _qname("m", "sub"), _qname("m", "sup"), _qname("m", "deg")}:
        return _parse_math_container(node)
    return None


def _parse_math_run(node: etree._Element) -> MathNode:
    text_parts: list[str] = []
    for child in node:
        if child.tag == _qname("m", "t"):
            text_parts.append(child.text or "")
    return MathText("".join(text_parts))


def _parse_matrix_rows(node: etree._Element) -> list[MathMatrixRow]:
    rows: list[MathMatrixRow] = []
    for child in node:
        if child.tag == _qname("m", "mr"):
            rows.append(_parse_matrix_row(child))
    return rows


def _parse_matrix_row(node: etree._Element) -> MathMatrixRow:
    cells: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "e"):
            cells.append(_parse_math_container(child))
    return MathMatrixRow(cells=cells)


def _parse_equation_array_rows(node: etree._Element) -> list[MathNode]:
    rows: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "e"):
            rows.append(_parse_math_container(child))
    return rows


def _parse_delimiter_elements(node: etree._Element) -> list[MathNode]:
    elements: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "e"):
            elements.append(_parse_math_container(child))
    return elements


def _parse_child_container(node: etree._Element, tag: str) -> MathNode:
    child = node.find(f"m:{tag}", namespaces=MATH_NS)
    if child is None:
        return MathText("")
    return _parse_math_container(child)


def _optional_child_container(node: etree._Element, tag: str) -> MathNode | None:
    child = node.find(f"m:{tag}", namespaces=MATH_NS)
    if child is None:
        return None
    return _parse_math_container(child)


def _extract_trailing_delimiter_scripts(elements: list[MathNode]) -> tuple[MathNode | None, MathNode | None]:
    if not elements:
        return None, None

    last = elements[-1]
    if isinstance(last, MathSuperscript) and _is_closing_delimiter_text(last.base):
        elements[-1] = MathText("")
        return None, last.superscript
    if isinstance(last, MathSubscript) and _is_closing_delimiter_text(last.base):
        elements[-1] = MathText("")
        return last.subscript, None
    if isinstance(last, MathSubSup) and _is_closing_delimiter_text(last.base):
        elements[-1] = MathText("")
        return last.subscript, last.superscript
    if isinstance(last, MathRow) and last.children:
        tail = last.children[-1]
        if isinstance(tail, MathSuperscript) and _is_closing_delimiter_text(tail.base):
            last.children.pop()
            return None, tail.superscript
        if isinstance(tail, MathSubscript) and _is_closing_delimiter_text(tail.base):
            last.children.pop()
            return tail.subscript, None
        if isinstance(tail, MathSubSup) and _is_closing_delimiter_text(tail.base):
            last.children.pop()
            return tail.subscript, tail.superscript
    return None, None


def _is_closing_delimiter_text(node: MathNode) -> bool:
    return isinstance(node, MathText) and node.value == ")"


def _row_or_single(children: list[MathNode]) -> MathNode:
    if len(children) == 1:
        return children[0]
    return MathRow(children=children)


def _property_value(node: etree._Element, property_tag: str, value_tag: str) -> str | None:
    property_node = node.find(f"m:{property_tag}/m:{value_tag}", namespaces=MATH_NS)
    if property_node is None:
        return None
    return property_node.get(_qname("m", "val"))


def _on_off_property(node: etree._Element, property_tag: str, value_tag: str) -> bool:
    property_node = node.find(f"m:{property_tag}/m:{value_tag}", namespaces=MATH_NS)
    if property_node is None:
        return False
    value = property_node.get(_qname("m", "val"))
    return value not in {"0", "false", "off"}


def _qname(prefix: str, tag: str) -> str:
    return f"{{{MATH_NS[prefix]}}}{tag}"
