# CMath

CMath is a C++20 complex-number mathematics library focused on **binary64
(`double`) arithmetic**, IEEE 754 special values, signed-zero behavior, and
numerical conformance testing.

The public API is provided in the `cmathx` namespace. The current implementation
uses the C++ standard library's `std::complex<double>` for many finite-value
kernels and adds explicit handling for selected NaN, infinity, and signed-zero
cases where platform implementations can differ.

> **Implementation scope:** the repository currently provides a binary64
> backend. Extended-precision and multiprecision backends are not represented
> as completed implementations by this README.

## Features

- A lightweight `cmathx::Complex` value type containing real and imaginary
  `double` components.
- Complex addition, subtraction, multiplication, and division.
- Classification and inspection helpers:
  `classify`, `is_finite`, `is_nan`, `magnitude`, and `argument`.
- Conjugation and polar/rectangular conversions.
- Exponential, logarithmic, square-root, trigonometric, hyperbolic, and inverse
  trigonometric/hyperbolic functions.
- Explicit special-value handling in selected functions to preserve defined
  component values and signed zeros across standard-library implementations.
- A reference conformance runner and focused binary64 smoke tests.

## Requirements

- CMake 3.20 or newer.
- A C++20 compiler supported by your platform.
- A standard library providing C++20 `<complex>` support.

The optional C99 wrapper source uses C complex arithmetic, `CMPLX`, and the
floating-point environment (`fenv.h`). It is separate from the default
CMake library target.

## Build

From the repository root:

```sh
cmake -S . -B build -DCMATH_BUILD_TESTS=ON
cmake --build build --parallel
```

## Run tests

Run the registered CTest suite:

```sh
ctest --test-dir build --output-on-failure
```

The configured tests include:

- `cmath_binary64_tests`: direct arithmetic, function, and special-value smoke
  tests.
- `cmath_reference_conformance`: evaluates the checked-in reference corpus.
- `cmath_parser_numeric_tokens`: checks numeric-token parsing behavior,
  including overflow handling.

The conformance runner expects exactly **2,097 records** in the reference
corpus. It checks both complex components, including NaN/infinity categories
and signed zero where the corpus specifies those distinctions. The runner
uses a four-ULP comparison for ordinary finite nonzero values; this is a
project test criterion, not a universal accuracy guarantee for every input.

The corpus is located at:

```text
cmath/tests/conformance/cmath_reference.math
```

## Quick start

Include the public header and link the CMake target `CMath::binary64`:

```cpp
#include <cmath/complex.hxx>

#include <iostream>

int main() {
    const cmathx::Complex z{3.0, 4.0};
    const cmathx::Complex w{1.0, -2.0};

    const cmathx::Complex sum = z + w;
    const cmathx::Complex product = z * w;
    const cmathx::Complex quotient = z / w;
    const cmathx::Complex root = cmathx::sqrt(z);

    std::cout << "sum: " << sum.real << ", " << sum.imag << '\n';
    std::cout << "product: " << product.real << ", " << product.imag << '\n';
    std::cout << "quotient: " << quotient.real << ", " << quotient.imag << '\n';
    std::cout << "sqrt: " << root.real << ", " << root.imag << '\n';
}
```

For a consumer CMake project, after making this repository available as a
subdirectory:

```cmake
add_subdirectory(path/to/Cmath)
target_link_libraries(your_target PRIVATE CMath::binary64)
```

## Public API

Header: `include/cmath/complex.hxx`

### Type and classification

- `cmathx::Complex` — stores `real` and `imag` components as `double`.
- `cmathx::Classification` — `finite`, `infinite`, `nan`, or `mixed`.
- `classify(value)`, `is_finite(value)`, and `is_nan(value)`.

### Complex operations

- Operators: `+`, `-`, `*`, and `/`.
- `conjugate(value)`
- `magnitude(value)`
- `argument(value)`
- `polar(value)` — returns a `Complex` whose real component is the magnitude
  and whose imaginary component is the argument.
- `rect(radius, angle)` — converts polar coordinates to rectangular form.

### Mathematical functions

- Exponential/logarithmic: `exp`, `log`, `log10`, `sqrt`.
- Trigonometric: `sin`, `cos`, `tan`.
- Hyperbolic: `sinh`, `cosh`, `tanh`.
- Inverse trigonometric: `asin`, `acos`, `atan`.
- Inverse hyperbolic: `asinh`, `acosh`, `atanh`.

All functions accept or return `cmathx::Complex`, except the scalar helpers
and `rect` as indicated by their signatures in the public header.

## Repository layout

```text
.
├── CMakeLists.txt
├── include/
│   └── cmath/
│       └── complex.hxx
├── src/
│   └── complex.cpp
├── tests/
│   ├── test_binary64.cpp
│   ├── conformance_runner.cpp
│   └── test_parser_numeric_tokens.cmake
├── cmath/
│   └── tests/
│       └── conformance/
│           └── cmath_reference.math
└── c/
    └── libm_complex_wrap.c
```

## Numerical behavior and limitations

- The current public implementation is based on C++ `double`; it is not an
  arbitrary-precision package.
- Many finite-value elementary operations delegate to `std::complex<double>`.
  Results can therefore depend on the platform's compiler and standard-library
  math implementation.
- Explicit special-value branches cover selected edge cases. They should not
  be interpreted as proof that every possible NaN, infinity, branch-cut, or
  floating-point-exception combination has been exhaustively characterized.
- The checked-in corpus and smoke tests are the project's regression baseline.
  Passing them does not constitute formal verification or a blanket guarantee
  of correctly rounded results.
- The C99 wrapper is a separate reference/testing aid; it is not part of the
  `CMath::binary64` CMake library target shown above.

When reporting numerical changes, retain the reference vectors and tolerances
unless a separately justified test-specification change is explicitly intended.

## Development

Keep changes reproducible and test-backed:

1. Make the smallest change that addresses the behavior.
2. Add a focused regression test for the affected case.
3. Run the CTest suite and relevant conformance checks.
4. Record platform/compiler differences rather than hiding them by loosening
   tolerances.

## License

No license terms are asserted by this README. Consult the repository's
authoritative license file or repository metadata before redistributing the
project.
