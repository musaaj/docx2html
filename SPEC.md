# DOCX to HTML V1 Spec

## Goal

Convert `.docx` to body-only HTML for internal use, with Office Math emitted as MathLive-compatible elements.

Math is not a partial feature. The project target is full OMML coverage over time, implemented through a spec-driven parser and renderer pipeline.

## In Scope

- Paragraphs
- Headings
- Bold, italic, underline
- Line breaks
- Ordered and unordered lists
- Tables
- Images
- Office Math (`OMML`)

## Out of Scope

- Headers
- Footers
- Hyperlinks
- Comments
- Tracked changes
- Floating shapes and text boxes
- Page layout fidelity
- Legacy Equation Editor and OLE math

## Output Contract

The library returns body HTML only.

Inline math:

```html
<math-span data-latex="\\frac{a}{b}">\frac{a}{b}</math-span>
```

Display math:

```html
<math-div data-latex="\\int_0^1 x^2 dx">\int_0^1 x^2 dx</math-div>
```

Rules:

- `m:oMath` maps to `<math-span>`
- `m:oMathPara` maps to `<math-div>`
- `data-latex` stores canonical LaTeX
- Inner text repeats the same LaTeX as fallback
- Attribute values and text content must be HTML-escaped

## API

Suggested top-level API:

```python
result = convert_docx(source, options=None)
```

Suggested result shape:

```python
{
    "html": "...",
    "assets": [...],
    "warnings": [...],
    "meta": {
        "has_math": True,
        "has_images": True,
        "unsupported_features": [...],
    },
}
```

## Architecture

Pipeline:

1. Unzip `.docx`
2. Parse `word/document.xml`
3. Resolve styles, numbering, and media references
4. Build internal IR
5. Render IR to HTML

Do not render directly from XML. Use an intermediate representation.

Suggested IR:

```python
Document(blocks=[...])

Paragraph(style="Normal", inlines=[...])
Heading(level=1, inlines=[...])
ListBlock(ordered=True, items=[...])
Table(rows=[...])
Image(src="...", alt="...")

Text("hello")
Bold([...])
Italic([...])
Underline([...])
LineBreak()
MathInline(ast=...)
MathDisplay(ast=...)
```

Math pipeline:

- `OMML -> Math AST -> LaTeX -> <math-span>/<math-div>`

Keep the math AST separate from the general document IR.

## Suggested Package Layout

```text
docx2html/
  __init__.py
  api.py
  options.py
  result.py

  zip_reader.py
  relationships.py
  styles.py
  numbering.py
  media.py

  ir/
    document.py
    blocks.py
    inlines.py
    math.py

  parse/
    document.py
    paragraphs.py
    runs.py
    tables.py
    images.py
    math_omml.py

  render/
    html.py
    mathlive.py
    escaping.py

  convert/
    pipeline.py

  warnings.py
  errors.py
```

## OMML Scope

The long-term target is full OMML support, not a handpicked subset.

The implementation model remains:

- `OMML -> Math AST -> LaTeX -> <math-span>/<math-div>`

Current implementation is only an initial subset. Full support should be tracked against a coverage matrix rather than informal feature notes.

If an OMML construct is unknown:

- Emit a warning
- Preserve best-effort plaintext LaTeX if possible
- Never produce broken HTML
- Record the missing construct in the coverage tracker

## Images

Support one of these output strategies:

- Extract to files
- Callback writer
- Inline base64

Preferred default for internal use: callback writer.

## Warnings

Return warnings instead of silently dropping meaning.

Examples:

- `headers_ignored`
- `footers_ignored`
- `hyperlinks_stripped`
- `legacy_equation_unsupported`
- `unsupported_omml_construct`

## Testing

Use fixture-based tests with golden HTML output.

Minimum fixtures:

- Simple paragraphs
- Headings
- Nested lists
- Tables with merged cells
- Inline formatting
- Inline math
- Display math
- Mixed text and math
- Images
- Math inside tables
- Document with headers and footers present
- Document with hyperlinks present

## Implementation Order

1. Body text and basic runs
2. Headings
3. Lists
4. Tables
5. Images
6. OMML parser framework
7. OMML coverage expansion by element family
8. LaTeX renderer completion
9. MathLive HTML renderer integration
10. Warnings and fixture suite
