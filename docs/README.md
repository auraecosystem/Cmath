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
```
Here are a `pyproject.toml` and `README.md` tailored to the `auraecosystem/Cmath` layout (`c/`, `data/`, `src/`, `tests/`, `Makefile`, and `.github/workflows/ci.yml`).

### 1. `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "auraecosystem-cmath"
version = "0.1.0"
description = "CPython-format complex math test vectors, C99 libm ctypes wrapper, ULP comparator, and fenv test runner."
readme = "README.md"
requires-python = ">=3.10"
dependencies = []

[project.optional-dependencies]
test = [
    "pytest>=8.0",
    "mpmath>=1.3",
]

[project.scripts]
cmath-runner = "cmath_runner_cli:main"

[tool.setuptools]
package-dir = {"" = "src"}
py-modules = ["cmath_runner_cli"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "tests"]
addopts = "-ra --strict-markers"
markers = [
    "c99_lib: tests requiring a compiled C99 complex wrapper shared library",
    "mpmath_oracle: tests cross-checking expected vectors against mpmath high-precision evaluation",
]

```

### 2. `README.md`

```markdown
# Cmath

Test vectors, C99 `<complex.h>` `ctypes` bindings, ULP comparison, C99 `fenv.h` status flag verification, and reporting tools for complex floating-point functions (`acos`, `acosh`, `asin`, `asinh`, `atan`, `atanh`, `cos`, `cosh`, `sin`, `sinh`).

## Repository Layout

```text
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

```

## Build Targets (`Makefile`)

* `make build` — Compiles `c/libm_complex_wrap.c` into `build/libm_complex_wrap.so` (Linux) or `build/libm_complex_wrap.dylib` (macOS) using `cc -O2 -std=c99 -fPIC -lm`.
* `make test` — Builds the shared library and runs `pytest -v tests` with JUnit XML output at `build/reports/junit-pytest.xml`.
* `make run-cli` — Runs `src/cmath_runner_cli.py` against `TESTFILE` (default `data/cmath_testcases.txt`) and writes JUnit XML to `build/reports/junit-cmath.xml`.
* `make run-cli-lib` — Builds the C99 wrapper library and runs the CLI with `--lib`, `--check-flags`, ULP thresholds, and JUnit XML reporting.
* `make clean` — Removes `build/`, `.pytest_cache/`, and `__pycache__/` directories.

## CLI Flags (`src/cmath_runner_cli.py`)

```text
usage: cmath_runner_cli.py [-h] [--lib LIB] [--lib-funcs LIB_FUNCS] [--funcs FUNCS]
                           [--max-ulp MAX_ULP] [--subnormal-max-ulp SUBNORMAL_MAX_ULP]
                           [--check-flags] [--strict-unexpected-flags]
                           [--format {text,json,junit}] [--output OUTPUT] [--fail-only]
                           testfile

```

| Flag / Argument | Default | Description |
| --- | --- | --- |
| `testfile` | *required* | Path to `cmath_testcases.txt` or a subset vector file |
| `--lib` | `None` | Path to compiled C99 complex wrapper shared library (`.so` / `.dylib`) |
| `--lib-funcs` | `acos,acosh,asin,asinh,atan,atanh,cos,cosh,sin,sinh` | Comma-separated function names bound from `--lib` |
| `--funcs` | *all* | Comma-separated filter of test functions to execute |
| `--max-ulp` | `2` | Maximum allowed IEEE 754 `double` ULP distance for normal values (`|x| >= 2^-1022`) |
| `--subnormal-max-ulp` | `4` | Maximum allowed IEEE 754 `double` ULP distance for subnormal values (`|x| < 2^-1022`) |
| `--check-flags` | `False` | Clear and inspect C99 `fenv.h` flags (`divide-by-zero`, `overflow`, `invalid`) via `ctypes` |
| `--strict-unexpected-flags` | `False` | Fail when unmonitored/unlisted C99 floating-point exception flags are raised |
| `--format` | `text` | Report output format: `text`, `json`, or `junit` |
| `--output` | `stdout` | Output file path for `json` or `junit` reports |
| `--fail-only` | `False` | In `text` mode, print only failed or errored test cases |

## Quickstart Examples

```bash
# Install test dependencies
pip install -e ".[test]"

# Run pytest suite
make test

# Run C99 libm wrapper with fenv flag verification and JSON output
PYTHONPATH=src python3 src/cmath_runner_cli.py data/cmath_testcases.txt \
  --lib build/libm_complex_wrap.so \
  --funcs acos,acosh,asin \
  --check-flags \
  --format json \
  --output build/reports/cmath-report.json

```

```

<FollowUp label="Want a macOS / multi-OS matrix job added to ci.yml?" query="Extend the GitHub Actions ci.yml workflow with a matrix across ubuntu-latest and macos-latest to test both .so and .dylib builds."/>

<ElicitationsGroup message="How would you like to continue with auraecosystem/Cmath?">
  <Elicitation label="Add a macOS / multi-OS matrix job to ci.yml" query="Extend the GitHub Actions ci.yml workflow with a matrix across ubuntu-latest and macos-latest to test both .so and .dylib builds."/>
  <Elicitation label="Add a differential comparison mode against C99 libm" query="Add a --diff-c99 CLI flag to cmath_runner_cli.py that compares Python cmath against --lib C99 libm on every test case."/>
</ElicitationsGroup>

```
