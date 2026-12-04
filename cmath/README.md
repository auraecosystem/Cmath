# CMath — Complex Mathematics

Author: Seriki walter Yakub

## Purpose

CMath is the complex-number mathematics subsystem within Cmath. This directory establishes explicit boundaries for complex arithmetic, IEEE 754 behavior, complex elementary functions, precision backends, and conformance testing.

## Architecture

- `core/`: complex values, floating-point representation, IEEE 754 semantics, and error handling.
- `functions/`: trigonometric, hyperbolic, inverse, exponential, logarithmic, square-root, and polar/rectangular operations.
- `precision/`: double, extended, and multiprecision backends.
- `tests/`: parser validation, conformance vectors, branch cuts, special values, overflow, and accuracy.

## Design requirements

1. Preserve signed-zero information; it is observable on complex branch cuts.
2. Define NaN, infinity, subnormal, overflow, underflow, and invalid-operation behavior explicitly.
3. Keep mathematical algorithms separate from precision-specific arithmetic.
4. Make branch-cut behavior and error flags testable.
5. Treat the existing `math/__init__.mth` corpus as source test data; do not rewrite its expected values.
6. Do not claim numerical accuracy until the implementation passes the conformance and accuracy suites.

## Current status

This commit establishes the module layout and documents module responsibilities. It does not yet provide a numerical implementation or claim passing tests. The repository's existing complex-math test corpus is copied into `tests/conformance/` without changing its contents.

## Implementation language

The repository currently contains a `.mth` mathematical test corpus but no established implementation language or build system for CMath. Source-language and ABI decisions should be made before adding implementation files.
