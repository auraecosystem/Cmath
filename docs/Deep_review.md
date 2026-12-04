# **CMath — deep execution review**

The repository is currently in a **cross-platform numerical-conformance phase**. The architecture, C++20 binary64 backend, reference parser, CI integration, and C99 floating-point-environment runner are in place. The remaining work is not primarily scaffolding: it is making complex-number behavior deterministic across platforms, especially for NaN, infinity, signed zero, and branch-cut cases.

## **1. Current pull request**

Open — not merged

**PR #23**

[Preserve complex components when constructing C99 inputs](https://github.com/auraecosystem/Cmath/pull/23?utm_source=chatgpt.com)

- Branch: `fix/c99-complex-component-construction`
- Latest head: `8ca05177800fe742b8377ec31de38a5d0938e41a`
- Three commits; three files changed.
- The C99 wrapper now uses C11 `CMPLX(real, imag)` instead of arithmetic construction with `real + imag * I`.
- The conformance runner now prints every mismatch instead of truncating diagnostics at 30.
- The reference corpus and tolerances have not been weakened.

The `CMPLX` change addresses a real input-construction hazard: arithmetic involving zero and infinity can introduce NaNs before the complex function receives its input. It does not, by itself, solve platform-specific complex-function semantics.

## **2. Latest verified CI state**

| Platform / suite     | Result   | Interpretation               |
| -------------------- | -------- | ---------------------------- |
| Ubuntu C++ binary64  | Passed   | Build and CTest successful   |
| Windows C++ binary64 | Failed   | 1,925 / 2,097 vectors passed |
| macOS C++ binary64   | Queued   | No result yet                |
| Ubuntu C99/fenv      | Executed | 1,277 / 1,279 vectors passed |
| macOS C99/fenv       | Queued   | No result yet                |

Important distinction: the C99/fenv workflow step is configured as non-blocking diagnostic reporting. Its green CI job does **not** mean every C99 vector passed.

## **3. Numerical failure analysis**

The failures separate into two distinct problems. Treating them as one issue would lead to incorrect patches.

### **A. Windows C++ backend: 172 failures**

The Windows conformance result is **1,925 / 2,097**, leaving 172 failures.

| Function group                           | Failures |
| ---------------------------------------- | -------- |
| `acos`, `asin`, `asinh`, `atan`, `atanh` | 30       |
| `cos`, `cosh`, `sin`, `sinh`             | 126      |
| `tan`, `tanh`                            | 16       |
| **Total**                                | **172**  |

The failure patterns are systematic:

- Incorrect infinity signs.
- Unexpected NaN components.
- Incorrect preservation of zero components.
- Different results for mathematically related inputs involving positive and negative infinity.

The implementation explains why this happens. The current C++ backend converts `cmathx::Complex` into `std::complex<double>` and delegates most functions to the platform standard library.

For example:

```
Complex sin(Complex value) noexcept {
    return from_std(std::sin(to_std(value)));
}

Complex cosh(Complex value) noexcept {
    return from_std(std::cosh(to_std(value)));
}
```

This makes the backend dependent on the host C++ library's handling of non-finite complex inputs. The Windows failures are evidence that this dependency is not sufficient for the project's cross-platform conformance target.

There are already special-case implementations for `acos`, `acosh`, `tan`, and `tanh`. However, these cover only selected input classes. The remaining functions still rely largely on `std::complex`.

### **B. Ubuntu C99/fenv runner: 2 failures**

The C99 wrapper now constructs its input using `CMPLX`, which avoids the arithmetic construction hazard.

The remaining failures are:

| Test        | Input          | Expected      |
| ----------- | -------------- | ------------- |
| `acosh1006` | `0.0 + NaN·i`  | `NaN + NaN·i` |
| `acosh1008` | `-0.0 + NaN·i` | `NaN + NaN·i` |

Ubuntu currently reports **1,277 / 1,279**.

These are isolated `acosh` special-value discrepancies. They should be investigated against the intended C99 complex semantics independently of the Windows C++ failures. The wrapper's `CMPLX` change does not guarantee that the underlying system `cacosh` implementation returns the expected components.

## **4. Architectural assessment**

The repository has a useful separation between its public complex-number type, numerical implementation, and conformance infrastructure.

However, its current implementation is best described as a **portable complex-number API with a standard-library-backed binary64 implementation**, not yet as an independent mathematical library.

| Component            | Current state                                      | Assessment                          |
| -------------------- | -------------------------------------------------- | ----------------------------------- |
| `Complex` type       | Implemented                                        | Good API foundation                 |
| Classification       | Implemented                                        | Basic IEEE classification           |
| Arithmetic           | Implemented                                        | Needs broader edge-case validation  |
| Elementary functions | Mostly delegated to `std::complex`                 | Platform-dependent                  |
| Special values       | Partially handled                                  | Incomplete                          |
| Branch cuts          | Some explicit handling                             | Requires systematic coverage        |
| Reference parser     | Implemented                                        | Important infrastructure            |
| Conformance runner   | Implemented                                        | Full numerical mismatch diagnostics |
| C99/fenv runner      | Implemented                                        | Useful independent diagnostic path  |
| Precision backends   | Not yet established as independent implementations | Future work                         |

### **The main architectural limitation**

The public API and the numerical backend are currently too closely tied to the behavior of the host standard library.

The long-term solution is not to accumulate arbitrary Windows-specific patches. It is to introduce a deterministic binary64 semantic layer.

I recommend this implementation hierarchy:

**Public CMath API**

Complex values · operators · elementary functions

**Binary64 semantic layer**

NaN · infinity · signed zero · branch cuts · exceptional cases

**Finite-input kernels**

Numerical algorithms and error control

**Exceptional-input kernels**

Deterministic IEEE-754 behavior

**Platform primitives**

Compiler intrinsics · elementary real operations · hardware support

This structure allows CMath to use platform primitives where appropriate without allowing platform-specific complex special-value behavior to define its public semantics.

## **5. Recommended implementation sequence**

I would not start by rewriting every complex function. The correct order is to establish shared semantics and then implement function families.

1. **Formalize binary64 special-value rules**

   Define expected outputs for combinations of finite values, positive and negative zero, infinities, and NaNs. Include component signs and branch-side behavior.
2. **Build a table-driven special-value test layer**

   Test each function independently of the large reference corpus. Every special-case implementation should have direct regression coverage.
3. **Implement trigonometric and hyperbolic special cases**

   Prioritize `sin`, `cos`, `sinh`, `cosh`, `tan`, and `tanh`. Their Windows failures account for most of the current mismatch count.
4. **Implement inverse-function special cases**

   Address `asin`, `acos`, `atan`, `asinh`, `acosh`, and `atanh`, including signed-zero branch behavior.
5. **Resolve the two C99&#x20;**`acosh`**&#x20;discrepancies**

   Keep this work separate from the C++ implementation. Verify both output components and floating-point exception flags.
6. **Re-run the unchanged reference corpus**

   Validate on Ubuntu, Windows, and macOS. Preserve all original vectors and tolerances.

## **6. Important engineering safeguards**

Several details deserve explicit attention during implementation:

- **Do not use tolerance changes to hide semantic errors.** A wrong infinity sign or NaN component is not a rounding error.
- **Do not conflate output values with floating-point exceptions.** The fenv runner should continue testing exception flags independently.
- **Do not assume all zero values are interchangeable.** Signed zero determines which side of a branch cut is represented.
- **Do not make platform-specific behavior the specification.** Use the project's documented mathematical and IEEE-754 semantics as the target.
- **Do not call the implementation correctly rounded yet.** The current architecture delegates most functions to platform libraries, and the corpus's high-accuracy expectations do not establish correct rounding for every possible input.

## **7. Execution status and decision**

**Repository state**

Work in progress

- PR #23 remains open and unmerged.
- Ubuntu C++ tests pass.
- Windows C++ conformance remains at 1,925 / 2,097.
- Ubuntu C99/fenv remains at 1,277 / 1,279.
- Both macOS jobs were still queued at the latest status check.
- The reference corpus remains unchanged.

  **No merge or speculative numerical patch was made during this review.**

**My technical recommendation:** keep PR #23 as a focused input-construction and diagnostic improvement, then develop the deterministic binary64 special-value layer as a separate, test-driven implementation. That preserves the value of the existing work while avoiding a rushed rewrite of the numerical backend.

The next concrete task is to formalize and implement the special-value behavior for the 11 affected function families, starting with the trigonometric and hyperbolic functions. All changes should remain scoped to `auraecosystem/Cmath`.
