from __future__ import annotations

import ctypes
from pathlib import Path
from typing import Callable

C99_COMPLEX_FUNCS: tuple[str, ...] = (
    "acos",
    "acosh",
    "asin",
    "asinh",
    "atan",
    "atanh",
    "cos",
    "cosh",
    "sin",
    "sinh",
)


def build_c99_libm_registry(
    wrap_lib_path: str | Path = "./libm_complex_wrap.so",
    func_names: tuple[str, ...] = C99_COMPLEX_FUNCS,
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
    # Assumes parse_testcases and run_testcases_with_fenv are defined in the same module or imported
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
        print(f"[FAIL] {case.testid} ({case.func_name}): {reason}"}
    
