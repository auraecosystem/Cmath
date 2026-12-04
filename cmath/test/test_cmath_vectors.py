from __future__ import annotations

from decimal import Decimal

import pytest

import cmath_runner_cli as runner

VECTOR_LINES: tuple[str, ...] = (
    # acos zeros & branch points
    "acos0000 acos 0.0 0.0 -> 1.5707963267948966 -0.0",
    "acos0001 acos 0.0 -0.0 -> 1.5707963267948966 0.0",
    "acos0010 acos 1.0 0.0 -> 0.0 -0.0",
    "acos0012 acos -1.0 0.0 -> 3.1415926535897931 -0.0",
    # acos real-axis branch-cut sign flip across y = +/-0.0
    "acos0038 acos -2.0 0.0 -> 3.1415926535897931 -1.3169578969248168",
    "acos0039 acos -2.0 -0.0 -> 3.1415926535897931 1.3169578969248168",
    "acos0066 acos 2.0 0.0 -> 0.0 -1.3169578969248168",
    "acos0067 acos 2.0 -0.0 -> 0.0 1.3169578969248168",
    # acos values near infinity (~1e308)
    "acos0200 acos 1.6206860518683021e+308 1.0308426226285283e+308 -> 0.56650826093826223 -710.54206874241561",
    "acos0201 acos 1.2067735875070062e+308 -1.3429173724390276e+308 -> 0.83874369390864889 710.48017794027498",
    "acos0208 acos 1.3937541925739389e+308 0.0 -> 0.0 -710.22135678707264",
    "acos0210 acos -1.3457361220697436e+308 0.0 -> 3.1415926535897931 -710.18629698871848",
    # acosh zeros, branch points & branch-cut sign flip
    "acosh0000 acosh 0.0 0.0 -> 0.0 1.5707963267948966",
    "acosh0001 acosh 0.0 -0.0 -> 0.0 -1.5707963267948966",
    "acosh0010 acosh 1.0 0.0 -> 0.0 0.0",
    "acosh0012 acosh -1.0 0.0 -> 0.0 3.1415926535897931",
    "acosh0013 acosh -1.0 -0.0 -> 0.0 -3.1415926535897931",
    "acosh0038 acosh -2.0 0.0 -> 1.3169578969248168 3.1415926535897931",
    "acosh0039 acosh -2.0 -0.0 -> 1.3169578969248168 -3.1415926535897931",
    # acosh values near infinity (~1e308)
    "acosh0200 acosh 8.1548592876467785e+307 9.0943779335951128e+307 -> 710.08944620800605 0.83981165425478954",
    "acosh0202 acosh -1.5014526899738939e+308 1.5670700378448792e+308 -> 710.66420706795464 2.3348137299106697",
    "acosh0208 acosh 1.3067079752499342e+308 0.0 -> 710.15686680107228 0.0",
    "acosh0210 acosh -6.9011375992290636e+307 0.0 -> 709.51845699719922 3.1415926535897931",
    # asin zeros, branch points & branch-cut behavior
    "asin0000 asin 0.0 0.0 -> 0.0 0.0",
    "asin0002 asin -0.0 0.0 -> -0.0 0.0",
    "asin0010 asin 1.0 0.0 -> 1.5707963267948966 0.0",
    "asin0012 asin -1.0 0.0 -> -1.5707963267948966 0.0",
    "asin0038 asin -2.0 0.0 -> -1.5707963267948966 1.3169578969248168",
    "asin0039 asin -2.0 -0.0 -> -1.5707963267948966 -1.3169578969248168",
    # asin values near infinity (~1e308), including subnormal real output at asin0217
    "asin0200 asin 1.5230241998821499e+308 5.5707228994084525e+307 -> 1.2201446370892068 710.37283486535966",
    "asin0202 asin -9.9138506659241768e+307 6.701544526434995e+307 -> -0.97637511742194594 710.06887486671371",
    "asin0216 asin 0.80843929176985907 1.0150851827767876e+308 -> 7.9642507396113875e-309 709.90432835561637",
    "asin0217 asin 0.43699527687836515 -4.9612941928361085e+307 -> 8.8080903861176145e-309 -709.18844637371574",
)

PARSED_CASES: tuple[runner.CMathTestCase, ...] = tuple(runner.parse_testcases(VECTOR_LINES))


@pytest.mark.parametrize(
    "case",
    PARSED_CASES,
    ids=[case.testid for case in PARSED_CASES],
)
def test_cmath_vector_case(case: runner.CMathTestCase) -> None:
    outcomes = runner.execute_testcases(
        [case],
        max_ulp=Decimal("2"),
        subnormal_max_ulp=Decimal("4"),
    )
    assert len(outcomes) == 1
    outcome = outcomes[0]
    assert outcome.passed, outcome.reason
