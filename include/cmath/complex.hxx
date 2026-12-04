#pragma once

#include <cmath>
#include <complex>

namespace cmathx {

struct Complex final {
    double real{0.0};
    double imag{0.0};

    constexpr Complex() noexcept = default;
    constexpr Complex(double real_part, double imag_part = 0.0) noexcept
        : real(real_part), imag(imag_part) {}
};

enum class Classification {
    finite,
    infinite,
    nan,
    mixed
};

[[nodiscard]] Classification classify(Complex value) noexcept;
[[nodiscard]] bool is_finite(Complex value) noexcept;
[[nodiscard]] bool is_nan(Complex value) noexcept;
[[nodiscard]] Complex conjugate(Complex value) noexcept;
[[nodiscard]] double magnitude(Complex value) noexcept;
[[nodiscard]] double argument(Complex value) noexcept;

// Polar returns {magnitude, argument}; rect converts {radius, angle} to Cartesian form.
[[nodiscard]] Complex polar(Complex value) noexcept;
[[nodiscard]] Complex rect(double radius, double angle) noexcept;

[[nodiscard]] Complex operator+(Complex lhs, Complex rhs) noexcept;
[[nodiscard]] Complex operator-(Complex lhs, Complex rhs) noexcept;
[[nodiscard]] Complex operator*(Complex lhs, Complex rhs) noexcept;
[[nodiscard]] Complex operator/(Complex lhs, Complex rhs) noexcept;
[[nodiscard]] Complex operator-(Complex value) noexcept;

[[nodiscard]] Complex exp(Complex value) noexcept;
[[nodiscard]] Complex log(Complex value) noexcept;
[[nodiscard]] Complex log10(Complex value) noexcept;
[[nodiscard]] Complex sqrt(Complex value) noexcept;
[[nodiscard]] Complex sin(Complex value) noexcept;
[[nodiscard]] Complex cos(Complex value) noexcept;
[[nodiscard]] Complex tan(Complex value) noexcept;
[[nodiscard]] Complex sinh(Complex value) noexcept;
[[nodiscard]] Complex cosh(Complex value) noexcept;
[[nodiscard]] Complex tanh(Complex value) noexcept;
[[nodiscard]] Complex asin(Complex value) noexcept;
[[nodiscard]] Complex acos(Complex value) noexcept;
[[nodiscard]] Complex atan(Complex value) noexcept;
[[nodiscard]] Complex asinh(Complex value) noexcept;
[[nodiscard]] Complex acosh(Complex value) noexcept;
[[nodiscard]] Complex atanh(Complex value) noexcept;

} // namespace cmathx
