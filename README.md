# docx2html

`docx2html` is a Python library for converting `.docx` files into HTML body fragments.

It is designed for structured document extraction rather than Word layout fidelity. The library is especially aimed at internal pipelines that need:

- clean paragraphs, headings, lists, tables, and images
- inline Word shapes rendered as SVG
- Office Math (`OMML`) converted into MathLive-friendly HTML
- predictable warnings for ignored or stripped features

## Status

This project is usable, but it is still opinionated and narrow in scope.

Current focus:

- semantic HTML over pixel-perfect reproduction
- modern DOCX math via OMML
- internal-use workflows

Current OMML state:

- strong support for the major OMML object families used in real Word documents
- broad property coverage for common equation constructs
- real-corpus regression coverage under `test_docx`
- not a claim of full ECMA-376 math-fidelity parity

## Install

Install directly from GitHub:

```bash
pip install git+https://github.com/musaaj/docx2html.git
```

For repeatable installs, use a tag:

```bash
pip install git+https://github.com/musaaj/docx2html.git@v0.1.0
```

You can also install a specific commit:

```bash
pip install git+https://github.com/musaaj/docx2html.git@COMMIT_SHA
```

For local development and tests:

```bash
pip install -e .[test]
```

## Quick Start

```python
from docx2html import convert_docx

result = convert_docx("example.docx")

print(result.html)
print(result.warnings)
print(result.meta)
```

`result.html` is an HTML body fragment, not a complete HTML document.

## API

### `convert_docx(source, options=None) -> ConvertResult`

Supported `source` types:

- filesystem path as `str`
- `pathlib.Path`
- raw `bytes`
- `bytearray`

Example:

```python
from docx2html import ConvertOptions, convert_docx

result = convert_docx("example.docx", ConvertOptions())
```

### `ConvertOptions`

```python
from docx2html import ConvertOptions

options = ConvertOptions(
    image_mode="inline",
    image_handler=None,
)
```

Fields:

- `image_mode`
  - `"inline"`: embed images as `data:` URLs
  - `"callback"`: delegate image output to `image_handler`
- `image_handler`
  - callable with signature `(data: bytes, filename: str, content_type: str) -> str`
  - required when `image_mode="callback"`

Callback example:

```python
from pathlib import Path

from docx2html import ConvertOptions, convert_docx


def save_image(data: bytes, filename: str, content_type: str) -> str:
    output_dir = Path("assets")
    output_dir.mkdir(exist_ok=True)
    path = output_dir / filename
    path.write_bytes(data)
    return f"/assets/{filename}"


result = convert_docx(
    "example.docx",
    ConvertOptions(image_mode="callback", image_handler=save_image),
)
```

### `ConvertResult`

```python
result.html
result.assets
result.warnings
result.meta
```

Fields:

- `html`: generated HTML body fragment
- `assets`: extracted image asset metadata
- `warnings`: feature warnings emitted during conversion
- `meta`: summary flags such as `has_math`, `has_images`, and `has_shapes`

## Output Contract

The library returns body HTML only.

Example:

```html
<p>Result: <math-span data-latex="\frac{a}{b}">\frac{a}{b}</math-span></p>
```

If you want a standalone HTML file, wrap the fragment yourself:

```python
from docx2html import convert_docx

result = convert_docx("example.docx")

html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <script defer src="https://cdn.jsdelivr.net/npm/mathlive"></script>
</head>
<body>{result.html}</body>
</html>
"""
```

## Supported Features

- paragraphs
- headings
- bold, italic, underline
- line breaks
- ordered and unordered lists
- tables
- images
- inline DrawingML shapes rendered as SVG
- Office Math (`OMML`)

### Math Output

Inline OMML:

```html
<math-span data-latex="\frac{a}{b}">\frac{a}{b}</math-span>
```

Display OMML:

```html
<math-div data-latex="\int_0^1 x^2 dx">\int_0^1 x^2 dx</math-div>
```

Math is emitted as MathLive-compatible HTML with LaTeX stored in `data-latex`.

### Shape Output

Supported inline Word shapes are emitted as inline SVG.

Example:

```html
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 190500 95250" width="20" height="10">
  <rect x="0" y="0" width="190500" height="95250" fill="#336699" stroke="#000000" />
</svg>
```

Current shape scope:

- inline simple shapes: rectangle, rounded rectangle, ellipse, line
- inline grouped shapes when supported children can be rendered
- SVG output rather than HTML/CSS recreation
- floating or anchored drawings remain out of scope
- shape text is not extracted into normal document flow

## OMML Coverage

OMML support is strong for practical DOCX conversion, especially for school/exam-style and general business documents.

Current coverage includes:

- fractions
- radicals
- superscripts, subscripts, combined scripts, and pre-scripts
- accents, bars, delimiters, and group characters
- functions, limits, and n-ary operators
- matrices and equation arrays
- box, border-box, and phantom constructs
- document-level math defaults from `word/settings.xml`
- math run and paragraph properties used by common Word-authored equations

Coverage tracking:

- major object-family status: [OMML_SUPPORT.md](/root/docx2html/OMML_SUPPORT.md)
- property/fidelity debt: [OMML_GAPS.md](/root/docx2html/OMML_GAPS.md)

Practical rating:

- common Word math in real documents: high
- full spec-level fidelity: incomplete

## Warnings

Current warnings include:

- `headers_ignored`
- `footers_ignored`
- `hyperlinks_stripped`
- `unsupported_omml:<tag>`
- `floating_shape_ignored`
- `inline_shape_unsupported:<kind>`
- `inline_shape_text_ignored`

Example:

```python
result = convert_docx("example.docx")

if "hyperlinks_stripped" in result.warnings:
    print("The source document contained hyperlinks, but only visible text was kept.")
```

Unsupported OMML warnings are emitted per tag, for example:

```python
if "unsupported_omml:foo" in result.warnings:
    print("The source document contains an OMML element that is not mapped yet.")
```

## Non-Goals and Limitations

This library does not aim to reproduce Word documents exactly.

Current non-goals:

- header rendering
- footer rendering
- hyperlink preservation
- floating drawings and anchored shapes
- comments
- tracked changes
- text extraction from shapes and text boxes
- page-layout fidelity
- legacy Equation Editor and OLE math

Important notes:

- headers and footers are ignored intentionally
- hyperlinks are reduced to visible text and reported via warnings
- malformed `.docx` files may raise `InvalidDocxError`
- the library targets structured HTML, not print-perfect output

## Error Handling

Invalid or corrupt DOCX files raise `InvalidDocxError`.

```python
from docx2html import convert_docx
from docx2html.errors import InvalidDocxError

try:
    result = convert_docx("broken.docx")
except InvalidDocxError:
    print("The file is not a valid DOCX archive.")
```

## Testing

Run the test suite with:

```bash
pytest
```

Run the corpus regression report for the real documents under `test_docx` with:

```bash
python scripts/corpus_regression.py --report reports/test_docx_regression.md
```

This compares each `.docx` with its sibling `.html` body, summarizes warnings, and flags a few low-noise anomalies such as empty paragraphs or unsupported OMML warnings.

Current corpus baseline under `test_docx`:

- `33` `.docx` files scanned
- `32` valid conversions
- `1` corrupt source DOCX
- `32/32` sibling `.html` bodies in sync
- no remaining unsupported OMML warnings in the current corpus baseline

## CI

This repository includes GitHub Actions CI for:

- tests on Python 3.11, 3.12, and 3.13
- package build verification

## Project Scope

This package is currently optimized for internal use and real document pipelines, not broad WYSIWYG compatibility across every Word feature.
