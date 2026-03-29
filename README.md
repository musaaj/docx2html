# docx2html

`docx2html` is a Python library for converting `.docx` files into HTML body fragments.

It is designed for structured document extraction rather than Word layout fidelity. The library is especially aimed at internal pipelines that need:

- clean paragraphs, headings, lists, tables, and images
- Office Math (`OMML`) converted into MathLive-friendly HTML
- predictable warnings for ignored or stripped features

## Status

This project is usable, but it is still opinionated and narrow in scope.

Current focus:

- semantic HTML over pixel-perfect reproduction
- modern DOCX math via OMML
- internal-use workflows

## Install

Install directly from GitHub:

```bash
pip install git+https://github.com/OWNER/REPO.git
```

For repeatable installs, use a tag:

```bash
pip install git+https://github.com/OWNER/REPO.git@v0.1.0
```

You can also install a specific commit:

```bash
pip install git+https://github.com/OWNER/REPO.git@COMMIT_SHA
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
- `meta`: summary flags such as `has_math` and `has_images`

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

## Warnings

Current warnings include:

- `headers_ignored`
- `footers_ignored`
- `hyperlinks_stripped`

Example:

```python
result = convert_docx("example.docx")

if "hyperlinks_stripped" in result.warnings:
    print("The source document contained hyperlinks, but only visible text was kept.")
```

## Non-Goals and Limitations

This library does not aim to reproduce Word documents exactly.

Current non-goals:

- header rendering
- footer rendering
- hyperlink preservation
- comments
- tracked changes
- floating shapes and text boxes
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

## CI

This repository includes GitHub Actions CI for:

- tests on Python 3.11, 3.12, and 3.13
- package build verification

## Project Scope

This package is currently optimized for internal use and real document pipelines, not broad WYSIWYG compatibility across every Word feature.
