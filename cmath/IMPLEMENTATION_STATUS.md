# CMath Implementation Status

Author: Seriki walter Yakub

## Executable binary64 backend

- Language: C++20.
- Build system: CMake 3.20 or newer.
- Initial scalar format: IEEE 754 binary64 `double`.
- Public C++ namespace: `cmathx`.
- CMake target: `CMath::binary64`.

## Implemented

- Complex value type, classification, finite/NaN checks, and signed-zero-aware conjugation.
- Addition, subtraction, multiplication, division, magnitude, and argument.
- Complex exponential, logarithm, base-10 logarithm, square root, trigonometric, hyperbolic, and inverse functions through `std::complex<double>`.
- Polar and rectangular conversion entry points.
- Smoke tests and a parser/runner for the 2,097-record `.mth` reference corpus.
- Parser validates record structure, numeric tokens, supported function names at dispatch, and the five corpus flags.
- Comparison checks NaN/infinity classes, signed zero unless its sign is explicitly ignored, and a four-ULP finite tolerance.

## Conformance-runner boundaries

- Corpus flags `invalid`, `overflow`, and `divide-by-zero` are parsed and retained but floating-point exception flags are not yet asserted.
- The current tolerance is a practical regression threshold, not proof of correctly-rounded behavior.
- The `rect` adapter has explicit NaN/infinity handling and uses `std::polar` for finite inputs; complete C99 Annex G conformance remains unverified.
- Elementary functions delegate to platform `std::complex<double>`; cross-platform numerical results can vary.
- Extended and multiprecision backends remain specification-only.

## Build and test

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```
