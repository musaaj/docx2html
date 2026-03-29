from __future__ import annotations

from dataclasses import dataclass

from lxml import etree

MATH_NS = {
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}


@dataclass(slots=True)
class MathSettings:
    display_justification: str | None = None
    small_fraction_default: bool = False
    integral_limit_placement: str | None = None
    nary_limit_placement: str | None = None


def parse_math_settings(root: etree._Element | None) -> MathSettings:
    if root is None:
        return MathSettings()

    math_pr = root.find("m:mathPr", namespaces=MATH_NS)
    if math_pr is None:
        return MathSettings()

    return MathSettings(
        display_justification=_value(math_pr, "defJc"),
        small_fraction_default=_on_off_value(math_pr.find("m:smallFrac", namespaces=MATH_NS)),
        integral_limit_placement=_value(math_pr, "intLim"),
        nary_limit_placement=_value(math_pr, "naryLim"),
    )


def _value(node: etree._Element, child_tag: str) -> str | None:
    child = node.find(f"m:{child_tag}", namespaces=MATH_NS)
    if child is None:
        return None
    return child.get(_qname("m", "val"))


def _on_off_value(node: etree._Element | None) -> bool:
    if node is None:
        return False
    value = node.get(_qname("m", "val"))
    if value is None:
        return True
    return value not in {"0", "false", "off"}


def _qname(prefix: str, tag: str) -> str:
    return f"{{{MATH_NS[prefix]}}}{tag}"
