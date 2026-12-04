#!/usr/bin/env python3
"""C99 complex-libm test runner with floating-point exception checks."""
from __future__ import annotations
import argparse, ctypes, sys
from decimal import Decimal
from pathlib import Path
from typing import Callable, Iterable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from cmath_runner_cli import CMathTestCase, _component_matches, parse_testcases  # noqa: E402

SUPPORTED_FUNCTIONS = ("acos", "acosh", "asin", "asinh", "atan", "atanh", "cos", "cosh", "sin", "sinh")
FLAG_BITS = {"divide-by-zero": 1, "overflow": 2, "invalid": 4}


def build_c99_libm_registry(wrap_lib_path: str | Path,
                            func_names: tuple[str, ...] = SUPPORTED_FUNCTIONS
                            ) -> dict[str, Callable[[complex], complex]]:
    """Load the C wrapper and bind supported C99 complex functions."""
    path = Path(wrap_lib_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"C99 wrapper library not found: {path}")
    lib = ctypes.CDLL(str(path))
    try:
        evaluate = lib.eval_c99_complex_fenv
    except AttributeError as exc:
        raise RuntimeError(f"{path} lacks eval_c99_complex_fenv; run 'make build'") from exc
    evaluate.argtypes = [ctypes.c_char_p, ctypes.c_double, ctypes.c_double,
                         ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double)]
    evaluate.restype = ctypes.c_int
    registry = {}
    for name in func_names:
        if name not in SUPPORTED_FUNCTIONS:
            raise ValueError(f"unsupported C99 function: {name}")
        encoded = name.encode("ascii")
        def bind(function_name: str, function_bytes: bytes):
            def call(z: complex) -> complex:
                re, im = ctypes.c_double(), ctypes.c_double()
                flags = evaluate(function_bytes, z.real, z.imag, ctypes.byref(re), ctypes.byref(im))
                if flags < 0:
                    raise RuntimeError(f"C wrapper rejected {function_name}")
                call.last_flags = flags
                return complex(re.value, im.value)
            call.__name__ = f"c99_{function_name}"
            call.last_flags = 0
            return call
        registry[name] = bind(name, encoded)
    return registry


def run_testcases_with_fenv(cases: Iterable[CMathTestCase], *,
        funcs: dict[str, Callable[[complex], complex]], check_flags: bool = True,
        strict_unexpected_flags: bool = False, max_ulp: Decimal = Decimal("2"),
        subnormal_max_ulp: Decimal = Decimal("4")) -> list[tuple[CMathTestCase, bool, str]]:
    """Return (case, passed, reason) for each vector."""
    outcomes = []
    for case in cases:
        fn = funcs.get(case.func_name)
        if fn is None:
            outcomes.append((case, False, "no C99 binding for this function"))
            continue
        try:
            actual = fn(case.input_val)
        except Exception as exc:
            outcomes.append((case, False, f"C99 call failed: {exc}"))
            continue
        reasons = []
        for component, got, expected, ignore in (
            ("real", actual.real, case.expected_val.real, "ignore-real-sign"),
            ("imag", actual.imag, case.expected_val.imag, "ignore-imag-sign")):
            ok, reason = _component_matches(got, expected, ignore_sign=ignore in case.flags,
                    max_ulp=max_ulp, subnormal_max_ulp=subnormal_max_ulp)
            if not ok:
                reasons.append(f"{component}: {reason}")
        if check_flags:
            got = int(getattr(fn, "last_flags", 0))
            expected = sum(bit for flag, bit in FLAG_BITS.items() if flag in case.flags)
            missing, unexpected = expected & ~got, got & ~expected
            if missing:
                reasons.append("missing fenv flags: " + ", ".join(n for n,b in FLAG_BITS.items() if missing & b))
            if strict_unexpected_flags and unexpected:
                reasons.append("unexpected fenv flags: " + ", ".join(n for n,b in FLAG_BITS.items() if unexpected & b))
        outcomes.append((case, not reasons, "; ".join(reasons)))
    return outcomes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("testfile", nargs="?", type=Path, default=ROOT / "cmath/tests/conformance/cmath_reference.math")
    parser.add_argument("--lib", type=Path, default=ROOT / "build/libm_complex_wrap.so")
    parser.add_argument("--funcs", help="comma-separated C99 functions")
    parser.add_argument("--max-ulp", default="2")
    parser.add_argument("--subnormal-max-ulp", default="4")
    parser.add_argument("--no-check-flags", action="store_true")
    parser.add_argument("--strict-unexpected-flags", action="store_true")
    args = parser.parse_args(argv)
    try:
        cases = parse_testcases(args.testfile.read_text(encoding="utf-8").splitlines())
        names = tuple(x.strip() for x in args.funcs.split(",") if x.strip()) if args.funcs else SUPPORTED_FUNCTIONS
        cases = [c for c in cases if c.func_name in names]
        funcs = build_c99_libm_registry(args.lib, names)
        results = run_testcases_with_fenv(cases, funcs=funcs,
            check_flags=not args.no_check_flags, strict_unexpected_flags=args.strict_unexpected_flags,
            max_ulp=Decimal(args.max_ulp), subnormal_max_ulp=Decimal(args.subnormal_max_ulp))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    failures = [(c, reason) for c, passed, reason in results if not passed]
    print(f"C99 libm: {len(results)-len(failures)}/{len(results)} passed")
    for case, reason in failures:
        print(f"[FAIL] {case.testid} ({case.func_name}): {reason}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
