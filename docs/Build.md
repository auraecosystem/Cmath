In CPython's `Lib/test/cmath_testcases.txt`, `asin0217` is the truncated line immediately following `asin0216`:

```text
asin0216 asin 0.80843929176985907 1.0150851827767876e+308 -> 7.9642507396113875e-309 709.90432835561637
asin0217 asin 0.43699527687836515 -4.9612941928361085e+307 -> 8.8080903861176145e-309 -709.18844637371574

```

### Verification of the Output (`asin0217`)

For $z = x + iy$ with $x = 0.43699527687836515$ and $y = -4.9612941928361085 \times 10^{307}$ (where $\vert{}y\vert{} \gg \vert{}x\vert{}$ and $\vert{}y\vert{} \sim 10^{307}$):

* **Real part ($\operatorname{Re}(\arcsin z)$):**
In the large-$\vert{}y\vert{}$ asymptotic regime ($\vert{}y\vert{} \gg 1$), $\arcsin(x + iy)$ behaves as:

$$\operatorname{Re}(\arcsin(x + iy)) \approx \frac{x}{\vert{}y\vert{}}$$



Evaluating with IEEE 754 double precision:

$$\frac{0.43699527687836515}{4.9612941928361085 \times 10^{307}} = 8.8080903861176145 \times 10^{-309}$$

In CPython's `Lib/test/cmath_testcases.txt`, `asin0217` is the truncated line immediately following `asin0216`:

```text
asin0216 asin 0.80843929176985907 1.0150851827767876e+308 -> 7.9642507396113875e-309 709.90432835561637
asin0217 asin 0.43699527687836515 -4.9612941928361085e+307 -> 8.8080903861176145e-309 -709.18844637371574

```

### Verification of the Output (`asin0217`)

For $z = x + iy$ with $x = 0.43699527687836515$ and $y = -4.9612941928361085 \times 10^{307}$ (where $\vert{}y\vert{} \gg \vert{}x\vert{}$ and $\vert{}y\vert{} \sim 10^{307}$):

* **Real part ($\operatorname{Re}(\arcsin z)$):**
In the large-$\vert{}y\vert{}$ asymptotic regime ($\vert{}y\vert{} \gg 1$), $\arcsin(x + iy)$ behaves as:

$$\operatorname{Re}(\arcsin(x + iy)) \approx \frac{x}{\vert{}y\vert{}}$$



Evaluating with IEEE 754 double precision:

$$\frac{0.43699527687836515}{4.9612941928361085 \times 10^{307}} = 8.8080903861176145 \times 10^{-309}$$

*(Note: Since the normal double threshold is $\approx 2.2250738585072014 \times 10^{-308}$, this result is a subnormal IEEE 754 `double`.)*
* **Imaginary part ($\operatorname{Im}(\arcsin z)$):**
For large $\vert{}y\vert{}$, $\operatorname{Im}(\arcsin(x + iy)) \approx \operatorname{sgn}(y)\ln(2\vert{}y\vert{})$:

$$-\ln\!\left(2 \times 4.9612941928361085 \times 10^{307}\right) = -709.18844637371574$$

*(Note: Since the normal double threshold is $\approx 2.2250738585072014 \times 10^{-308}$, this result is a subnormal IEEE 754 `double`.)*
* **Imaginary part ($\operatorname{Im}(\arcsin z)$):**
For large $\vert{}y\vert{}$, $\operatorname{Im}(\arcsin(x + iy)) \approx \operatorname{sgn}(y)\ln(2\vert{}y\vert{})$:

$$-\ln\!\left(2 \times 4.9612941928361085 \times 10^{307}\right) = -709.18844637371574$$
Here is an extension to the `cmath` test runner using `ctypes` to call `feclearexcept` and `fetestexcept` from the C math/runtime library (`libm` / `libc`) and verify `divide-by-zero`, `overflow`, and `invalid` flags.

### Architectural Caveats Before Running

* **Architecture-dependent `FE_*` bitmasks:** Unlike IEEE 754 bit layouts, C99 `FE_INVALID`, `FE_DIVBYZERO`, and `FE_OVERFLOW` bitmasks are defined per platform/ABI in `<fenv.h>` (for example, `0x01`, `0x04`, `0x08` on `x86_64` / `aarch64` glibc, versus different values on other targets or `musl`). The helper below resolves them dynamically from a small C probe via `cc` when available, with a fallback table.
* **Python `cmath` vs. C99 `fenv`:** Python's `cmath` calls C99 `libm` complex functions under the hood, but CPython itself or runtime wrappers may clear or touch status bits on certain paths, and `mpmath` / pure-Python implementations do not set hardware `fenv` flags. Flag verification is strictest when testing a `ctypes` C `libm` wrapper or a custom C function directly.

### Extended Runner with `ctypes` and `fenv.h`

```python
from __future__ import annotations

import cmath
import ctypes
import ctypes.util
import math
import platform
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable


@dataclass(frozen=True)
class CMathTestCase:
    testid: str
    func_name: str
    input_val: complex
    expected_val: complex
    flags: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class FEnvMasks:
    invalid: int
    divbyzero: int
    overflow: int

    @property
    def all_monitored(self) -> int:
        return self.invalid | self.divbyzero | self.overflow


def _probe_fenv_masks_via_cc() -> FEnvMasks | None:
    """Compile a tiny helper to query exact <fenv.h> bitmasks for the current ABI."""
    c_src = r"""
#include <fenv.h>
#include <stdio.h>
int main(void) {
#if defined(FE_INVALID) && defined(FE_DIVBYZERO) && defined(FE_OVERFLOW)
    printf("%d %d %d\n", (int)FE_INVALID, (int)FE_DIVBYZERO, (int)FE_OVERFLOW);
    return 0;
#else
    return 1;
#endif
}
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = Path(tmpdir) / "fenv_probe.c"
        bin_path = Path(tmpdir) / "fenv_probe"
        src_path.write_text(c_src, encoding="utf-8")
        try:
            subprocess.run(
                ["cc", "-O2", str(src_path), "-lm", "-o", str(bin_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            out = subprocess.run(
                [str(bin_path)],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            inv, dbz, ovf = (int(x) for x in out.split())
            return FEnvMasks(invalid=inv, divbyzero=dbz, overflow=ovf)
        except (OSError, subprocess.SubprocessError, ValueError):
            return None


def load_fenv_library() -> tuple[ctypes.CDLL, FEnvMasks]:
    """Load libm/libc via ctypes and resolve FE_INVALID, FE_DIVBYZERO, FE_OVERFLOW."""
    lib_path = ctypes.util.find_library("m") or ctypes.util.find_library("c")
    lib = ctypes.CDLL(lib_path) if lib_path else ctypes.CDLL(None)

    lib.feclearexcept.argtypes = [ctypes.c_int]
    lib.feclearexcept.restype = ctypes.c_int
    lib.fetestexcept.argtypes = [ctypes.c_int]
    lib.fetestexcept.restype = ctypes.c_int

    masks = _probe_fenv_masks_via_cc()
    if masks is None:
        machine = platform.machine().lower()
        if machine in ("x86_64", "amd64", "aarch64", "arm64"):
            masks = FEnvMasks(invalid=0x01, divbyzero=0x04, overflow=0x08)
        else:
            masks = FEnvMasks(invalid=0x01, divbyzero=0x04, overflow=0x08)

    return lib, masks


FLAG_TO_C99_NAME = {
    "divide-by-zero": "FE_DIVBYZERO",
    "overflow": "FE_OVERFLOW",
    "invalid": "FE_INVALID",
}


def decode_raised_flags(raised_mask: int, masks: FEnvMasks) -> set[str]:
    raised: set[str] = set()
    if raised_mask & masks.divbyzero:
        raised.add("divide-by-zero")
    if raised_mask & masks.overflow:
        raised.add("overflow")
    if raised_mask & masks.invalid:
        raised.add("invalid")
    return raised


def parse_float_exact(token: str) -> float:
    val = float(token)
    if val == 0.0:
        return math.copysign(0.0, -1.0 if token.lstrip().startswith("-") else 1.0)
    return val


def parse_complex_pair(real_tok: str, imag_tok: str) -> complex:
    return complex(parse_float_exact(real_tok), parse_float_exact(imag_tok))


def parse_testcases(lines: Iterable[str]) -> list[CMathTestCase]:
    cases: list[CMathTestCase] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("--") or line.startswith("#") or line.startswith("-"):
            continue
        if "->" not in line:
            continue

        lhs, rhs = line.split("->", 1)
        lhs_parts = lhs.split()
        rhs_parts = rhs.split()
        if len(lhs_parts) != 4 or len(rhs_parts) < 2:
            continue

        testid, func_name, in_re, in_im = lhs_parts
        out_re, out_im, *flag_tokens = rhs_parts
        cases.append(
            CMathTestCase(
                testid=testid,
                func_name=func_name,
                input_val=parse_complex_pair(in_re, in_im),
                expected_val=parse_complex_pair(out_re, out_im),
                flags=frozenset(tok.strip() for tok in flag_tokens if tok.strip()),
            )
        )
    return cases


def _component_matches(
    actual: float,
    expected: float,
    *,
    ignore_sign: bool,
    rel_tol: float = 1e-12,
    abs_tol: float = 0.0,
) -> bool:
    if math.isnan(expected):
        return math.isnan(actual)
    if math.isnan(actual):
        return False
    if math.isinf(expected):
        if not math.isinf(actual):
            return False
        return True if ignore_sign else math.copysign(1.0, actual) == math.copysign(1.0, expected)
    if math.isinf(actual):
        return False
    if expected == 0.0:
        if actual != 0.0:
            return math.isclose(actual, expected, rel_tol=0.0, abs_tol=max(abs_tol, 1e-323))
        return True if ignore_sign else math.copysign(1.0, actual) == math.copysign(1.0, expected)
    if ignore_sign:
        actual, expected = abs(actual), abs(expected)
    return math.isclose(actual, expected, rel_tol=rel_tol, abs_tol=abs_tol)


def compare_complex(actual: complex, expected: complex, flags: frozenset[str]) -> tuple[bool, str]:
    re_ok = _component_matches(
        actual.real, expected.real, ignore_sign="ignore-real-sign" in flags
    )
    im_ok = _component_matches(
        actual.imag, expected.imag, ignore_sign="ignore-imag-sign" in flags
    )
    if re_ok and im_ok:
        return True, ""
    return False, f"value mismatch: expected {expected!r}, got {actual!r}"


def verify_fenv_flags(
    expected_flags: frozenset[str],
    actual_raised: set[str],
    *,
    strict_unexpected: bool = False,
) -> tuple[bool, str]:
    monitored_expected = expected_flags & set(FLAG_TO_C99_NAME)
    missing = sorted(monitored_expected - actual_raised)
    unexpected = sorted(actual_raised - monitored_expected)

    if missing:
        return False, f"missing expected fenv flags: {missing} (raised={sorted(actual_raised)})"
    if strict_unexpected and unexpected:
        return False, f"unexpected fenv flags raised: {unexpected} (expected={sorted(monitored_expected)})"
    return True, ""


def run_testcases_with_fenv(
    cases: Iterable[CMathTestCase],
    funcs: dict[str, Callable[[complex], complex]] | None = None,
    *,
    check_flags: bool = True,
    strict_unexpected_flags: bool = False,
) -> list[tuple[CMathTestCase, bool, str]]:
    registry: dict[str, Callable[[complex], complex]] = {
        name: getattr(cmath, name)
        for name in dir(cmath)
        if not name.startswith("_") and callable(getattr(cmath, name))
    }
    if funcs:
        registry.update(funcs)

    lib, masks = load_fenv_library()
    results: list[tuple[CMathTestCase, bool, str]] = []

    for case in cases:
        fn = registry.get(case.func_name)
        if fn is None:
            results.append((case, False, f"unsupported function {case.func_name!r}"))
            continue

        lib.feclearexcept(masks.all_monitored)
        try:
            actual = fn(case.input_val)
        except Exception as exc:
            results.append((case, False, f"raised {type(exc).__name__}: {exc}"))
            continue

        raised_mask = lib.fetestexcept(masks.all_monitored)
        actual_raised = decode_raised_flags(raised_mask, masks)

        val_ok, val_reason = compare_complex(actual, case.expected_val, case.flags)
        if not val_ok:
            results.append((case, False, val_reason))
            continue

        if check_flags:
            flag_ok, flag_reason = verify_fenv_flags(
                case.flags,
                actual_raised,
                strict_unexpected=strict_unexpected_flags,
            )
            if not flag_ok:
                results.append((case, False, flag_reason))
                continue

        results.append((case, True, ""))

    return results

```

### How Flag Checking Works

* **Clear-before-call & read-after-call:** Before invoking `fn(case.input_val)`, `feclearexcept(masks.all_monitored)` clears prior sticky exception flags (`FE_INVALID`, `FE_DIVBYZERO`, `FE_OVERFLOW`). Immediately after `fn(...)` returns, `fetestexcept(masks.all_monitored)` reads the status bits set during evaluation.
* **Required vs. strict mode:** `verify_fenv_flags` ensures every flag listed on the test line (`divide-by-zero`, `overflow`, `invalid`) was raised. Set `strict_unexpected_flags=True` when testing a C implementation that must not raise unlisted status bits.
* 
In CPython's `Lib/test/cmath_testcases.txt`, `asin0217` is the truncated line immediately following `asin0216`:

```text
asin0216 asin 0.80843929176985907 1.0150851827767876e+308 -> 7.9642507396113875e-309 709.90432835561637
asin0217 asin 0.43699527687836515 -4.9612941928361085e+307 -> 8.8080903861176145e-309 -709.18844637371574

```

### Verification of the Output (`asin0217`)

For $z = x + iy$ with $x = 0.43699527687836515$ and $y = -4.9612941928361085 \times 10^{307}$ (where $\vert{}y\vert{} \gg \vert{}x\vert{}$ and $\vert{}y\vert{} \sim 10^{307}$):

* **Real part ($\operatorname{Re}(\arcsin z)$):**
In the large-$\vert{}y\vert{}$ asymptotic regime ($\vert{}y\vert{} \gg 1$), $\arcsin(x + iy)$ behaves as:

$$\operatorname{Re}(\arcsin(x + iy)) \approx \frac{x}{\vert{}y\vert{}}$$



Evaluating with IEEE 754 double precision:

$$\frac{0.43699527687836515}{4.9612941928361085 \times 10^{307}} = 8.8080903861176145 \times 10^{-309}$$

In CPython's `Lib/test/cmath_testcases.txt`, `asin0217` is the truncated line immediately following `asin0216`:

```text
asin0216 asin 0.80843929176985907 1.0150851827767876e+308 -> 7.9642507396113875e-309 709.90432835561637
asin0217 asin 0.43699527687836515 -4.9612941928361085e+307 -> 8.8080903861176145e-309 -709.18844637371574

```

### Verification of the Output (`asin0217`)

For $z = x + iy$ with $x = 0.43699527687836515$ and $y = -4.9612941928361085 \times 10^{307}$ (where $\vert{}y\vert{} \gg \vert{}x\vert{}$ and $\vert{}y\vert{} \sim 10^{307}$):

* **Real part ($\operatorname{Re}(\arcsin z)$):**
In the large-$\vert{}y\vert{}$ asymptotic regime ($\vert{}y\vert{} \gg 1$), $\arcsin(x + iy)$ behaves as:

$$\operatorname{Re}(\arcsin(x + iy)) \approx \frac{x}{\vert{}y\vert{}}$$



Evaluating with IEEE 754 double precision:

$$\frac{0.43699527687836515}{4.9612941928361085 \times 10^{307}} = 8.8080903861176145 \times 10^{-309}$$



*(Note: Since the normal double threshold is $\approx 2.2250738585072014 \times 10^{-308}$, this result is a subnormal IEEE 754 `double`.)*
* **Imaginary part ($\operatorname{Im}(\arcsin z)$):**
For large $\vert{}y\vert{}$, $\operatorname{Im}(\arcsin(x + iy)) \approx \operatorname{sgn}(y)\ln(2\vert{}y\vert{})$:

$$-\ln\!\left(2 \times 4.9612941928361085 \times 10^{307}\right) = -709.18844637371574$$

*(Note: Since the normal double threshold is $\approx 2.2250738585072014 \times 10^{-308}$, this result is a subnormal IEEE 754 `double`.)*
* **Imaginary part ($\operatorname{Im}(\arcsin z)$):**
For large $\vert{}y\vert{}$, $\operatorname{Im}(\arcsin(x + iy)) \approx \operatorname{sgn}(y)\ln(2\vert{}y\vert{})$:

$$-\ln\!\left(2 \times 4.9612941928361085 \times 10^{307}\right) = -709.18844637371574$$
