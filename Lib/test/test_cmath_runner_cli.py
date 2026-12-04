from __future__ import annotations

import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path

import pytest

import cmath_runner_cli as runner


@pytest.fixture()
def compiled_wrap_lib(tmp_path: Path) -> Path:
    """Compile a minimal C99 wrapper library for testing --lib loading and execution."""
    if shutil.which("cc") is None:
        pytest.skip("C compiler 'cc' not available")

    c_src = r"""
#include <complex.h>
#include <string.h>

void eval_c99_complex(const char *name, double in_re, double in_im, double *out_re, double *out_im) {
    if (!name || !out_re || !out_im) return;
    double complex z = in_re + in_im * I;
    double complex res = 0.0 + 0.0 * I;

    if (strcmp(name, "asin") == 0) {
        res = casin(z);
    } else if (strcmp(name, "acos") == 0) {
        res = cacos(z);
    } else if (strcmp(name, "acosh") == 0) {
        res = cacosh(z);
    }
    *out_re = creal(res);
    *out_im = cimag(res);
}
"""
    src_path = tmp_path / "test_wrap.c"
    so_path = tmp_path / "libm_complex_wrap.so"
    src_path.write_text(c_src, encoding="utf-8")
    subprocess.run(
        ["cc", "-O2", "-std=c99", "-fPIC", "-shared", str(src_path), "-lm", "-o", str(so_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return so_path


def test_signed_zeros_preserved_and_checked() -> None:
    lines = [
        "asin0000 asin 0.0 0.0 -> 0.0 0.0",
        "asin0002 asin -0.0 0.0 -> -0.0 0.0",
    ]
    cases = runner.parse_testcases(lines)
    assert len(cases) == 2

    # Verify -0.0 sign bit is preserved on input and expected output.
    assert math.copysign(1.0, cases[1].input_val.real) == -1.0
    assert math.copysign(1.0, cases[1].expected_val.real) == -1.0

    outcomes = runner.execute_testcases(cases)
    assert all(o.passed for o in outcomes)

    # Mismatched expected zero sign should fail when ignore-real-sign is absent.
    wrong_sign_case = runner.CMathTestCase(
        testid="neg_zero_mismatch",
        func_name="asin",
        input_val=complex(-0.0, 0.0),
        expected_val=complex(0.0, 0.0),
        flags=frozenset(),
    )
    mismatch_outcomes = runner.execute_testcases([wrong_sign_case])
    assert len(mismatch_outcomes) == 1
    assert not mismatch_outcomes[0].passed
    assert mismatch_outcomes[0].status == "failed"

    # With ignore-real-sign, sign difference on zero passes.
    ignored_sign_case = runner.CMathTestCase(
        testid="neg_zero_ignored",
        func_name="asin",
        input_val=complex(-0.0, 0.0),
        expected_val=complex(0.0, 0.0),
        flags=frozenset({"ignore-real-sign"}),
    )
    ignored_outcomes = runner.execute_testcases([ignored_sign_case])
    assert ignored_outcomes[0].passed


def test_subnormal_ulp_threshold_vs_normal_threshold() -> None:
    # Subnormal IEEE 754 double step is 2^-1074 (~4.9406564584124654e-324).
    subnormal_ulp = math.ldexp(1.0, -1074)
    expected_subnormal = math.ldexp(1.0, -1050)  # subnormal (< 2^-1022)
    actual_3_ulps_off = math.fsum([expected_subnormal, 3.0 * subnormal_ulp])

    case = runner.CMathTestCase(
        testid="subnormal_3ulp",
        func_name="custom_subnormal",
        input_val=complex(1.0, 0.0),
        expected_val=complex(expected_subnormal, 0.0),
        flags=frozenset(),
    )
    custom_funcs = {"custom_subnormal": lambda _: complex(actual_3_ulps_off, 0.0)}

    # Fails when subnormal_max_ulp is 2, passes when subnormal_max_ulp is 4.
    strict_sub = runner.execute_testcases(
        [case],
        max_ulp=Decimal("1"),
        subnormal_max_ulp=Decimal("2"),
        funcs=custom_funcs,
    )
    assert not strict_sub[0].passed
    assert strict_sub[0].re_ulp == "3"

    lenient_sub = runner.execute_testcases(
        [case],
        max_ulp=Decimal("1"),
        subnormal_max_ulp=Decimal("4"),
        funcs=custom_funcs,
    )
    assert lenient_sub[0].passed


def test_cli_lib_loading_and_execution(tmp_path: Path, compiled_wrap_lib: Path) -> None:
    test_vectors = tmp_path / "vectors.txt"
    test_vectors.write_text(
        "asin0000 asin 0.0 0.0 -> 0.0 0.0\n"
        "acos0010 acos 1.0 0.0 -> 0.0 -0.0\n",
        encoding="utf-8",
    )

    rc = runner.main(
        [
            str(test_vectors),
            "--lib",
            str(compiled_wrap_lib),
            "--lib-funcs",
            "asin,acos",
            "--funcs",
            "asin,acos",
            "--fail-only",
        ]
    )
    assert rc == 0


def test_cli_missing_lib_exits_nonzero(tmp_path: Path) -> None:
    test_vectors = tmp_path / "vectors.txt"
    test_vectors.write_text("asin0000 asin 0.0 0.0 -> 0.0 0.0\n", encoding="utf-8")
    missing_so = tmp_path / "does_not_exist.so"

    with pytest.raises(SystemExit) as exc_info:
        runner.main([str(test_vectors), "--lib", str(missing_so)])
    assert exc_info.value.code != 0


def test_junit_xml_output_on_pass_and_failure(tmp_path: Path) -> None:
    test_vectors = tmp_path / "vectors.txt"
    junit_out = tmp_path / "report.xml"
    test_vectors.write_text(
        "pass_case asin 0.0 0.0 -> 0.0 0.0\n"
        "fail_case asin 0.0 0.0 -> 1.0 0.0\n",
        encoding="utf-8",
    )

    rc = runner.main(
        [
            str(test_vectors),
            "--format",
            "junit",
            "--output",
            str(junit_out),
        ]
    )
    assert rc == 1
    assert junit_out.exists()

    tree = ET.parse(junit_out)
    suite = tree.getroot()
    assert suite.tag == "testsuite"
    assert suite.attrib["tests"] == "2"
    assert suite.attrib["failures"] == "1"
    assert suite.attrib["errors"] == "0"

    cases_by_name = {el.attrib["name"]: el for el in suite.findall("testcase")}
    assert set(cases_by_name.keys()) == {"pass_case", "fail_case"}
    assert cases_by_name["pass_case"].find("failure") is None

    failure_el = cases_by_name["fail_case"].find("failure")
    assert failure_el is not None
    assert "ULP mismatch" in (failure_el.attrib.get("message") or "")
