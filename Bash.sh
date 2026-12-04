# Install test dependencies
pip install -e ".[test]"

# Run pytest suite
make test

# Run C99 libm wrapper with fenv flag verification and JSON output
PYTHONPATH=src python3 src/cmath_runner_cli.py data/cmath_testcases.txt \
  --lib build/libm_complex_wrap.so \
  --funcs acos,acosh,asin \
  --check-flags \
  --format json \
  --output build/reports/cmath-report.json
python cmath_runner_cli.py cmath_testcases.txt \
  --funcs asin \
  --max-ulp 1 \
  --subnormal-max-ulp 4 \
  --fail-only
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
