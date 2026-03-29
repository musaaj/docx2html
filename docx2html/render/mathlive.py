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
        return _escape_latex_text(node.value, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathRow):
        return "".join(_render_math_latex(child, allow_alignment_markers=allow_alignment_markers) for child in node.children)
    if isinstance(node, MathFraction):
        return f"\\frac{{{_render_math_latex(node.numerator, allow_alignment_markers=allow_alignment_markers)}}}{{{_render_math_latex(node.denominator, allow_alignment_markers=allow_alignment_markers)}}}"
    if isinstance(node, MathAccent):
        return _render_accent(node)
    if isinstance(node, MathBar):
        return _render_bar(node)
    if isinstance(node, MathDelimiter):
        inner = _render_delimiter_inner(node, allow_alignment_markers=allow_alignment_markers)
        begin = _delimiter_token(node.begin, default="(")
        end = _delimiter_token(node.end, default=")")
        base = f"\\left{begin}{inner}\\right{end}"
        if node.trailing_subscript is not None:
            base += f"_{{{_render_math_latex(node.trailing_subscript, allow_alignment_markers=allow_alignment_markers)}}}"
        if node.trailing_superscript is not None:
            base += f"^{{{_render_math_latex(node.trailing_superscript, allow_alignment_markers=allow_alignment_markers)}}}"
        return base
    if isinstance(node, MathGroupChar):
        return _render_group_char(node)
    if isinstance(node, MathFunction):
        name = _render_math_latex(node.name, allow_alignment_markers=allow_alignment_markers)
        argument = _render_math_latex(node.argument, allow_alignment_markers=allow_alignment_markers)
        return f"\\operatorname{{{name}}}{argument}"
    if isinstance(node, MathLimitLower):
        return f"\\underset{{{_render_math_latex(node.limit, allow_alignment_markers=allow_alignment_markers)}}}{{{_render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)}}}"
    if isinstance(node, MathLimitUpper):
        return f"\\overset{{{_render_math_latex(node.limit, allow_alignment_markers=allow_alignment_markers)}}}{{{_render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)}}}"
    if isinstance(node, MathNary):
        return _render_nary(node)
    if isinstance(node, MathMatrixRow):
        return " & ".join(_render_math_latex(cell, allow_alignment_markers=False) for cell in node.cells)
    if isinstance(node, MathMatrix):
        rows = r" \\ ".join(_render_math_latex(row, allow_alignment_markers=False) for row in node.rows)
        return f"\\begin{{matrix}}{rows}\\end{{matrix}}"
    if isinstance(node, MathEquationArray):
        rows = r" \\ ".join(_render_math_latex(row, allow_alignment_markers=True) for row in node.rows)
        return f"\\begin{{aligned}}{rows}\\end{{aligned}}"
    if isinstance(node, MathBox):
        return _render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)
    if isinstance(node, MathBorderBox):
        return f"\\boxed{{{_render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)}}}"
    if isinstance(node, MathPhantom):
        return f"\\phantom{{{_render_math_latex(node.expression, allow_alignment_markers=allow_alignment_markers)}}}"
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
        if node.degree is None:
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


def _split_script_base(base: MathNode) -> tuple[str, MathNode]:
    if isinstance(base, MathRow) and len(base.children) > 1:
        prefix = "".join(render_math_latex(child) for child in base.children[:-1])
        return prefix, base.children[-1]
    return "", base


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
