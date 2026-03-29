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
    MathMatrixColumn,
    MathMatrixRow,
    MathNode,
    MathNary,
    MathParagraph,
    MathPhantom,
    MathPreSubSup,
    MathRadical,
    MathRow,
    MathSubscript,
    MathSubSup,
    MathSuperscript,
    MathText,
)
from ..math_settings import MathSettings
from ..warnings import unsupported_omml

MATH_NS = {
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}


def parse_oMath(
    node: etree._Element,
    warnings: set[str] | None = None,
    settings: MathSettings | None = None,
) -> MathNode:
    return _parse_math_container(node, warnings, settings or MathSettings())


def parse_oMathPara(
    node: etree._Element,
    warnings: set[str] | None = None,
    settings: MathSettings | None = None,
) -> MathNode:
    math_settings = settings or MathSettings()
    justification = _parse_math_paragraph_properties(node, warnings) or math_settings.display_justification
    children: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "oMath"):
            children.append(parse_oMath(child, warnings, math_settings))
        elif child.tag == _qname("m", "oMathParaPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return MathParagraph(expression=_row_or_single(children), justification=justification)


def _parse_math_container(node: etree._Element, warnings: set[str] | None, settings: MathSettings) -> MathNode:
    children: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "ctrlPr"):
            continue
        parsed = _parse_math_element(child, warnings, settings)
        if parsed is not None:
            children.append(parsed)
        else:
            _warn_unsupported_math_node(child, warnings)
    return _row_or_single(children)


def _parse_math_element(node: etree._Element, warnings: set[str] | None, settings: MathSettings) -> MathNode | None:
    if node.tag == _qname("m", "r"):
        return _parse_math_run(node, warnings)
    if node.tag == _qname("m", "f"):
        numerator = _parse_child_container(node, "num", warnings, settings)
        denominator = _parse_child_container(node, "den", warnings, settings)
        fraction_type, small = _parse_fraction_properties(node, warnings)
        return MathFraction(
            numerator=numerator,
            denominator=denominator,
            fraction_type=fraction_type,
            small=small or (fraction_type is None and settings.small_fraction_default),
        )
    if node.tag == _qname("m", "acc"):
        accent_properties = _parse_accent_properties(node, warnings)
        return MathAccent(
            expression=_parse_child_container(node, "e", warnings, settings),
            character=accent_properties["character"],
        )
    if node.tag == _qname("m", "bar"):
        bar_properties = _parse_bar_properties(node, warnings)
        return MathBar(
            expression=_parse_child_container(node, "e", warnings, settings),
            position=bar_properties["position"],
        )
    if node.tag == _qname("m", "d"):
        delimiter_properties = _parse_delimiter_properties(node, warnings)
        elements = _parse_delimiter_elements(node, warnings, settings)
        trailing_subscript, trailing_superscript = _extract_trailing_delimiter_scripts(elements)
        return MathDelimiter(
            elements=elements,
            separator=delimiter_properties["separator"],
            begin=delimiter_properties["begin"],
            end=delimiter_properties["end"],
            grow=delimiter_properties["grow"],
            shape=delimiter_properties["shape"],
            trailing_subscript=trailing_subscript,
            trailing_superscript=trailing_superscript,
        )
    if node.tag == _qname("m", "groupChr"):
        group_char_properties = _parse_group_char_properties(node, warnings)
        return MathGroupChar(
            expression=_parse_child_container(node, "e", warnings, settings),
            position=group_char_properties["position"],
            character=group_char_properties["character"],
        )
    if node.tag == _qname("m", "func"):
        return MathFunction(
            name=_parse_child_container(node, "fName", warnings, settings),
            argument=_parse_child_container(node, "e", warnings, settings),
        )
    if node.tag == _qname("m", "limLow"):
        return MathLimitLower(
            expression=_parse_child_container(node, "e", warnings, settings),
            limit=_parse_child_container(node, "lim", warnings, settings),
        )
    if node.tag == _qname("m", "limUpp"):
        return MathLimitUpper(
            expression=_parse_child_container(node, "e", warnings, settings),
            limit=_parse_child_container(node, "lim", warnings, settings),
        )
    if node.tag == _qname("m", "nary"):
        nary_properties = _parse_nary_properties(node, warnings)
        operator = nary_properties["operator"]
        return MathNary(
            operator=operator,
            expression=_optional_child_container(node, "e", warnings, settings),
            subscript=None if nary_properties["hide_subscript"] else _optional_child_container(node, "sub", warnings, settings),
            superscript=None if nary_properties["hide_superscript"] else _optional_child_container(node, "sup", warnings, settings),
            limit_placement=nary_properties["limit_placement"] or _default_nary_limit_placement(operator, settings),
            hide_subscript=nary_properties["hide_subscript"],
            hide_superscript=nary_properties["hide_superscript"],
        )
    if node.tag == _qname("m", "m"):
        matrix_properties = _parse_matrix_properties(node, warnings)
        return MathMatrix(rows=_parse_matrix_rows(node, warnings, settings), **matrix_properties)
    if node.tag == _qname("m", "mr"):
        return _parse_matrix_row(node, warnings, settings)
    if node.tag == _qname("m", "eqArr"):
        equation_array_properties = _parse_equation_array_properties(node, warnings)
        return MathEquationArray(rows=_parse_equation_array_rows(node, warnings, settings), **equation_array_properties)
    if node.tag == _qname("m", "box"):
        box_properties = _parse_box_properties(node, warnings)
        return MathBox(expression=_parse_child_container(node, "e", warnings, settings), **box_properties)
    if node.tag == _qname("m", "borderBox"):
        border_box_properties = _parse_border_box_properties(node, warnings)
        return MathBorderBox(expression=_parse_child_container(node, "e", warnings, settings), **border_box_properties)
    if node.tag == _qname("m", "phant"):
        phantom_properties = _parse_phantom_properties(node, warnings)
        return MathPhantom(expression=_parse_child_container(node, "e", warnings, settings), **phantom_properties)
    if node.tag == _qname("m", "sPre"):
        script_properties = _parse_script_properties(node, "sPrePr", warnings)
        return MathPreSubSup(
            base=_parse_child_container(node, "e", warnings, settings),
            subscript=_parse_child_container(node, "sub", warnings, settings),
            superscript=_parse_child_container(node, "sup", warnings, settings),
            **script_properties,
        )
    if node.tag == _qname("m", "sSup"):
        script_properties = _parse_script_properties(node, "sSupPr", warnings)
        return MathSuperscript(
            base=_parse_child_container(node, "e", warnings, settings),
            superscript=_parse_child_container(node, "sup", warnings, settings),
            **script_properties,
        )
    if node.tag == _qname("m", "sSub"):
        script_properties = _parse_script_properties(node, "sSubPr", warnings)
        return MathSubscript(
            base=_parse_child_container(node, "e", warnings, settings),
            subscript=_parse_child_container(node, "sub", warnings, settings),
            **script_properties,
        )
    if node.tag == _qname("m", "sSubSup"):
        script_properties = _parse_script_properties(node, "sSubSupPr", warnings)
        return MathSubSup(
            base=_parse_child_container(node, "e", warnings, settings),
            subscript=_parse_child_container(node, "sub", warnings, settings),
            superscript=_parse_child_container(node, "sup", warnings, settings),
            **script_properties,
        )
    if node.tag == _qname("m", "rad"):
        radical_properties = _parse_radical_properties(node, warnings)
        degree_element = node.find("m:deg", namespaces=MATH_NS)
        degree = _parse_math_container(degree_element, warnings, settings) if degree_element is not None and len(degree_element) else None
        return MathRadical(
            expression=_parse_child_container(node, "e", warnings, settings),
            degree=degree,
            hide_degree=radical_properties["hide_degree"],
        )
    if node.tag in {_qname("m", "e"), _qname("m", "num"), _qname("m", "den"), _qname("m", "sub"), _qname("m", "sup"), _qname("m", "deg")}:
        return _parse_math_container(node, warnings, settings)
    return None


def _parse_math_run(node: etree._Element, warnings: set[str] | None) -> MathNode:
    text_parts: list[str] = []
    run_properties: dict[str, object] = {}
    for child in node:
        if child.tag == _qname("m", "t"):
            text_parts.append(child.text or "")
        elif child.tag == _qname("m", "rPr"):
            run_properties.update(_parse_math_run_properties(child, warnings))
        else:
            _warn_unsupported_math_node(child, warnings)
    return MathText("".join(text_parts), **run_properties)


def _parse_matrix_rows(node: etree._Element, warnings: set[str] | None, settings: MathSettings) -> list[MathMatrixRow]:
    rows: list[MathMatrixRow] = []
    for child in node:
        if child.tag == _qname("m", "mr"):
            rows.append(_parse_matrix_row(child, warnings, settings))
        elif child.tag == _qname("m", "mPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return rows


def _parse_matrix_row(node: etree._Element, warnings: set[str] | None, settings: MathSettings) -> MathMatrixRow:
    cells: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "e"):
            cells.append(_parse_math_container(child, warnings, settings))
        else:
            _warn_unsupported_math_node(child, warnings)
    return MathMatrixRow(cells=cells)


def _parse_equation_array_rows(node: etree._Element, warnings: set[str] | None, settings: MathSettings) -> list[MathNode]:
    rows: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "e"):
            rows.append(_parse_math_container(child, warnings, settings))
        elif child.tag == _qname("m", "eqArrPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return rows


def _parse_matrix_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:mPr", namespaces=MATH_NS)
    if property_node is None:
        return {}

    columns: list[MathMatrixColumn] = []
    base_justification: str | None = None
    row_spacing: int | None = None
    row_spacing_rule: str | None = None
    column_gap: int | None = None
    column_gap_rule: str | None = None
    hide_placeholders = False

    for child in property_node:
        if child.tag == _qname("m", "mcs"):
            columns.extend(_parse_matrix_columns(child, warnings))
        elif child.tag == _qname("m", "baseJc"):
            base_justification = _value_attr(child)
        elif child.tag == _qname("m", "rSp"):
            row_spacing = _int_value_attr(child)
        elif child.tag == _qname("m", "rSpRule"):
            row_spacing_rule = _value_attr(child)
        elif child.tag == _qname("m", "cGp"):
            column_gap = _int_value_attr(child)
        elif child.tag == _qname("m", "cGpRule"):
            column_gap_rule = _value_attr(child)
        elif child.tag == _qname("m", "plcHide"):
            hide_placeholders = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {
        "columns": columns,
        "base_justification": base_justification,
        "row_spacing": row_spacing,
        "row_spacing_rule": row_spacing_rule,
        "column_gap": column_gap,
        "column_gap_rule": column_gap_rule,
        "hide_placeholders": hide_placeholders,
    }


def _parse_matrix_columns(node: etree._Element, warnings: set[str] | None) -> list[MathMatrixColumn]:
    columns: list[MathMatrixColumn] = []
    for child in node:
        if child.tag == _qname("m", "mc"):
            columns.append(_parse_matrix_column(child, warnings))
        else:
            _warn_unsupported_math_node(child, warnings)
    return columns


def _parse_matrix_column(node: etree._Element, warnings: set[str] | None) -> MathMatrixColumn:
    count = 1
    justification: str | None = None

    for child in node:
        if child.tag == _qname("m", "count"):
            count = _int_value_attr(child) or 1
        elif child.tag == _qname("m", "mcPr"):
            for grandchild in child:
                if grandchild.tag == _qname("m", "mcJc"):
                    justification = _value_attr(grandchild)
                elif grandchild.tag == _qname("m", "ctrlPr"):
                    continue
                else:
                    _warn_unsupported_math_node(grandchild, warnings)
        else:
            _warn_unsupported_math_node(child, warnings)

    return MathMatrixColumn(count=max(count, 1), justification=justification)


def _parse_equation_array_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:eqArrPr", namespaces=MATH_NS)
    if property_node is None:
        return {}

    base_justification: str | None = None
    row_spacing: int | None = None
    row_spacing_rule: str | None = None

    for child in property_node:
        if child.tag == _qname("m", "baseJc"):
            base_justification = _value_attr(child)
        elif child.tag == _qname("m", "rSp"):
            row_spacing = _int_value_attr(child)
        elif child.tag == _qname("m", "rSpRule"):
            row_spacing_rule = _value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {
        "base_justification": base_justification,
        "row_spacing": row_spacing,
        "row_spacing_rule": row_spacing_rule,
    }


def _parse_fraction_properties(node: etree._Element, warnings: set[str] | None) -> tuple[str | None, bool]:
    property_node = node.find("m:fPr", namespaces=MATH_NS)
    if property_node is None:
        return None, False

    fraction_type: str | None = None
    small = False

    for child in property_node:
        if child.tag == _qname("m", "type"):
            fraction_type = _value_attr(child)
        elif child.tag == _qname("m", "smallFrac"):
            small = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return fraction_type, small


def _parse_accent_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:accPr", namespaces=MATH_NS)
    if property_node is None:
        return {"character": None}

    character: str | None = None
    for child in property_node:
        if child.tag == _qname("m", "chr"):
            character = _value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return {"character": character}


def _parse_bar_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:barPr", namespaces=MATH_NS)
    if property_node is None:
        return {"position": "top"}

    position = "top"
    for child in property_node:
        if child.tag == _qname("m", "pos"):
            position = _value_attr(child) or "top"
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return {"position": position}


def _parse_delimiter_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:dPr", namespaces=MATH_NS)
    if property_node is None:
        return {
            "separator": None,
            "begin": None,
            "end": None,
            "grow": True,
            "shape": None,
        }

    separator: str | None = None
    begin: str | None = None
    end: str | None = None
    grow = True
    shape: str | None = None

    for child in property_node:
        if child.tag == _qname("m", "sepChr"):
            separator = _value_attr(child)
        elif child.tag == _qname("m", "begChr"):
            begin = _value_attr(child)
        elif child.tag == _qname("m", "endChr"):
            end = _value_attr(child)
        elif child.tag == _qname("m", "grow"):
            grow = _on_off_value_attr(child)
        elif child.tag == _qname("m", "shp"):
            shape = _value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {
        "separator": separator,
        "begin": begin,
        "end": end,
        "grow": grow,
        "shape": shape,
    }


def _parse_group_char_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:groupChrPr", namespaces=MATH_NS)
    if property_node is None:
        return {"position": "top", "character": None}

    position = "top"
    character: str | None = None
    for child in property_node:
        if child.tag == _qname("m", "pos"):
            position = _value_attr(child) or "top"
        elif child.tag == _qname("m", "chr"):
            character = _value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return {"position": position, "character": character}


def _parse_nary_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:naryPr", namespaces=MATH_NS)
    if property_node is None:
        return {
            "operator": None,
            "limit_placement": None,
            "hide_subscript": False,
            "hide_superscript": False,
        }

    operator: str | None = None
    limit_placement: str | None = None
    hide_subscript = False
    hide_superscript = False

    for child in property_node:
        if child.tag == _qname("m", "chr"):
            operator = _value_attr(child)
        elif child.tag == _qname("m", "limLoc"):
            limit_placement = _value_attr(child)
        elif child.tag == _qname("m", "subHide"):
            hide_subscript = _on_off_value_attr(child)
        elif child.tag == _qname("m", "supHide"):
            hide_superscript = _on_off_value_attr(child)
        elif child.tag in {
            _qname("m", "grow"),
            _qname("m", "naryLim"),
            _qname("m", "intLim"),
            _qname("m", "ctrlPr"),
        }:
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {
        "operator": operator,
        "limit_placement": limit_placement,
        "hide_subscript": hide_subscript,
        "hide_superscript": hide_superscript,
    }


def _parse_radical_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:radPr", namespaces=MATH_NS)
    if property_node is None:
        return {"hide_degree": False}

    hide_degree = False
    for child in property_node:
        if child.tag == _qname("m", "degHide"):
            hide_degree = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return {"hide_degree": hide_degree}


def _parse_math_paragraph_properties(node: etree._Element, warnings: set[str] | None) -> str | None:
    property_node = node.find("m:oMathParaPr", namespaces=MATH_NS)
    if property_node is None:
        return None

    justification: str | None = None
    for child in property_node:
        if child.tag == _qname("m", "jc"):
            justification = _value_attr(child)
        else:
            _warn_unsupported_math_node(child, warnings)
    return justification


def _parse_math_run_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    normal = False
    style: str | None = None
    script: str | None = None
    literal = False
    for child in node:
        if child.tag == _qname("m", "nor"):
            normal = _on_off_value_attr(child)
        elif child.tag == _qname("m", "sty"):
            style = _value_attr(child)
        elif child.tag == _qname("m", "scr"):
            script = _value_attr(child)
        elif child.tag == _qname("m", "lit"):
            literal = _on_off_value_attr(child)
        elif child.tag in {
            _qname("m", "brk"),
            _qname("m", "aln"),
        }:
            continue
        else:
            _warn_unsupported_math_node(child, warnings)
    return {
        "normal": normal,
        "style": style,
        "script": script,
        "literal": literal,
    }


def _parse_box_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:boxPr", namespaces=MATH_NS)
    if property_node is None:
        return {}

    breakable = False
    alignment: str | None = None
    operator_emulator = False
    differential = False

    for child in property_node:
        if child.tag == _qname("m", "brk"):
            breakable = _on_off_value_attr(child)
        elif child.tag == _qname("m", "aln"):
            alignment = _value_attr(child)
        elif child.tag == _qname("m", "opEmu"):
            operator_emulator = _on_off_value_attr(child)
        elif child.tag == _qname("m", "diff"):
            differential = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {
        "breakable": breakable,
        "alignment": alignment,
        "operator_emulator": operator_emulator,
        "differential": differential,
    }


def _parse_border_box_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:borderBoxPr", namespaces=MATH_NS)
    if property_node is None:
        return {}

    properties = {
        "hide_top": False,
        "hide_bottom": False,
        "hide_left": False,
        "hide_right": False,
        "strike_horizontal": False,
        "strike_vertical": False,
        "strike_top_left_to_bottom_right": False,
        "strike_bottom_left_to_top_right": False,
    }

    for child in property_node:
        if child.tag == _qname("m", "hideTop"):
            properties["hide_top"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "hideBot"):
            properties["hide_bottom"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "hideLeft"):
            properties["hide_left"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "hideRight"):
            properties["hide_right"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "strikeH"):
            properties["strike_horizontal"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "strikeV"):
            properties["strike_vertical"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "strikeTLBR"):
            properties["strike_top_left_to_bottom_right"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "strikeBLTR"):
            properties["strike_bottom_left_to_top_right"] = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return properties


def _parse_phantom_properties(node: etree._Element, warnings: set[str] | None) -> dict[str, object]:
    property_node = node.find("m:phantPr", namespaces=MATH_NS)
    if property_node is None:
        return {}

    show = False
    zero_ascent = False
    zero_descent = False
    zero_width = False

    for child in property_node:
        if child.tag == _qname("m", "show"):
            show = _on_off_value_attr(child)
        elif child.tag == _qname("m", "zeroAsc"):
            zero_ascent = _on_off_value_attr(child)
        elif child.tag == _qname("m", "zeroDesc"):
            zero_descent = _on_off_value_attr(child)
        elif child.tag == _qname("m", "zeroWid"):
            zero_width = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {
        "show": show,
        "zero_ascent": zero_ascent,
        "zero_descent": zero_descent,
        "zero_width": zero_width,
    }


def _parse_script_properties(
    node: etree._Element,
    property_tag: str,
    warnings: set[str] | None,
) -> dict[str, object]:
    property_node = node.find(f"m:{property_tag}", namespaces=MATH_NS)
    if property_node is None:
        return {}

    align_scripts = False
    for child in property_node:
        if child.tag == _qname("m", "alnScr"):
            align_scripts = _on_off_value_attr(child)
        elif child.tag == _qname("m", "ctrlPr"):
            continue
        else:
            _warn_unsupported_math_node(child, warnings)

    return {"align_scripts": align_scripts}


def _parse_delimiter_elements(node: etree._Element, warnings: set[str] | None, settings: MathSettings) -> list[MathNode]:
    elements: list[MathNode] = []
    for child in node:
        if child.tag == _qname("m", "e"):
            elements.append(_parse_math_container(child, warnings, settings))
        elif child.tag != _qname("m", "dPr"):
            _warn_unsupported_math_node(child, warnings)
    return elements


def _parse_child_container(node: etree._Element, tag: str, warnings: set[str] | None, settings: MathSettings) -> MathNode:
    child = node.find(f"m:{tag}", namespaces=MATH_NS)
    if child is None:
        return MathText("")
    return _parse_math_container(child, warnings, settings)


def _optional_child_container(node: etree._Element, tag: str, warnings: set[str] | None, settings: MathSettings) -> MathNode | None:
    child = node.find(f"m:{tag}", namespaces=MATH_NS)
    if child is None:
        return None
    return _parse_math_container(child, warnings, settings)


def _default_nary_limit_placement(operator: str | None, settings: MathSettings) -> str | None:
    if operator in {"∫", "∬", "∭", "∮"}:
        return settings.integral_limit_placement
    return settings.nary_limit_placement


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


def _has_off_property(node: etree._Element, property_tag: str, value_tag: str) -> bool:
    property_node = node.find(f"m:{property_tag}/m:{value_tag}", namespaces=MATH_NS)
    if property_node is None:
        return False
    value = property_node.get(_qname("m", "val"))
    return value in {"0", "false", "off"}


def _value_attr(node: etree._Element) -> str | None:
    return node.get(_qname("m", "val"))


def _int_value_attr(node: etree._Element) -> int | None:
    value = _value_attr(node)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _on_off_value_attr(node: etree._Element) -> bool:
    value = _value_attr(node)
    if value is None:
        return True
    return value not in {"0", "false", "off"}


def _warn_unsupported_math_node(node: etree._Element, warnings: set[str] | None) -> None:
    if warnings is None or not isinstance(node.tag, str):
        return
    qname = etree.QName(node)
    if qname.namespace != MATH_NS["m"]:
        return
    warnings.add(unsupported_omml(qname.localname))


def _qname(prefix: str, tag: str) -> str:
    return f"{{{MATH_NS[prefix]}}}{tag}"
