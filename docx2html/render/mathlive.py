from __future__ import annotations

from html import escape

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


def render_math_inline(node: MathNode) -> str:
    latex = render_math_latex(node)
    escaped = escape(latex)
    return f'<math-span data-latex="{escaped}">{escaped}</math-span>'


def render_math_display(node: MathNode) -> str:
    latex = render_math_latex(node)
    escaped = escape(latex)
    return f'<math-div data-latex="{escaped}">{escaped}</math-div>'


def render_math_latex(node: MathNode) -> str:
    return _postprocess_latex(_render_math_latex(node, allow_alignment_markers=False))


def _render_math_latex(node: MathNode, *, allow_alignment_markers: bool) -> str:
    if isinstance(node, MathText):
        if node.normal:
            return _render_normal_math_text(node.value)
        if node.style is not None or node.script is not None or node.literal:
            return _render_styled_math_text(node)
        return _escape_latex_text(node.value, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathParagraph):
        return _render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathRow):
        return "".join(_render_math_latex(child, allow_alignment_markers=allow_alignment_markers) for child in node.children)
    if isinstance(node, MathFraction):
        return _render_fraction(node, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathAccent):
        return _render_accent(node)
    if isinstance(node, MathBar):
        return _render_bar(node)
    if isinstance(node, MathDelimiter):
        inner = _render_delimiter_inner(node, allow_alignment_markers=allow_alignment_markers)
        begin = _delimiter_token(node.begin, default="(")
        end = _delimiter_token(node.end, default=")")
        if node.grow:
            base = f"\\left{begin}{inner}\\right{end}"
        else:
            base = f"{begin}{inner}{end}"
        if node.trailing_subscript is not None:
            base += f"_{{{_render_math_latex(node.trailing_subscript, allow_alignment_markers=allow_alignment_markers)}}}"
        if node.trailing_superscript is not None:
            base += f"^{{{_render_math_latex(node.trailing_superscript, allow_alignment_markers=allow_alignment_markers)}}}"
        return base
    if isinstance(node, MathGroupChar):
        return _render_group_char(node)
    if isinstance(node, MathFunction):
        name = _render_function_name(node.name)
        argument = _render_math_latex(node.argument, allow_alignment_markers=allow_alignment_markers)
        if name.startswith("\\"):
            return f"{name}{argument}"
        return f"\\operatorname{{{name}}}{argument}"
    if isinstance(node, MathLimitLower):
        return f"\\underset{{{_render_math_latex(node.limit, allow_alignment_markers=allow_alignment_markers)}}}{{{_render_limit_expression(node.expression)}}}"
    if isinstance(node, MathLimitUpper):
        return f"\\overset{{{_render_math_latex(node.limit, allow_alignment_markers=allow_alignment_markers)}}}{{{_render_limit_expression(node.expression)}}}"
    if isinstance(node, MathNary):
        return _render_nary(node)
    if isinstance(node, MathMatrixRow):
        return " & ".join(_render_math_latex(cell, allow_alignment_markers=False) for cell in node.cells)
    if isinstance(node, MathMatrix):
        rows = _join_math_rows(node.rows, allow_alignment_markers=False, row_spacing=node.row_spacing)
        column_spec = _matrix_column_spec(node)
        if column_spec:
            return f"\\begin{{array}}{{{column_spec}}}{rows}\\end{{array}}"
        return f"\\begin{{matrix}}{rows}\\end{{matrix}}"
    if isinstance(node, MathEquationArray):
        rows = _join_math_rows(node.rows, allow_alignment_markers=True, row_spacing=node.row_spacing)
        return f"\\begin{{aligned}}{rows}\\end{{aligned}}"
    if isinstance(node, MathBox):
        return _render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathBorderBox):
        return _render_border_box(node, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathPhantom):
        return _render_phantom(node, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathPreSubSup):
        base = _render_math_latex(node.base, allow_alignment_markers=allow_alignment_markers)
        subscript = _render_math_latex(node.subscript, allow_alignment_markers=allow_alignment_markers)
        superscript = _render_math_latex(node.superscript, allow_alignment_markers=allow_alignment_markers)
        return f"{{}}_{{{subscript}}}^{{{superscript}}}{base}"
    if isinstance(node, MathSuperscript):
        return _render_superscript(node.base, node.superscript, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathSubscript):
        return _render_subscript(node.base, node.subscript, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathSubSup):
        return _render_subsup(node.base, node.subscript, node.superscript, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathRadical):
        if node.degree is None or node.hide_degree:
            return f"\\sqrt{{{_render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)}}}"
        return f"\\sqrt[{_render_math_latex(node.degree, allow_alignment_markers=allow_alignment_markers)}]{{{_render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)}}}"
    raise TypeError(f"Unsupported math node: {type(node)!r}")


def _wrap_if_needed(node: MathNode) -> str:
    if isinstance(node, MathText):
        return render_math_latex(node)
    return f"{{{render_math_latex(node)}}}"


def _escape_latex_text(value: str, *, allow_alignment_markers: bool) -> str:
    literal_replacements = {
        "\\": r"\backslash ",
        "{": r"\{",
        "}": r"\}",
        "#": r"\#",
        "$": r"\$",
        "%": r"\%",
    }
    if not allow_alignment_markers:
        literal_replacements["&"] = r"\&"
    text_parts: list[str] = []
    for char in value:
        normalized = _normalize_math_unicode_char(char)
        if normalized is not None:
            text_parts.append(normalized)
        else:
            text_parts.append(literal_replacements.get(char, char))
    return "".join(text_parts)


def _render_normal_math_text(value: str) -> str:
    escaped = _escape_latex_text(value, allow_alignment_markers=False)
    if any(char.isspace() for char in value):
        return f"\\text{{{escaped}}}"
    return f"\\mathrm{{{escaped}}}"


def _render_styled_math_text(node: MathText) -> str:
    value = _escape_latex_text(node.value, allow_alignment_markers=False)
    if node.literal:
        value = f"{{{value}}}"
    value = _apply_math_script(value, node.script)
    value = _apply_math_style(value, node.style)
    return value


def _apply_math_script(value: str, script: str | None) -> str:
    if script is None:
        return value
    mapping = {
        "roman": r"\mathrm",
        "script": r"\mathcal",
        "fraktur": r"\mathfrak",
        "double-struck": r"\mathbb",
        "sans-serif": r"\mathsf",
        "monospace": r"\mathtt",
    }
    command = mapping.get(script)
    if command is None:
        return value
    return f"{command}{{{value}}}"


def _apply_math_style(value: str, style: str | None) -> str:
    if style is None:
        return value
    mapping = {
        "p": None,
        "b": r"\mathbf",
        "i": r"\mathit",
        "bi": r"\boldsymbol",
    }
    command = mapping.get(style)
    if command is None:
        return value
    return f"{command}{{{value}}}"


def _render_function_name(node: MathNode) -> str:
    if isinstance(node, MathText):
        canonical = _canonical_operator_macro(node.value)
        if canonical is not None:
            return canonical
    return _render_math_latex(node, allow_alignment_markers=False)


def _render_limit_expression(node: MathNode) -> str:
    if isinstance(node, MathText):
        canonical = _canonical_operator_macro(node.value)
        if canonical is not None:
            return canonical
    return _render_math_latex(node, allow_alignment_markers=False)


def _canonical_operator_macro(value: str) -> str | None:
    normalized = value.strip().lower()
    mapping = {
        "sin": r"\sin",
        "cos": r"\cos",
        "tan": r"\tan",
        "cot": r"\cot",
        "sec": r"\sec",
        "csc": r"\csc",
        "log": r"\log",
        "ln": r"\ln",
        "lim": r"\lim",
        "max": r"\max",
        "min": r"\min",
        "sup": r"\sup",
        "inf": r"\inf",
        "det": r"\det",
        "dim": r"\dim",
        "gcd": r"\gcd",
        "hom": r"\hom",
        "ker": r"\ker",
        "Pr": r"\Pr",
        "pr": r"\Pr",
    }
    return mapping.get(normalized)


def _render_accent(node: MathAccent) -> str:
    command = {
        "\u0302": "\\hat",
        "\u005e": "\\hat",
        "\u0303": "\\tilde",
        "\u007e": "\\tilde",
        "\u00af": "\\bar",
        "\u0304": "\\bar",
        "\u2192": "\\vec",
        "\u20d7": "\\vec",
        "\u02d9": "\\dot",
        "\u00a8": "\\ddot",
        "\u02c7": "\\check",
        "\u02d8": "\\breve",
        "\u00b4": "\\acute",
        "\u0060": "\\grave",
    }.get(node.character or "")
    expression = render_math_latex(node.expression)
    if command is not None:
        return f"{command}{{{expression}}}"
    if node.character:
        return f"\\overset{{{_escape_latex_text(node.character, allow_alignment_markers=False)}}}{{{expression}}}"
    return expression


def _render_bar(node: MathBar) -> str:
    expression = render_math_latex(node.expression)
    if node.position == "bot":
        return f"\\underline{{{expression}}}"
    return f"\\overline{{{expression}}}"


def _render_group_char(node: MathGroupChar) -> str:
    expression = render_math_latex(node.expression)
    if node.position == "bot":
        return f"\\underbrace{{{expression}}}"
    return f"\\overbrace{{{expression}}}"


def _delimiter_token(value: str | None, *, default: str) -> str:
    if value is None or value == "":
        return default
    mapping = {
        "(": "(",
        ")": ")",
        "[": "[",
        "]": "]",
        "{": r"\{",
        "}": r"\}",
        "|": "|",
        "\u2225": r"\|",
        ".": ".",
    }
    return mapping.get(value, _escape_latex_text(value, allow_alignment_markers=False))


def _render_delimiter_inner(node: MathDelimiter, *, allow_alignment_markers: bool) -> str:
    parts = [
        _render_math_latex(element, allow_alignment_markers=allow_alignment_markers)
        for element in node.elements
        if not (isinstance(element, MathText) and element.value == "")
    ]
    separator = _escape_latex_text(node.separator or "", allow_alignment_markers=allow_alignment_markers)
    if separator and len(parts) > 1:
        return separator.join(parts)
    return "".join(parts)


def _render_superscript(base: MathNode, superscript: MathNode, *, allow_alignment_markers: bool) -> str:
    prefix, last = _split_script_base(base)
    sup = _render_math_latex(superscript, allow_alignment_markers=allow_alignment_markers)
    return prefix + f"{_wrap_if_needed(last)}^{{{sup}}}"


def _render_subscript(base: MathNode, subscript: MathNode, *, allow_alignment_markers: bool) -> str:
    prefix, last = _split_script_base(base)
    sub = _render_math_latex(subscript, allow_alignment_markers=allow_alignment_markers)
    return prefix + f"{_wrap_if_needed(last)}_{{{sub}}}"


def _render_subsup(base: MathNode, subscript: MathNode, superscript: MathNode, *, allow_alignment_markers: bool) -> str:
    prefix, last = _split_script_base(base)
    sub = _render_math_latex(subscript, allow_alignment_markers=allow_alignment_markers)
    sup = _render_math_latex(superscript, allow_alignment_markers=allow_alignment_markers)
    return prefix + f"{_wrap_if_needed(last)}_{{{sub}}}^{{{sup}}}"


def _render_fraction(node: MathFraction, *, allow_alignment_markers: bool) -> str:
    numerator = _render_math_latex(node.numerator, allow_alignment_markers=allow_alignment_markers)
    denominator = _render_math_latex(node.denominator, allow_alignment_markers=allow_alignment_markers)
    fraction_type = (node.fraction_type or "bar").lower()

    if fraction_type == "nobar":
        return f"\\genfrac{{}}{{}}{{0pt}}{{}}{{{numerator}}}{{{denominator}}}"
    if fraction_type in {"lin", "linear", "skw", "skewed"}:
        return f"{_wrap_fraction_part(node.numerator)} / {_wrap_fraction_part(node.denominator)}"
    if node.small:
        return f"\\tfrac{{{numerator}}}{{{denominator}}}"
    return f"\\frac{{{numerator}}}{{{denominator}}}"


def _wrap_fraction_part(node: MathNode) -> str:
    if isinstance(node, MathText):
        return render_math_latex(node)
    return f"\\left({_render_math_latex(node, allow_alignment_markers=False)}\\right)"


def _render_border_box(node: MathBorderBox, *, allow_alignment_markers: bool) -> str:
    expression = _render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)
    if any(
        (
            node.hide_top,
            node.hide_bottom,
            node.hide_left,
            node.hide_right,
            node.strike_horizontal,
            node.strike_vertical,
            node.strike_top_left_to_bottom_right,
            node.strike_bottom_left_to_top_right,
        )
    ):
        return expression
    return f"\\boxed{{{expression}}}"


def _render_phantom(node: MathPhantom, *, allow_alignment_markers: bool) -> str:
    expression = _render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)
    if node.show:
        return expression
    if node.zero_width:
        return f"\\vphantom{{{expression}}}"
    return f"\\phantom{{{expression}}}"


def _split_script_base(base: MathNode) -> tuple[str, MathNode]:
    if isinstance(base, MathRow) and len(base.children) > 1:
        prefix = "".join(render_math_latex(child) for child in base.children[:-1])
        return prefix, base.children[-1]
    return "", base


def _join_math_rows(
    rows: list[MathNode],
    *,
    allow_alignment_markers: bool,
    row_spacing: int | None,
) -> str:
    separator = _row_separator(row_spacing)
    return separator.join(_render_math_latex(row, allow_alignment_markers=allow_alignment_markers) for row in rows)


def _row_separator(row_spacing: int | None) -> str:
    spacing = _twips_to_pt(row_spacing)
    if spacing is None:
        return r" \\ "
    return rf" \\[{spacing}] "


def _twips_to_pt(value: int | None) -> str | None:
    if value is None or value <= 0:
        return None
    points = value / 20
    if points.is_integer():
        return f"{int(points)}pt"
    return f"{points:g}pt"


def _matrix_column_spec(node: MathMatrix) -> str | None:
    if node.columns:
        spec = "".join(_matrix_column_token(column, node.base_justification) for column in node.columns)
        return spec or None
    if node.base_justification is None or not node.rows:
        return None
    max_cells = max((len(row.cells) for row in node.rows), default=0)
    if max_cells <= 0:
        return None
    return _alignment_to_latex(node.base_justification) * max_cells


def _matrix_column_token(column: MathMatrixColumn, base_justification: str | None) -> str:
    alignment = _alignment_to_latex(column.justification or base_justification)
    return alignment * max(column.count, 1)


def _alignment_to_latex(value: str | None) -> str:
    if value is None:
        return "c"
    normalized = value.lower()
    if normalized.startswith("left"):
        return "l"
    if normalized.startswith("right"):
        return "r"
    return "c"


def _normalize_math_unicode_char(char: str) -> str | None:
    mapping = {
        "\u2061": "",         # function application
        "\u2212": "-",        # minus sign
        "\u2011": "-",        # non-breaking hyphen
        "\u00b1": r"\pm",
        "\u00d7": r"\times",
        "\u221d": r"\propto",
        "\u03c0": r"\pi",
        "\u03b8": r"\theta",
        "\u2192": r"\to",
        "\u221e": r"\infty",
        "\u2218": r"\circ",
        "\u00b0": r"\circ",
        "\u221f": r"\angle",
    }
    return mapping.get(char)


def _postprocess_latex(value: str) -> str:
    import re

    for name in ("sin", "cos", "tan", "log", "ln"):
        pattern = rf"(?<![A-Za-z\\]){name}(?=(\\[A-Za-z]+|[A-Za-z]))"
        value = re.sub(pattern, lambda _: f"\\{name} ", value)
    for name in ("pi", "theta", "propto", "times", "to", "infty", "pm", "circ", "angle"):
        pattern = rf"(\\{name})(?=([A-Za-z0-9]|\\))"
        value = re.sub(pattern, lambda m: f"{m.group(1)} ", value)
    return value


def _render_nary(node: MathNary) -> str:
    operator = _nary_operator_latex(node.operator)
    placement = ""
    if node.limit_placement == "undOvr":
        placement = r"\limits"
    elif node.limit_placement == "subSup":
        placement = r"\nolimits"

    parts = [operator, placement]
    if not node.hide_subscript and node.subscript is not None:
        parts.append(f"_{{{render_math_latex(node.subscript)}}}")
    if not node.hide_superscript and node.superscript is not None:
        parts.append(f"^{{{render_math_latex(node.superscript)}}}")
    if node.expression is not None:
        parts.append(render_math_latex(node.expression))
    return "".join(parts)


def _nary_operator_latex(value: str | None) -> str:
    mapping = {
        "∑": r"\sum",
        "∏": r"\prod",
        "∐": r"\coprod",
        "∫": r"\int",
        "∬": r"\iint",
        "∭": r"\iiint",
        "∮": r"\oint",
        "⋃": r"\bigcup",
        "⋂": r"\bigcap",
        "⋁": r"\bigvee",
        "⋀": r"\bigwedge",
    }
    if value is None:
        return ""
    return mapping.get(value, _escape_latex_text(value, allow_alignment_markers=False))
