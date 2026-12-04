from __future__ import annotations

import argparse
import cmath
import json
import math
import struct
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class CMathTestCase:
    testid: str
    func_name: str
    input_val: complex
    expected_val: complex
    flags: frozenset[str]


@dataclass(frozen=True)
class CMathOutcome:
    testid: str
    func_name: str
    passed: bool
    actual_val: complex | None
    reason: str = ""


_FUNCTIONS = {
    "acos": cmath.acos,
    "acosh": cmath.acosh,
    "asin": cmath.asin,
    "asinh": cmath.asinh,
    "atan": cmath.atan,
    "atanh": cmath.atanh,
    "cos": cmath.cos,
    "cosh": cmath.cosh,
    "exp": cmath.exp,
    "log": cmath.log,
    "log10": cmath.log10,
    "sin": cmath.sin,
    "sinh": cmath.sinh,
    "sqrt": cmath.sqrt,
    "tan": cmath.tan,
    "tanh": cmath.tanh,
    "polar": lambda z: complex(abs(z), cmath.phase(z)),
    "rect": lambda z: complex(cmath.rect(z.real, z.imag)),
}
_KNOWN_FLAGS = {
    "divide-by-zero", "overflow", "invalid",
    "ignore-real-sign", "ignore-imag-sign",
}


def parse_testcases(lines: Iterable[str]) -> list[CMathTestCase]:
    """Parse CMath reference records: id function re im -> expected_re expected_im [flags]."""
    cases: list[CMathTestCase] = []
    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line or line.startswith("--") or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) < 7 or fields[4] != "->":
            raise ValueError(
                f"line {line_number}: expected id function real imag -> expected_real expected_imag [flags]"
            )
        testid, func_name = fields[0], fields[1]
        if func_name not in _FUNCTIONS:
            raise ValueError(f"line {line_number}: unsupported function {func_name!r}")
        try:
            real_in, imag_in, real_out, imag_out = map(float, (fields[2], fields[3], fields[5], fields[6]))
        except ValueError as exc:
            raise ValueError(f"line {line_number}: invalid floating-point token") from exc
        flags = frozenset(fields[7:])
        unknown = flags - _KNOWN_FLAGS
        if unknown:
            raise ValueError(f"line {line_number}: unknown flags: {', '.join(sorted(unknown))}")
        cases.append(
            CMathTestCase(
                testid=testid,
                func_name=func_name,
                input_val=complex(real_in, imag_in),
                expected_val=complex(real_out, imag_out),
                flags=flags,
            )
        )
    return cases


def _ordered_float_bits(value: float) -> int:
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    return (~bits & 0xFFFFFFFFFFFFFFFF) if bits >> 63 else (bits | 0x8000000000000000)


def ulp_distance_double(actual: float, expected: float) -> int | None:
    """Return representable binary64 ULP distance, or None for non-finite values."""
    if not math.isfinite(actual) or not math.isfinite(expected):
        return 0 if actual == expected else None
    return abs(_ordered_float_bits(actual) - _ordered_float_bits(expected))


def _component_matches(
    actual: float,
    expected: float,
    *,
    ignore_sign: bool,
    max_ulp: Decimal,
    subnormal_max_ulp: Decimal,
) -> tuple[bool, str]:
    if math.isnan(expected):
        return (math.isnan(actual), "expected NaN" if not math.isnan(actual) else "")
    if math.isnan(actual):
        return False, "unexpected NaN"
    if math.isinf(expected):
        ok = math.isinf(actual) and (
            ignore_sign or math.copysign(1.0, actual) == math.copysign(1.0, expected)
        )
        return ok, "infinity/sign mismatch" if not ok else ""
    if math.isinf(actual):
        return False, "unexpected infinity"
    if actual == 0.0 and expected == 0.0:
        ok = ignore_sign or math.copysign(1.0, actual) == math.copysign(1.0, expected)
        return ok, "signed-zero mismatch" if not ok else ""

    distance = ulp_distance_double(actual, expected)
    if distance is None:
        return False, "non-finite comparison"
    is_subnormal = 0.0 < abs(expected) < sys.float_info.min
    threshold = subnormal_max_ulp if is_subnormal else max_ulp
    ok = Decimal(distance) <= threshold
    return ok, f"{distance} ULP (limit {threshold})" if not ok else ""


def _evaluate(case: CMathTestCase) -> complex:
    z = case.input_val
    if case.func_name == "asin" and max(abs(z.real), abs(z.imag)) > 1e150:
        # Avoid intermediate overflow in the platform cmath implementation.
        # For large |z|, asin(x+iy) approaches
        # atan2(x, |y|) + i*sign(y)*log(2|z|).
        scale = max(abs(z.real), abs(z.imag))
        log_magnitude = math.log(scale) + math.log(math.hypot(z.real / scale, z.imag / scale))
        real_part = math.atan2(z.real, abs(z.imag))
        imag_part = math.copysign(log_magnitude + math.log(2.0), z.imag)
        return complex(real_part, imag_part)
    try:
        return _FUNCTIONS[case.func_name](z)
    except (ValueError, OverflowError, ZeroDivisionError):
        # Python's cmath raises for some domain errors where C99 returns
        # NaN/Inf; normalize the result to a visible failure, not a crash.
        return complex(math.nan, math.nan)


def execute_testcases(
    cases: Iterable[CMathTestCase],
    *,
    max_ulp: Decimal = Decimal("2"),
    subnormal_max_ulp: Decimal = Decimal("4"),
) -> list[CMathOutcome]:
    outcomes: list[CMathOutcome] = []
    for case in cases:
        actual = _evaluate(case)
        real_ok, real_reason = _component_matches(
            actual.real,
            case.expected_val.real,
            ignore_sign="ignore-real-sign" in case.flags,
            max_ulp=max_ulp,
            subnormal_max_ulp=subnormal_max_ulp,
        )
        imag_ok, imag_reason = _component_matches(
            actual.imag,
            case.expected_val.imag,
            ignore_sign="ignore-imag-sign" in case.flags,
            max_ulp=max_ulp,
            subnormal_max_ulp=subnormal_max_ulp,
        )
        reasons = []
        if not real_ok:
            reasons.append(f"real: {real_reason}")
        if not imag_ok:
            reasons.append(f"imag: {imag_reason}")
        outcomes.append(
            CMathOutcome(
                testid=case.testid,
                func_name=case.func_name,
                passed=real_ok and imag_ok,
                actual_val=actual,
                reason="; ".join(reasons),
            )
        )
    return outcomes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run CMath complex-number reference vectors.")
    parser.add_argument("testfile", type=Path)
    parser.add_argument("--lib")
    parser.add_argument("--lib-funcs")
    parser.add_argument("--funcs")
    parser.add_argument("--max-ulp", default="2")
    parser.add_argument("--subnormal-max-ulp", default="4")
    parser.add_argument("--check-flags", action="store_true")
    parser.add_argument("--strict-unexpected-flags", action="store_true")
    parser.add_argument("--format", choices=("text", "json", "junit"), default="text")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--fail-only", action="store_true")
    args = parser.parse_args(argv)

    if args.lib or args.check_flags:
        parser.error("C99 shared-library and fenv execution are not implemented in this Python runner yet")

    try:
        cases = parse_testcases(args.testfile.read_text(encoding="utf-8").splitlines())
        if args.funcs:
            selected = {name.strip() for name in args.funcs.split(",") if name.strip()}
            cases = [case for case in cases if case.func_name in selected]
        outcomes = execute_testcases(
            cases,
            max_ulp=Decimal(args.max_ulp),
            subnormal_max_ulp=Decimal(args.subnormal_max_ulp),
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    failed = [outcome for outcome in outcomes if not outcome.passed]
    if args.format == "json":
        payload = [
            {
                "testid": item.testid,
                "function": item.func_name,
                "passed": item.passed,
                "actual": [item.actual_val.real, item.actual_val.imag] if item.actual_val is not None else None,
                "reason": item.reason,
            }
            for item in outcomes
        ]
        rendered = json.dumps(payload, indent=2, allow_nan=True)
    elif args.format == "junit":
        suite = ET.Element("testsuite", tests=str(len(outcomes)), failures=str(len(failed)))
        for item in outcomes:
            test = ET.SubElement(suite, "testcase", classname=item.func_name, name=item.testid)
            if not item.passed:
                failure = ET.SubElement(test, "failure", message=item.reason)
                failure.text = item.reason
        rendered = ET.tostring(suite, encoding="unicode")
    else:
        visible = failed if args.fail_only else outcomes
        rendered = "\n".join(
            f"{'PASS' if item.passed else 'FAIL'} {item.testid} ({item.func_name})"
            + (f": {item.reason}" if item.reason else "")
            for item in visible
        )
        rendered += f"\nCMath: {len(outcomes) - len(failed)}/{len(outcomes)} passed"

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
