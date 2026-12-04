from __future__ import annotations

import argparse
import cmath
import ctypes
import ctypes.util
import json
import math
import platform
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Callable, Iterable

_SUBNORMAL_BOUND_POW2 = -1022
_SUBNORMAL_ULP_POW2 = -1074
_NORMAL_MANTISSA_BITS = 52

FLAG_TO_C99_NAME = {
    "divide-by-zero": "FE_DIVBYZERO",
    "overflow": "FE_OVERFLOW",
    "invalid": "FE_INVALID",
}


@dataclass(frozen=True)
class CMathTestCase:
    testid: str
    func_name: str
    input_val: complex
    expected_val: complex
    flags: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class TestOutcome:
    case: CMathTestCase
    passed: bool
    status: str  # "passed" | "failed" | "error"
    reason: str
    duration_sec: float
    actual_val: complex | None = None
    re_ulp: str | None = None
    im_ulp: str | None = None
    raised_flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class FEnvMasks:
    invalid: int
    divbyzero: int
    overflow: int

    @property
    def all_monitored(self) -> int:
        return self.invalid | self.divbyzero | self.overflow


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


def _double_ulp_decimal(expected_float: float) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 120
        two = Decimal(2)
        mag = abs(expected_float)
        if mag == 0.0 or mag < math.ldexp(1.0, _SUBNORMAL_BOUND_POW2):
            return two ** _SUBNORMAL_ULP_POW2
        _, exp = math.frexp(mag)
        return two ** (exp - 1 - _NORMAL_MANTISSA_BITS)


def ulp_distance_double(actual: float, expected: float) -> Decimal | None:
    if math.isnan(actual) or math.isnan(expected):
        return None
    if math.isinf(actual) or math.isinf(expected):
        return Decimal(0) if (math.isinf(actual) and math.isinf(expected) and actual == expected) else None

    with localcontext() as ctx:
        ctx.prec = 120
        diff = abs(Decimal.from_float(actual) - Decimal.from_float(expected))
        return diff / _double_ulp_decimal(expected)


def _component_matches_ulp(
    actual: float,
    expected: float,
    *,
    ignore_sign: bool,
    max_ulp: Decimal,
    subnormal_max_ulp: Decimal,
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

    if expected == 0.0 and actual == 0.0:
        if ignore_sign:
            return True
        return math.copysign(1.0, actual) == math.copysign(1.0, expected)

    if ignore_sign:
        actual = abs(actual)
        expected = abs(expected)

    dist = ulp_distance_double(actual, expected)
    if dist is None:
        return False

    is_subnormal = abs(expected) < math.ldexp(1.0, _SUBNORMAL_BOUND_POW2)
    threshold = subnormal_max_ulp if is_subnormal else max_ulp
    return dist <= threshold


def compare_complex_ulp(
    actual: complex,
    expected: complex,
    flags: frozenset[str],
    *,
    max_ulp: Decimal,
    subnormal_max_ulp: Decimal,
) -> tuple[bool, str, Decimal | None, Decimal | None]:
    re_ok = _component_matches_ulp(
        actual.real,
        expected.real,
        ignore_sign="ignore-real-sign" in flags,
        max_ulp=max_ulp,
        subnormal_max_ulp=subnormal_max_ulp,
    )
    im_ok = _component_matches_ulp(
        actual.imag,
        expected.imag,
        ignore_sign="ignore-imag-sign" in flags,
        max_ulp=max_ulp,
        subnormal_max_ulp=subnormal_max_ulp,
    )
    re_ulp = ulp_distance_double(actual.real, expected.real)
    im_ulp = ulp_distance_double(actual.imag, expected.imag)

    if re_ok and im_ok:
        return True, "", re_ulp, im_ulp

    reason = (
        f"ULP mismatch (max_ulp={max_ulp}, subnormal_max_ulp={subnormal_max_ulp}): "
        f"expected {expected!r}, got {actual!r} [re_ulp={re_ulp}, im_ulp={im_ulp}]"
    )
    return False, reason, re_ulp, im_ulp


def _probe_fenv_masks_via_cc() -> FEnvMasks | None:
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
    lib_path = ctypes.util.find_library("m") or ctypes.util.find_library("c")
    lib = ctypes.CDLL(lib_path) if lib_path else ctypes.CDLL(None)
    lib.feclearexcept.argtypes = [ctypes.c_int]
    lib.feclearexcept.restype = ctypes.c_int
    lib.fetestexcept.argtypes = [ctypes.c_int]
    lib.fetestexcept.restype = ctypes.c_int

    masks = _probe_fenv_masks_via_cc()
    if masks is None:
        platform.machine().lower()
        masks = FEnvMasks(invalid=0x01, divbyzero=0x04, overflow=0x08)
    return lib, masks


def decode_raised_flags(raised_mask: int, masks: FEnvMasks) -> tuple[str, ...]:
    raised: list[str] = []
    if raised_mask & masks.divbyzero:
        raised.append("divide-by-zero")
    if raised_mask & masks.overflow:
        raised.append("overflow")
    if raised_mask & masks.invalid:
        raised.append("invalid")
    return tuple(raised)


def verify_fenv_flags(
    expected_flags: frozenset[str],
    actual_raised: set[str],
    *,
    strict_unexpected: bool,
) -> tuple[bool, str]:
    monitored_expected = expected_flags & set(FLAG_TO_C99_NAME)
    missing = sorted(monitored_expected - actual_raised)
    unexpected = sorted(actual_raised - monitored_expected)
    if missing:
        return False, f"missing expected fenv flags: {missing} (raised={sorted(actual_raised)})"
    if strict_unexpected and unexpected:
        return False, f"unexpected fenv flags raised: {unexpected} (expected={sorted(monitored_expected)})"
    return True, ""


def execute_testcases(
    cases: Iterable[CMathTestCase],
    *,
    max_ulp: Decimal = Decimal("2"),
    subnormal_max_ulp: Decimal = Decimal("4"),
    check_flags: bool = False,
    strict_unexpected_flags: bool = False,
    funcs: dict[str, Callable[[complex], complex]] | None = None,
) -> list[TestOutcome]:
    registry: dict[str, Callable[[complex], complex]] = {
        name: getattr(cmath, name)
        for name in dir(cmath)
        if not name.startswith("_") and callable(getattr(cmath, name))
    }
    if funcs:
        registry.update(funcs)

    fenv_ctx = load_fenv_library() if check_flags else None
    outcomes: list[TestOutcome] = []

    for case in cases:
        t0 = time.perf_counter()
        fn = registry.get(case.func_name)
        if fn is None:
            outcomes.append(
                TestOutcome(
                    case=case,
                    passed=False,
                    status="error",
                    reason=f"unsupported function {case.func_name!r}",
                    duration_sec=time.perf_counter() - t0,
                )
            )
            continue

        if fenv_ctx is not None:
            lib, masks = fenv_ctx
            lib.feclearexcept(masks.all_monitored)

        try:
            actual = fn(case.input_val)
        except Exception as exc:
            outcomes.append(
                TestOutcome(
                    case=case,
                    passed=False,
                    status="error",
                    reason=f"raised {type(exc).__name__}: {exc}",
                    duration_sec=time.perf_counter() - t0,
                )
            )
            continue

        raised_tuple: tuple[str, ...] = ()
        if fenv_ctx is not None:
            lib, masks = fenv_ctx
            raised_tuple = decode_raised_flags(lib.fetestexcept(masks.all_monitored), masks)

        val_ok, val_reason, re_ulp, im_ulp = compare_complex_ulp(
            actual,
            case.expected_val,
            case.flags,
            max_ulp=max_ulp,
            subnormal_max_ulp=subnormal_max_ulp,
        )
        if not val_ok:
            outcomes.append(
                TestOutcome(
                    case=case,
                    passed=False,
                    status="failed",
                    reason=val_reason,
                    duration_sec=time.perf_counter() - t0,
                    actual_val=actual,
                    re_ulp=str(re_ulp) if re_ulp is not None else None,
                    im_ulp=str(im_ulp) if im_ulp is not None else None,
                    raised_flags=raised_tuple,
                )
            )
            continue

        if check_flags:
            flag_ok, flag_reason = verify_fenv_flags(
                case.flags,
                set(raised_tuple),
                strict_unexpected=strict_unexpected_flags,
            )
            if not flag_ok:
                outcomes.append(
                    TestOutcome(
                        case=case,
                        passed=False,
                        status="failed",
                        reason=flag_reason,
                        duration_sec=time.perf_counter() - t0,
                        actual_val=actual,
                        re_ulp=str(re_ulp) if re_ulp is not None else None,
                        im_ulp=str(im_ulp) if im_ulp is not None else None,
                        raised_flags=raised_tuple,
                    )
                )
                continue

        outcomes.append(
            TestOutcome(
                case=case,
                passed=True,
                status="passed",
                reason="",
                duration_sec=time.perf_counter() - t0,
                actual_val=actual,
                re_ulp=str(re_ulp) if re_ulp is not None else None,
                im_ulp=str(im_ulp) if im_ulp is not None else None,
                raised_flags=raised_tuple,
            )
        )

    return outcomes


def render_json_report(outcomes: list[TestOutcome], suite_name: str = "cmath_testcases") -> str:
    total = len(outcomes)
    passed = sum(1 for o in outcomes if o.status == "passed")
    failures = sum(1 for o in outcomes if o.status == "failed")
    errors = sum(1 for o in outcomes if o.status == "error")
    total_time = sum(o.duration_sec for o in outcomes)

    payload = {
        "suite": suite_name,
        "summary": {
            "tests": total,
            "passed": passed,
            "failures": failures,
            "errors": errors,
            "time_sec": round(total_time, 6),
        },
        "results": [
            {
                "testid": o.case.testid,
                "function": o.case.func_name,
                "status": o.status,
                "passed": o.passed,
                "reason": o.reason,
                "time_sec": round(o.duration_sec, 6),
                "input": [repr(o.case.input_val.real), repr(o.case.input_val.imag)],
                "expected": [repr(o.case.expected_val.real), repr(o.case.expected_val.imag)],
                "actual": [repr(o.actual_val.real), repr(o.actual_val.imag)] if o.actual_val is not None else None,
                "re_ulp": o.re_ulp,
                "im_ulp": o.im_ulp,
                "expected_flags": sorted(o.case.flags),
                "raised_flags": list(o.raised_flags),
            }
            for o in outcomes
        ],
    }
    return json.dumps(payload, indent=2)


def render_junit_xml(outcomes: list[TestOutcome], suite_name: str = "cmath_testcases") -> str:
    # Strip ASCII control characters invalid in XML 1.0 (0x00-0x08, 0x0B, 0x0C, 0x0E-0x1F).
    def _clean(text: str) -> str:
        return "".join(ch for ch in text if ord(ch) >= 0x20 or ch in ("\t", "\n", "\r"))

    total = len(outcomes)
    failures = sum(1 for o in outcomes if o.status == "failed")
    errors = sum(1 for o in outcomes if o.status == "error")
    total_time = sum(o.duration_sec for o in outcomes)

    suite_el = ET.Element(
        "testsuite",
        attrib={
            "name": _clean(suite_name),
            "tests": str(total),
            "failures": str(failures),
            "errors": str(errors),
            "time": f"{total_time:.6f}",
        },
    )

    for o in outcomes:
        case_el = ET.SubElement(
            suite_el,
            "testcase",
            attrib={
                "classname": f"cmath.{_clean(o.case.func_name)}",
                "name": _clean(o.case.testid),
                "time": f"{o.duration_sec:.6f}",
            },
        )
        if o.status == "failed":
            fail_el = ET.SubElement(
                case_el,
                "failure",
                attrib={"message": _clean(o.reason or "ULP or flag mismatch")},
            )
            fail_el.text = _clean(o.reason)
        elif o.status == "error":
            err_el = ET.SubElement(
                case_el,
                "error",
                attrib={"message": _clean(o.reason or "Execution error")},
            )
            err_el.text = _clean(o.reason)

    return ET.tostring(suite_el, encoding="unicode", xml_declaration=True)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run CPython-format cmath test vectors with ULP and C99 fenv checks."
    )
    parser.add_argument("testfile", type=Path, help="Path to cmath test vector file")
    parser.add_argument(
        "--funcs",
        type=str,
        default="",
        help="Comma-separated list of function names to run (default: all in file)",
    )
    parser.add_argument(
        "--max-ulp",
        type=Decimal,
        default=Decimal("2"),
        help="Maximum allowed ULP distance for normal values (default: 2)",
    )
    parser.add_argument(
        "--subnormal-max-ulp",
        type=Decimal,
        default=Decimal("4"),
        help="Maximum allowed ULP distance for subnormal values (default: 4)",
    )
    parser.add_argument(
        "--check-flags",
        action="store_true",
        help="Verify C99 fenv.h flags (divide-by-zero, overflow, invalid) via ctypes",
    )
    parser.add_argument(
        "--strict-unexpected-flags",
        action="store_true",
        help="Treat unmonitored/unlisted fenv flags as failures when --check-flags is set",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "junit"),
        default="text",
        help="Output report format: text, json, or junit (default: text)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output file path for json or junit report (defaults to stdout)",
    )
    parser.add_argument(
        "--fail-only",
        action="store_true",
        help="In text mode, print only failed or errored cases",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if not args.testfile.exists():
        parser.error(f"test file not found: {args.testfile}")

    cases = parse_testcases(args.testfile.read_text(encoding="utf-8").splitlines())
    if args.funcs.strip():
        allowed = {name.strip() for name in args.funcs.split(",") if name.strip()}
        cases = [c for c in cases if c.func_name in allowed]

    outcomes = execute_testcases(
        cases,
        max_ulp=args.max_ulp,
        subnormal_max_ulp=args.subnormal_max_ulp,
        check_flags=args.check_flags,
        strict_unexpected_flags=args.strict_unexpected_flags,
    )

    if args.format == "json":
        rendered = render_json_report(outcomes, suite_name=args.testfile.name)
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered + "\n")
    elif args.format == "junit":
        rendered = render_junit_xml(outcomes, suite_name=args.testfile.name)
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered + "\n")
    else:
        passed = sum(1 for o in outcomes if o.passed)
        print(f"Passed {passed}/{len(outcomes)} test cases")
        for o in outcomes:
            if not o.passed:
                print(f"[{o.status.upper()}] {o.case.testid} ({o.case.func_name}): {o.reason}")
            elif not args.fail_only:
                print(f"[PASS] {o.case.testid} ({o.case.func_name})")

    return 0 if all(o.passed for o in outcomes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
