# Double Precision Backend

The initial executable backend is C++20 with IEEE 754 binary64 `double`. The public value type is `cmathx::Complex`; the implementation is exposed through the `CMath::binary64` CMake target.

## Current implementation boundary

- Complex value representation and component classification are implemented.
- Arithmetic operators are implemented; multiplication uses fused multiply-add where available through the standard library.
- Magnitude uses `std::hypot`; argument uses `std::atan2`.
- Complex elementary functions currently adapt the C++ standard library `std::complex<double>` implementation.
- This is an initial portability backend, not a claim of correctly rounded results or a custom high-accuracy algorithm.
- Branch-cut and special-value behavior must be verified per target standard library and platform.

## Build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```
