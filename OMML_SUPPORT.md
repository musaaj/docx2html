# OMML Support Matrix

This file tracks OMML coverage against the math elements defined in the OOXML math vocabulary.

The project goal is full OMML support. Until that is complete, all new math work should update this file.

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

- The complete OMML math surface is larger than the currently implemented subset.
- The parser should remain spec-driven and table-driven where possible.
- Unsupported constructs should emit warnings and should not silently disappear.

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

## Next Recommended Families

The currently tracked OMML element families in this file are implemented.

Next work should focus on:

1. fidelity gaps in existing mappings
2. OMML property coverage for already supported elements
3. fixture expansion with real-world Word documents

Detailed property/fidelity debt is tracked in [OMML_GAPS.md](/root/docx2html/OMML_GAPS.md).

## References

- ECMA-376 Part 1, Math (`22.1`) defines the OMML vocabulary.
- The OMML math element set includes objects such as `acc`, `bar`, `box`, `borderBox`, `d`, `eqArr`, `f`, `func`, `groupChr`, `limLow`, `limUpp`, `m`, `nary`, `phant`, `rad`, `sPre`, `sSub`, `sSubSup`, `sSup`, `r`, `oMath`, and `oMathPara`.
