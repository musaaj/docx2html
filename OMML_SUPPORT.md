# OMML Support Matrix

This file tracks major OMML object-family coverage against the math elements defined in the OOXML math vocabulary.

It is intentionally high-level.

- Use this file for major object-family status.
- Use `OMML_GAPS.md` for property coverage, fidelity debt, and real-world caveats.

## Status Legend

- `done`: implemented and tested
- `partial`: implemented incompletely or with known fidelity gaps
- `planned`: identified but not implemented yet

## Core Containers

- `oMath`: `done`
- `oMathPara`: `done`
- `r`: `done`

## Scripts and Radicals

- `f`: `done`
- `rad`: `done`
- `sSup`: `done`
- `sSub`: `done`
- `sSubSup`: `done`
- `sPre`: `done`

## Layout and Grouping

- `acc`: `done`
- `bar`: `done`
- `box`: `done`
- `borderBox`: `done`
- `d`: `done`
- `groupChr`: `done`
- `phant`: `done`

## Functions, Limits, and Operators

- `func`: `done`
- `limLow`: `done`
- `limUpp`: `done`
- `nary`: `done`

## Arrays and Matrices

- `eqArr`: `done`
- `m`: `done`

## Notes

- Major OMML object families in the current target scope are implemented.
- The complete OMML math surface is larger than the currently implemented fidelity envelope.
- The parser should remain spec-driven where possible.
- Unsupported constructs should emit warnings and should not silently disappear.
- “done” in this file does not mean perfect Word-fidelity parity for every property variant.

## Current Implemented Subset

The current codebase handles:

- inline/display math containers
- text runs
- fractions
- superscripts
- subscripts
- combined subscript/superscript
- radicals
- accents
- bars
- delimiters
- group characters
- functions
- lower limits
- upper limits
- n-ary operators
- matrices
- equation arrays
- invisible boxes
- border boxes
- phantom content
- pre-sub/superscripts

## Current Assessment

Practical status:

- common Word math in real documents: strong
- broad OMML object-family support: high
- full spec/property fidelity: still incomplete
- current `test_docx` regression baseline: no unsupported OMML warnings across valid source documents

Next work should focus on:

1. fidelity gaps in existing mappings
2. deeper property handling for already-supported objects
3. fixture expansion with real-world Word documents
4. corpus-driven regression fixes

Detailed property/fidelity debt is tracked in [OMML_GAPS.md](/root/docx2html/OMML_GAPS.md).

## References

- ECMA-376 Part 1, Math (`22.1`) defines the OMML vocabulary.
- The OMML math element set includes objects such as `acc`, `bar`, `box`, `borderBox`, `d`, `eqArr`, `f`, `func`, `groupChr`, `limLow`, `limUpp`, `m`, `nary`, `phant`, `rad`, `sPre`, `sSub`, `sSubSup`, `sSup`, `r`, `oMath`, and `oMathPara`.
