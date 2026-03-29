# AGENT.md

## Project

This repository is an internal Python library that converts `.docx` files to body-only HTML.

The primary goal is predictable structured HTML, not Word layout fidelity.

## Current Scope

Supported in v1:

- Paragraphs
- Headings
- Bold, italic, underline
- Line breaks
- Ordered and unordered lists
- Tables
- Images
- Inline DrawingML shapes rendered as SVG
- Office Math (`OMML`)

Out of scope in v1:

- Headers
- Footers
- Hyperlinks
- Comments
- Tracked changes
- Floating shapes and anchored drawings
- Text boxes and shape text extraction
- Page layout fidelity
- Legacy Equation Editor and OLE math

## Math Contract

Math is a first-class feature and the project target is strong practical OMML coverage with fidelity improving over time.

Target output is MathLive-compatible HTML:

```html
<math-span data-latex="\\frac{a}{b}">\frac{a}{b}</math-span>
<math-div data-latex="\\int_0^1 x^2 dx">\int_0^1 x^2 dx</math-div>
```

Rules:

- `m:oMath` maps to `<math-span>`
- `m:oMathPara` maps to `<math-div>`
- `data-latex` contains canonical LaTeX
- The text content repeats the same LaTeX as fallback
- Escape all HTML attribute values and text nodes

Do not make MathLive DOM the internal representation. The internal pipeline should be:

- `OMML -> Math AST -> LaTeX -> HTML`

Full coverage should be tracked in `OMML_SUPPORT.md`.

Property-level and fidelity-level OMML debt should be tracked in `OMML_GAPS.md`.

Do not overstate OMML support as “full spec complete” unless the remaining fidelity debt in `OMML_GAPS.md` is actually closed.

## Shape Contract

Inline, non-floating DrawingML shapes are in scope.

Target output is inline SVG.

Rules:

- simple inline shapes render as SVG
- grouped inline shapes render as a single SVG scene
- floating or anchored drawings are ignored with warnings
- shape text is not extracted into document flow in v1
- do not attempt exact Word drawing fidelity

## Parsing Rules

- Convert only the main document body
- Do not parse or render headers or footers
- Do not preserve hyperlinks in v1
- If hyperlinks are present, preserve visible text and emit a warning
- If unsupported OMML is encountered, emit a warning and degrade safely
- If floating drawings are encountered, emit a warning and ignore them
- Update `OMML_SUPPORT.md` when math coverage changes
- Never emit broken HTML

## Architecture

Do not render directly from OOXML into HTML in one pass.

Use an intermediate representation:

- Document blocks
- Inline content
- Separate math AST

Suggested conversion pipeline:

1. Unzip `.docx`
2. Parse `word/document.xml`
3. Resolve relationships, numbering, styles, and media
4. Build IR
5. Render HTML

## Package Direction

Expected package layout:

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
  warnings.py
  errors.py
  ir/
  parse/
  render/
  convert/
```

## Dependencies

Keep dependencies minimal.

Current required runtime libraries:

- `lxml`
- `Pillow`

Current test dependency:

- `pytest`

Do not add large dependencies unless they remove meaningful implementation risk.

## Testing

Use fixture-based tests.

Minimum fixture coverage:

- Basic paragraphs
- Headings
- Nested lists
- Tables
- Inline formatting
- Inline math
- Display math
- Mixed text and math
- Images
- Inline shapes
- Math inside tables
- Documents containing ignored headers and footers
- Documents containing stripped hyperlinks

Prefer golden HTML assertions for end-to-end conversion tests.

Also use the real-document corpus under `test_docx` and the regression script:

```bash
python scripts/corpus_regression.py --report reports/test_docx_regression.md
```

## Warnings

Expose warnings rather than silently dropping behavior.

Expected warning identifiers include:

- `headers_ignored`
- `footers_ignored`
- `hyperlinks_stripped`
- `unsupported_omml:<tag>`
- `floating_shape_ignored`
- `inline_shape_unsupported:<kind>`
- `inline_shape_text_ignored`

## Implementation Priorities

Build in this order:

1. Body text and basic runs
2. Headings
3. Lists
4. Tables
5. Images
6. Inline shapes
7. OMML parser
8. LaTeX renderer
9. MathLive HTML renderer
10. Fixture suite and warnings

## Working Rules For Agents

- Preserve the scope above unless the user explicitly changes it
- Prefer semantic HTML over visual HTML hacks
- Keep the parser and renderer separate
- Keep math handling isolated from general inline parsing
- Keep shape parsing/rendering isolated from the image path where possible
- Prefer spec-driven OMML parser expansion over one-off special cases
- Do not introduce support for headers, footers, or links unless requested
- Update `SPEC.md` if the contract changes materially

## Commands

Install runtime dependencies:

```bash
pip install -e .
```

Install test dependencies:

```bash
pip install -e .[test]
```

Run tests:

```bash
pytest
```
