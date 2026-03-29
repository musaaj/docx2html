# OMML Gap Audit

This file tracks the gap between the current implementation and broader OMML completeness.

`OMML_SUPPORT.md` tracks the major math object families we intentionally implemented.

This file is different:

- it tracks missing OMML property coverage
- it tracks fidelity risks in already-supported math objects
- it tracks parser behavior that should become warnings instead of silent drops

## Summary

Current state:

- major OMML object families used in common Word equations are implemented
- the renderer covers the main school/exam math surface well
- full OMML completeness has not been reached

In practical terms:

- common exam math: strong
- property-level fidelity: incomplete
- arbitrary enterprise/scientific Word math: medium risk

## Current Parser Coverage

Implemented object-level math nodes:

- `oMath`
- `oMathPara`
- `r`
- `f`
- `rad`
- `sSup`
- `sSub`
- `sSubSup`
- `sPre`
- `acc`
- `bar`
- `box`
- `borderBox`
- `d`
- `groupChr`
- `phant`
- `func`
- `limLow`
- `limUpp`
- `nary`
- `m`
- `eqArr`

These are implemented in:

- [math_omml.py](/root/docx2html/docx2html/parse/math_omml.py)
- [math.py](/root/docx2html/docx2html/ir/math.py)
- [mathlive.py](/root/docx2html/docx2html/render/mathlive.py)

## High-Priority Gaps

### 1. Unknown OMML nodes should warn consistently

Current behavior:

- unsupported OMML elements now emit `unsupported_omml:<tag>`
- that closes the silent-drop gap for unknown OMML nodes encountered during math parsing

Desired behavior:

- keep warning behavior stable as new property/object branches are added
- extend warning coverage where supported objects still ignore meaningful sub-properties

Priority: `done`

### 2. Property coverage is partial

Supported objects often ignore their full property subtrees.

Examples already used partially:

- `accPr`
- `barPr`
- `dPr`
- `groupChrPr`
- `naryPr`
- `radPr`

Desired behavior:

- parse and preserve meaningful OMML properties, not just the main object containers

Current progress:

- `accPr`, `barPr`, `dPr`, `groupChrPr`, `naryPr`, and `radPr` are now parsed explicitly rather than sampled by one-off lookups
- selected `ctrlPr` nodes inside those property containers are consumed without warnings
- output is still conservative: only properties with defensible HTML/LaTeX mappings affect rendering

Priority: `high`

### 3. Matrix and equation-array properties are mostly ignored

Known gap areas:

- `mPr`
- `mcPr`
- matrix column alignment and spacing controls
- `eqArrPr`

Current risk:

- matrix content survives
- layout/alignment intent may not

Current progress:

- basic `mPr` parsing is implemented for:
  - `baseJc`
  - `rSp`
  - `rSpRule`
  - `cGp`
  - `cGpRule`
  - `plcHide`
  - `mcs` / `mc` / `mcPr` / `count`
- basic `eqArrPr` parsing is implemented for:
  - `baseJc`
  - `rSp`
  - `rSpRule`
- matrix column alignment now renders through LaTeX `array` column specs
- matrix/equation-array row spacing now renders as LaTeX row spacing

Priority: `medium`

## Medium-Priority Gaps

### Border/Box/Phantom property fidelity

Mostly missing:

- `borderBoxPr`
- `boxPr`
- `phantPr`

Current risk:

- the container survives
- visibility/border/strike/hide semantics may not

Current progress:

- basic `boxPr` parsing is implemented for:
  - `aln`
  - `opEmu`
  - `diff`
  - `brk`
- basic `borderBoxPr` parsing is implemented for:
  - border hide flags
  - strike flags
- basic `phantPr` parsing is implemented for:
  - `show`
  - `zeroAsc`
  - `zeroDesc`
  - `zeroWid`
- rendering uses conservative mappings:
  - plain border boxes still render as `\\boxed{...}`
  - hidden/struck border boxes fall back to the inner expression
  - `show` phantoms render visibly
  - zero-width phantoms render as `\\vphantom{...}`

Priority: `medium`

### Math paragraph and run properties

Mostly missing:

- `oMathParaPr`
- `rPr`
- selected `mathPr`

Current risk:

- display structure survives
- style/layout nuance is dropped

Current progress:

- basic `oMathParaPr` parsing is implemented for:
  - `jc`
- basic `rPr` parsing is implemented for:
  - `nor`
  - `sty`
  - `scr`
  - `lit`
  - selected run-property nodes are consumed without warnings
- normal math runs now avoid function/operator post-normalization and render as explicit normal text
- styled/scripted math runs now preserve common OMML run styling through LaTeX wrappers
- basic document-level `mathPr` parsing is implemented for:
  - `defJc`
  - `smallFrac`
  - `intLim`
  - `naryLim`
- selected `mathPr` defaults now affect:
  - fraction rendering
  - n-ary/integral limit placement
- selected `ctrlPr` nodes are consumed in property loops where they would otherwise warn

Priority: `medium`

### Function/operator normalization fidelity

Current renderer uses MathLive-friendly LaTeX and postprocessing rules.

Known risks:

- plain-language text can still remain inside math
- some operator/function forms are readable but not canonical
- Word-specific authoring patterns may normalize imperfectly

Current progress:

- common function/operator names now normalize directly to canonical LaTeX macros for:
  - `sin`, `cos`, `tan`
  - `cot`, `sec`, `csc`
  - `log`, `ln`
  - `lim`, `max`, `min`, `sup`, `inf`
  - `det`, `dim`, `gcd`, `hom`, `ker`, `Pr`
- unknown function names still fall back to `\\operatorname{...}`

Priority: `medium`

## Lower-Priority / Long-Tail Gaps

These are not necessarily missing object containers, but they are part of broader OMML completeness:

- line-breaking controls
- spacing controls
- literal/display switches
- justification controls
- placeholder visibility controls
- some border/strike/transparency flags

Priority: `low`

## Property Audit Checklist

### Containers and General Properties

- [x] basic `mathPr`
- [x] basic `oMathParaPr`
- [x] basic `rPr`
- [x] selected `ctrlPr`
- [ ] fuller `mathPr` fidelity
- [ ] fuller `oMathParaPr` fidelity
- [ ] fuller `rPr` fidelity
- [ ] fuller `ctrlPr` fidelity

### Fractions

- [x] basic `fPr`
- [x] basic `type`
- [x] basic `smallFrac`
- [ ] fuller fraction layout fidelity

### Delimiters and Grouping

- [x] basic `dPr` begin/end/separator handling
- [x] basic `grow`
- [x] basic `shp` consumption
- [ ] fuller delimiter property fidelity

### Radicals

- [x] radical degree support
- [x] basic `degHide`
- [ ] fuller `radPr` handling

### N-ary Operators and Limits

- [x] basic `naryPr` operator/sub/sup/limit placement handling
- [ ] `naryLim`
- [ ] `intLim`
- [ ] `limLoc` fidelity edge cases

### Matrices and Equation Arrays

- [x] matrix rows/cells
- [x] equation array rows
- [x] basic `mPr`
- [x] basic `mcPr`
- [x] basic alignment and spacing properties
- [x] basic `eqArrPr`
- [ ] fuller `mPr` fidelity
- [ ] fuller `mcPr` fidelity
- [ ] fuller `eqArrPr` fidelity

### Box / Border / Phantom

- [x] basic object support
- [x] basic `borderBoxPr`
- [x] basic `boxPr`
- [x] basic `phantPr`
- [ ] fuller strike/hide/transparency fidelity

### Scripts

- [x] `sSup`
- [x] `sSub`
- [x] `sSubSup`
- [x] `sPre`
- [x] basic `sSupPr`
- [x] basic `sSubPr`
- [x] basic `sSubSupPr`
- [x] basic `sPrePr`
- [ ] fuller script property fidelity

## Real-World Regression Risks

These have already shown up in real documents:

- delimiters authored in odd Word shapes
- trailing scripts attached to delimiter endings
- Unicode math symbols mixed into OMML text runs
- plain-language text embedded inside math runs
- matrix/alignment fidelity differences between Word and LaTeX output

## Recommended Next Steps

1. Add a test bucket specifically for unsupported-node behavior.
2. Audit property subtrees for:
   - `fPr`
   - `mPr`
   - `mcPr`
   - `eqArrPr`
   - `borderBoxPr`
   - `boxPr`
   - `phantPr`
3. Expand real DOCX fixtures with property-heavy equations from Word.
4. Keep `OMML_SUPPORT.md` for object-family status and use this file for fidelity debt.

## Priority Queue

### Next

- function/operator normalization fidelity
- fuller delimiter/radical fidelity

### After That

- box/border/phantom property fidelity
- math paragraph/run property handling

### Later

- advanced spacing and line-break semantics
- full normalization cleanup for Word-authored edge cases
