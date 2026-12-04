In standard Python `ctypes`, there is no built-in `c_double_complex` type, and returning a C99 `double _Complex` directly by value across ABIs (such as two `XMM` registers on System V `x86_64` vs. a struct/pointer on other targets) is not portable in pure `ctypes` without a small C adapter or struct layout match.

The most reliable way to test C99 `libm` complex functions (`cacos`, `cacosh`, `casin`, etc.) with `run_testcases_with_fenv` and `fenv.h` is a thin C wrapper shared library that accepts/returns `double` pairs (`re`, `im`) while calling the real `<complex.h>` function on the same thread so `feclearexcept` and `fetestexcept` capture hardware status flags accurately.

### 1. C99 `libm` Wrapper (`libm_complex_wrap.c`)

Compile this into a shared library (`libm_complex_wrap.so` on Linux, `libm_complex_wrap.dylib` on macOS):

```c
#include <complex.h>

typedef void (*c99_unary_fn)(double in_re, double in_im, double *out_re, double *out_im);

static void wrap_cacos(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacos(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_cacosh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacosh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_casin(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = casin(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_casinh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = casinh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

void eval_c99_complex(const char *name, double in_re, double in_im, double *out_re, double *out_im) {
    if (!name) return;
    if (__builtin_strcmp(name, "acos") == 0) {
        wrap_cacos(in_re, in_im, out_re, out_im);
    } else if (__builtin_strcmp(name, "acosh") == 0) {
        wrap_cacosh(in_re, in_im, out_re, out_im);
    } else if (__builtin_strcmp(name, "asin") == 0) {
        wrap_casin(in_re, in_im, out_re, out_im);
    } else if (__builtin_strcmp(name, "asinh") == 0) {
        wrap_casinh(in_re, in_im, out_re, out_im);
    }
}

```

Build command:

```bash
cc -O2 -std=c99 -fPIC -shared libm_complex_wrap.c -lm -o libm_complex_wrap.so

```

### 2. Bind via `ctypes` and Run with `run_testcases_with_fenv`

Using out-pointers (`ctypes.c_double`) avoids complex-return ABI mismatches and keeps `in_re` / `in_im` bit-exact (preserving `-0.0`, `inf`, and `nan` payload/sign):

```python
from __future__ import annotations

import ctypes
from pathlib import Path
from typing import Callable


def build_c99_libm_registry(
    wrap_lib_path: str | Path = "./libm_complex_wrap.so",
    func_names: tuple[str, ...] = ("acos", "acosh", "asin", "asinh"),
) -> dict[str, Callable[[complex], complex]]:
    wrap_lib = ctypes.CDLL(str(wrap_lib_path))
    wrap_lib.eval_c99_complex.argtypes = [
        ctypes.c_char_p,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double),
    ]
    wrap_lib.eval_c99_complex.restype = None

    def make_binding(fn_name: str) -> Callable[[complex], complex]:
        encoded = fn_name.encode("ascii")

        def _call(z: complex) -> complex:
            out_re = ctypes.c_double(0.0)
            out_im = ctypes.c_double(0.0)
            wrap_lib.eval_c99_complex(
                encoded,
                ctypes.c_double(z.real),
                ctypes.c_double(z.imag),
                ctypes.byref(out_re),
                ctypes.byref(out_im),
            )
            return complex(out_re.value, out_im.value)

        _call.__name__ = f"c99_{fn_name}"
        return _call

    return {name: make_binding(name) for name in func_names}


if __name__ == "__main__":
    # Assumes CMathTestCase, parse_testcases, and run_testcases_with_fenv are imported/defined
    c99_funcs = build_c99_libm_registry("./libm_complex_wrap.so")
    cases = parse_testcases(Path("cmath_testcases.txt").read_text(encoding="utf-8").splitlines())

    outcomes = run_testcases_with_fenv(
        cases,
        funcs=c99_funcs,
        check_flags=True,
        strict_unexpected_flags=False,
    )

    failures = [(c, r) for c, ok, r in outcomes if not ok]
    print(f"Passed {len(outcomes) - len(failures)}/{len(outcomes)} C99 libm cases")
    for case, reason in failures:
        print(f"[FAIL] {case.testid} ({case.func_name}): {reason}")

```

### Key Practical Details

* **Same-thread `fenv` state:** `feclearexcept`, `eval_c99_complex`, and `fetestexcept` run sequentially on the calling Python thread, so per-thread x87/MXCSR or FPSR exception flags are isolated to each test case.
* **Why `strict_unexpected_flags=False` is often a sensible default:** Different `libm` implementations (glibc, musl, Apple `libm`) sometimes raise `FE_INEXACT` or differ slightly on whether `FE_OVERFLOW` is set when an intermediate calculation overflows before scaling back near `DBL_MAX`.
