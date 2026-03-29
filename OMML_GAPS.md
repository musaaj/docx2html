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

### 1. Unknown OMML nodes do not consistently warn

Current behavior:

- unsupported OMML elements in `math_omml.py` fall through to `None`
- that risks silent loss of math structure

Desired behavior:

- emit a warning with the unsupported OMML tag name
- degrade safely without broken HTML

Priority: `high`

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

Priority: `high`

## Medium-Priority Gaps

### Border/Box/Phantom property fidelity

Mostly missing:

- `borderBoxPr`
- `boxPr`
- `phantPr`

Current risk:

- the container survives
- visibility/border/strike/hide semantics may not

Priority: `medium`

### Math paragraph and run properties

Mostly missing:

- `oMathParaPr`
- `rPr`
- selected `mathPr`

Current risk:

- display structure survives
- style/layout nuance is dropped

Priority: `medium`

### Function/operator normalization fidelity

Current renderer uses MathLive-friendly LaTeX and postprocessing rules.

Known risks:

- plain-language text can still remain inside math
- some operator/function forms are readable but not canonical
- Word-specific authoring patterns may normalize imperfectly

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

- [ ] `mathPr`
- [ ] `oMathParaPr`
- [ ] `rPr`
- [ ] `ctrlPr`

### Fractions

- [ ] `fPr`
- [ ] `type`
- [ ] `smallFrac`

### Delimiters and Grouping

- [x] basic `dPr` begin/end/separator handling
- [ ] `grow`
- [ ] `shp`
- [ ] full delimiter property fidelity

### Radicals

- [x] radical degree support
- [ ] `degHide`
- [ ] fuller `radPr` handling

### N-ary Operators and Limits

- [x] basic `naryPr` operator/sub/sup/limit placement handling
- [ ] `naryLim`
- [ ] `intLim`
- [ ] `limLoc` fidelity edge cases

### Matrices and Equation Arrays

- [x] matrix rows/cells
- [x] equation array rows
- [ ] `mPr`
- [ ] `mcPr`
- [ ] alignment and spacing properties
- [ ] `eqArrPr`

### Box / Border / Phantom

- [x] basic object support
- [ ] `borderBoxPr`
- [ ] `boxPr`
- [ ] `phantPr`
- [ ] strike/hide/transparency semantics

### Scripts

- [x] `sSup`
- [x] `sSub`
- [x] `sSubSup`
- [x] `sPre`
- [ ] `sSupPr`
- [ ] `sSubPr`
- [ ] `sSubSupPr`
- [ ] `sPrePr`

## Real-World Regression Risks

These have already shown up in real documents:

- delimiters authored in odd Word shapes
- trailing scripts attached to delimiter endings
- Unicode math symbols mixed into OMML text runs
- plain-language text embedded inside math runs
- matrix/alignment fidelity differences between Word and LaTeX output

## Recommended Next Steps

1. Add warning emission for unsupported OMML nodes.
2. Add a test bucket specifically for unsupported-node behavior.
3. Audit property subtrees for:
   - `fPr`
   - `mPr`
   - `mcPr`
   - `eqArrPr`
   - `borderBoxPr`
   - `boxPr`
   - `phantPr`
4. Expand real DOCX fixtures with property-heavy equations from Word.
5. Keep `OMML_SUPPORT.md` for object-family status and use this file for fidelity debt.

## Priority Queue

### Next

- unknown-node warnings
- matrix property coverage
- fraction property coverage

### After That

- box/border/phantom property fidelity
- math paragraph/run property handling

### Later

- advanced spacing and line-break semantics
- full normalization cleanup for Word-authored edge cases
