# Cmath


Test vectors, C99 `<complex.h>` `ctypes` bindings, ULP comparison, C99 `fenv.h` status flag verification, and reporting tools for complex floating-point functions (`acos`, `acosh`, `asin`, `asinh`, `atan`, `atanh`, `cos`, `cosh`, `sin`, `sinh`).

## Repository Layout

```bash
Cmath/
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions build, pytest, and JUnit XML workflow
├── c/
│   └── libm_complex_wrap.c         # C99 wrapper exposing eval_c99_complex over double out-pointers
├── data/
│   └── cmath_testcases.txt         # Complex test vector dataset (<testid> <fn> <re> <im> -> <re> <im> [flags])
├── src/
│   └── cmath_runner_cli.py         # Parser, ULP comparator, fenv flag checker, and CLI runner
├── tests/
│   ├── test_cmath_runner_cli.py    # Tests for --lib loading, signed zeros, subnormal ULPs, and JUnit XML
│   ├── test_cmath_vectors.py       # Parametrized vector checks (branch cuts, ~1e308, asin0217)
│   └── test_high_precision_vectors.py
│                                   # High-precision mpmath reference cross-checks
├── Makefile                        # Build and test automation targets
└── pyproject.toml                  # Project metadata, script entrypoint, and pytest configuration
