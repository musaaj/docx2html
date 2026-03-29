from __future__ import annotations

import base64
from pathlib import Path

import pytest

from docx2html import convert_docx


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "docx"
PNG_DATA_URL = (
    "data:image/png;base64,"
    + base64.b64encode(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9WnKXu0AAAAASUVORK5CYII="
        )
    ).decode("ascii")
)


@pytest.mark.parametrize(
    ("fixture_name", "expected_html", "expected_warnings", "has_math"),
    [
        (
            "basic_formatting.docx",
            "<p>Hello <strong>bold</strong> and <em>italic</em><br><u>underlined</u></p>",
            [],
            False,
        ),
        (
            "heading_links_headers.docx",
            "<h2>Section Title</h2><p>Go to Docs</p>",
            ["footers_ignored", "headers_ignored", "hyperlinks_stripped"],
            False,
        ),
        (
            "fraction.docx",
            '<p>Result: <math-span data-latex="\\frac{a}{b}">\\frac{a}{b}</math-span></p>',
            [],
            True,
        ),
        (
            "display_sup_radical.docx",
            '<p><math-div data-latex="x^{2}+\\sqrt{y}">x^{2}+\\sqrt{y}</math-div></p>',
            [],
            True,
        ),
        (
            "acc_bar.docx",
            '<p><math-span data-latex="\\hat{x}+\\overline{y}">\\hat{x}+\\overline{y}</math-span></p>',
            [],
            True,
        ),
        (
            "delimiters_group.docx",
            '<p><math-span data-latex="\\left(a+b\\right)+\\overbrace{z}">\\left(a+b\\right)+\\overbrace{z}</math-span></p>',
            [],
            True,
        ),
        (
            "functions_limits_nary.docx",
            '<p><math-span data-latex="\\operatorname{sin}\\left(x\\right)+\\underset{x\\to 0}{lim}+\\sum\\nolimits_{k=1}^{n}x_k">\\operatorname{sin}\\left(x\\right)+\\underset{x\\to 0}{lim}+\\sum\\nolimits_{k=1}^{n}x_k</math-span></p>',
            [],
            True,
        ),
        (
            "matrix.docx",
            '<p><math-span data-latex="\\begin{matrix}a &amp; b \\\\ c &amp; d\\end{matrix}">\\begin{matrix}a &amp; b \\\\ c &amp; d\\end{matrix}</math-span></p>',
            [],
            True,
        ),
        (
            "eqarr.docx",
            '<p><math-span data-latex="\\begin{aligned}x&amp;=&amp;1 \\\\ y&amp;=&amp;2\\end{aligned}">\\begin{aligned}x&amp;=&amp;1 \\\\ y&amp;=&amp;2\\end{aligned}</math-span></p>',
            [],
            True,
        ),
        (
            "box_phant_spre.docx",
            '<p><math-span data-latex="x+1+\\boxed{y}+\\phantom{z}+{}_{i}^{j}T">x+1+\\boxed{y}+\\phantom{z}+{}_{i}^{j}T</math-span></p>',
            [],
            True,
        ),
        (
            "table_basic.docx",
            "<table><tr><td><p>A1</p></td><td><p>B1</p></td></tr><tr><td><p>A2</p></td><td><p>B2</p></td></tr></table>",
            [],
            False,
        ),
        (
            "table_merged_math.docx",
            '<table><tr><td rowspan="2"><p>Top</p></td><td colspan="2"><p><math-span data-latex="\\frac{a}{b}">\\frac{a}{b}</math-span></p></td></tr><tr><td><p>Bottom</p></td><td><p>Right</p></td></tr></table>',
            [],
            True,
        ),
        (
            "list_nested.docx",
            "<ol><li>One<ul><li>Nested A</li><li>Nested B</li></ul></li><li>Two</li></ol>",
            [],
            False,
        ),
        (
            "list_in_table.docx",
            "<table><tr><td><ol><li>Cell item 1</li><li>Cell item 2</li></ol></td></tr></table>",
            [],
            False,
        ),
        (
            "image_inline.docx",
            f'<p><img src="{PNG_DATA_URL}" alt="Inline image"></p>',
            [],
            False,
        ),
        (
            "image_in_table.docx",
            f'<table><tr><td><p><img src="{PNG_DATA_URL}" alt="Cell image"></p></td></tr></table>',
            [],
            False,
        ),
    ],
)
def test_checked_in_docx_fixtures(
    fixture_name: str,
    expected_html: str,
    expected_warnings: list[str],
    has_math: bool,
) -> None:
    result = convert_docx(FIXTURE_DIR / fixture_name)

    assert result.html == expected_html
    assert result.warnings == expected_warnings
    assert result.meta["has_math"] is has_math
    assert result.meta["has_images"] is ("<img " in expected_html)
