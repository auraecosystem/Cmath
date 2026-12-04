from __future__ import annotations

import math
from decimal import Decimal

import pytest

import cmath_runner_cli as runner
from test_cmath_vectors import PARSED_CASES

mp = pytest.importorskip("mpmath")


def _eval_mpmath_reference(func_name: str, z: complex, expected: complex, dps: int = 200) -> complex:
    """Evaluate complex function at high precision and round components to IEEE 754 double."""
    mp_funcs = {
        "acos": mp.acos,
        "acosh": mp.acosh,
        "asin": mp.asin,
        "asinh": mp.asinh,
        "atan": mp.atan,
        "atanh": mp.atanh,
        "cos": mp.cos,
        "cosh": mp.cosh,
        "sin": mp.sin,
        "sinh": mp.sinh,
    }
    if func_name not in mp_funcs:
        pytest.skip(f"No mpmath mapping for {func_name!r}")

    with mp.workdps(dps):
        imag_input = mp.mpf(z.imag)
        if z.imag == 0.0:
            # mpmath does not retain the sign of IEEE-754 zero. Approach the
            # real axis from the side selected by the input zero sign so that
            # branch-cut values are checked on the correct sheet.
            side = -1 if math.copysign(1.0, z.imag) < 0 else 1
            imag_input = side * mp.power(10, -(dps // 2))
        mz = mp.mpc(mp.mpf(z.real), imag_input)
        res = mp_funcs[func_name](mz)
        re_float = float(res.real)
        im_float = float(res.imag)
        if expected.real == 0.0 and abs(re_float) < 1e-40:
            re_float = math.copysign(0.0, expected.real)
        if expected.imag == 0.0 and abs(im_float) < 1e-40:
            im_float = math.copysign(0.0, expected.imag)
        return complex(re_float, im_float)


def _component_matches_reference(
    ref_val: float,
    expected_val: float,
    *,
    ignore_sign: bool,
    max_ulp: Decimal,
    subnormal_max_ulp: Decimal,
) -> bool:
    if math.isnan(expected_val):
        return math.isnan(ref_val)
    if math.isnan(ref_val):
        return False

    if math.isinf(expected_val):
        if not math.isinf(ref_val):
            return False
        return True if ignore_sign else math.copysign(1.0, ref_val) == math.copysign(1.0, expected_val)

    if math.isinf(ref_val):
        return False

    if expected_val == 0.0 and ref_val == 0.0:
        if ignore_sign:
            return True
        return math.copysign(1.0, ref_val) == math.copysign(1.0, expected_val)

    if ignore_sign:
        ref_val = abs(ref_val)
        expected_val = abs(expected_val)

    dist = runner.ulp_distance_double(ref_val, expected_val)
    if dist is None:
        return False

    is_subnormal = abs(expected_val) < math.ldexp(1.0, -1022)
    threshold = subnormal_max_ulp if is_subnormal else max_ulp
    return dist <= threshold


@pytest.mark.parametrize(
    "case",
    PARSED_CASES,
    ids=[case.testid for case in PARSED_CASES],
)
def test_expected_vector_against_mpmath_200dps(case: runner.CMathTestCase) -> None:
    ref = _eval_mpmath_reference(case.func_name, case.input_val, case.expected_val, dps=200)

    re_ok = _component_matches_reference(
        ref.real,
        case.expected_val.real,
        ignore_sign="ignore-real-sign" in case.flags,
        max_ulp=Decimal("2"),
        subnormal_max_ulp=Decimal("4"),
    )
    im_ok = _component_matches_reference(
        ref.imag,
        case.expected_val.imag,
        ignore_sign="ignore-imag-sign" in case.flags,
        max_ulp=Decimal("2"),
        subnormal_max_ulp=Decimal("4"),
    )

    re_ulp = runner.ulp_distance_double(ref.real, case.expected_val.real)
    im_ulp = runner.ulp_distance_double(ref.imag, case.expected_val.imag)
    assert re_ok and im_ok, (
        f"{case.testid} ({case.func_name}): expected {case.expected_val!r}, "
        f"mpmath(200dps) gave {ref!r} [re_ulp={re_ulp}, im_ulp={im_ulp}]"
    )
