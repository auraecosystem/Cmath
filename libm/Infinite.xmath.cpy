from __future__ import annotations

import decimal
import math
from decimal import Decimal, localcontext


_SUBNORMAL_BOUND_POW2 = -1022
_SUBNORMAL_ULP_POW2 = -1074
_NORMAL_MANTISSA_BITS = 52


def _double_ulp_decimal(expected_float: float) -> Decimal:
    """Return the exact IEEE 754 binary64 ULP size at |expected_float| as a Decimal."""
    with localcontext() as ctx:
        ctx.prec = 120
        two = Decimal(2)
        mag = abs(expected_float)
        if mag == 0.0 or mag < math.ldexp(1.0, _SUBNORMAL_BOUND_POW2):
            return two ** _SUBNORMAL_ULP_POW2
        _, exp = math.frexp(mag)  # mag in [0.5, 1.0) => mag = m * 2^exp => integer bit is 2^(exp - 1)
        return two ** (exp - 1 - _NORMAL_MANTISSA_BITS)


def ulp_distance_double(actual: float, expected: float) -> Decimal | None:
    """Compute exact |actual - expected| / ulp64(expected) using high-precision Decimal.

    Returns None when either value is NaN or infinite, or when signs/infinities differ.
    """
    if math.isnan(actual) or math.isnan(expected):
        return None
    if math.isinf(actual) or math.isinf(expected):
        return Decimal(0) if (math.isinf(actual) and math.isinf(expected) and actual == expected) else None

    with localcontext() as ctx:
        ctx.prec = 120
        d_actual = Decimal.from_float(actual)
        d_expected = Decimal.from_float(expected)
        diff = abs(d_actual - d_expected)
        ulp = _double_ulp_decimal(expected)
        return diff / ulp


def _component_matches_ulp(
    actual: float,
    expected: float,
    *,
    ignore_sign: bool,
    max_ulp: Decimal,
    subnormal_max_ulp: Decimal | None = None,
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

    # Preserve exact signed-zero semantics when expected is +/-0.0 and actual is +/-0.0.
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

    is_subnormal_regime = abs(expected) < math.ldexp(1.0, _SUBNORMAL_BOUND_POW2)
    threshold = (
        subnormal_max_ulp
        if (is_subnormal_regime and subnormal_max_ulp is not None)
        else max_ulp
    )
    return dist <= threshold


def compare_complex_ulp(
    actual: complex,
    expected: complex,
    flags: frozenset[str],
    *,
    max_ulp: Decimal = Decimal("2"),
    subnormal_max_ulp: Decimal | None = Decimal("4"),
) -> tuple[bool, str]:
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
    if re_ok and im_ok:
        return True, ""

    re_ulp = ulp_distance_double(actual.real, expected.real)
    im_ulp = ulp_distance_double(actual.imag, expected.imag)
    return False, (
        f"ULP mismatch (max_ulp={max_ulp}, subnormal_max_ulp={subnormal_max_ulp}): "
        f"expected {expected!r}, got {actual!r} "
        f"[re_ulp={re_ulp}, im_ulp={im_ulp}]"
    )
