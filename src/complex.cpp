#include "cmath/complex.hxx"

#include <limits>

namespace cmathx {
namespace {

[[nodiscard]] std::complex<double> to_std(Complex value) noexcept {
    return {value.real, value.imag};
}

[[nodiscard]] Complex from_std(std::complex<double> value) noexcept {
    return {value.real(), value.imag()};
}

} // namespace

Classification classify(Complex value) noexcept {
    const bool real_nan = std::isnan(value.real);
    const bool imag_nan = std::isnan(value.imag);
    const bool real_inf = std::isinf(value.real);
    const bool imag_inf = std::isinf(value.imag);

    if (real_nan && imag_nan) return Classification::nan;
    if (real_inf || imag_inf) return Classification::infinite;
    if (real_nan || imag_nan) return Classification::mixed;
    return Classification::finite;
}

bool is_finite(Complex value) noexcept {
    return std::isfinite(value.real) && std::isfinite(value.imag);
}

bool is_nan(Complex value) noexcept {
    return std::isnan(value.real) || std::isnan(value.imag);
}

Complex conjugate(Complex value) noexcept {
    return {value.real, std::copysign(value.imag, -value.imag)};
}

double magnitude(Complex value) noexcept {
    return std::hypot(value.real, value.imag);
}

double argument(Complex value) noexcept {
    return std::atan2(value.imag, value.real);
}

Complex polar(Complex value) noexcept {
    return {magnitude(value), argument(value)};
}

Complex rect(double radius, double angle) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();

    if (std::isinf(angle)) {
        if (radius == 0.0) {
            return {std::copysign(0.0, radius), std::copysign(0.0, radius)};
        }
        if (std::isinf(radius)) {
            return {std::copysign(std::numeric_limits<double>::infinity(), radius), nan};
        }
        return {nan, nan};
    }

    if (std::isnan(angle)) {
        if (radius == 0.0) {
            return {std::copysign(0.0, radius), std::copysign(0.0, radius)};
        }
        if (std::isinf(radius)) {
            return {std::copysign(std::numeric_limits<double>::infinity(), radius), nan};
        }
        return {nan, nan};
    }

    if (std::isnan(radius)) {
        if (angle == 0.0) {
            return {nan, std::copysign(0.0, angle)};
        }
        return {nan, nan};
    }

    const double cosine = std::cos(angle);
    const double sine = std::sin(angle);
    if (std::isinf(radius)) {
        const double infinity = std::numeric_limits<double>::infinity();
        const auto scaled_infinity = [infinity, radius](double factor) {
            if (factor == 0.0) {
                return std::copysign(0.0, std::signbit(radius) != std::signbit(factor) ? -1.0 : 1.0);
            }
            return std::copysign(infinity, std::signbit(radius) != std::signbit(factor) ? -1.0 : 1.0);
        };
        return {scaled_infinity(cosine), scaled_infinity(sine)};
    }

    const auto result = std::polar(std::abs(radius), angle);
    const double sign = std::signbit(radius) ? -1.0 : 1.0;
    return {result.real() * sign, result.imag() * sign};
}

Complex operator+(Complex lhs, Complex rhs) noexcept {
    return {lhs.real + rhs.real, lhs.imag + rhs.imag};
}

Complex operator-(Complex lhs, Complex rhs) noexcept {
    return {lhs.real - rhs.real, lhs.imag - rhs.imag};
}

Complex operator*(Complex lhs, Complex rhs) noexcept {
    return {
        std::fma(lhs.real, rhs.real, -lhs.imag * rhs.imag),
        std::fma(lhs.real, rhs.imag, lhs.imag * rhs.real)
    };
}

Complex operator/(Complex lhs, Complex rhs) noexcept {
    return from_std(to_std(lhs) / to_std(rhs));
}

Complex operator-(Complex value) noexcept {
    return {-value.real, -value.imag};
}

Complex exp(Complex value) noexcept { return from_std(std::exp(to_std(value))); }
Complex log(Complex value) noexcept { return from_std(std::log(to_std(value))); }
Complex log10(Complex value) noexcept { return from_std(std::log10(to_std(value))); }
Complex sqrt(Complex value) noexcept { return from_std(std::sqrt(to_std(value))); }
Complex sin(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double x = value.real;
    const double y = value.imag;

    if (y == 0.0) {
        if (std::isfinite(x)) {
            return {std::sin(x), std::copysign(0.0, y * std::cos(x))};
        }
        return {nan, 0.0};
    }
    if (std::isinf(y)) {
        if (std::isfinite(x)) {
            if (x == 0.0) return {x, std::copysign(inf, y)};
            return {std::copysign(inf, std::sin(x)),
                    std::copysign(inf, std::cos(x) * y)};
        }
        return {nan, inf};
    }
    if (std::isnan(y)) {
        return x == 0.0 ? Complex{x, nan} : Complex{nan, nan};
    }
    if (!std::isfinite(x)) return {nan, nan};
    return from_std(std::sin(to_std(value)));
}

Complex cos(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double x = value.real;
    const double y = value.imag;

    if (y == 0.0) {
        if (std::isfinite(x)) {
            return {std::cos(x), std::copysign(0.0, -std::sin(x) * y)};
        }
        return {nan, 0.0};
    }
    if (std::isinf(y)) {
        if (std::isfinite(x)) {
            if (x == 0.0) {
                const bool negative_zero = std::signbit(x) == std::signbit(y);
                return {inf, std::copysign(0.0, negative_zero ? -1.0 : 1.0)};
            }
            return {std::copysign(inf, std::cos(x)),
                    std::copysign(inf, -std::sin(x) * y)};
        }
        return {inf, nan};
    }
    if (std::isnan(y)) {
        return x == 0.0 ? Complex{nan, 0.0} : Complex{nan, nan};
    }
    if (!std::isfinite(x)) return {nan, nan};
    return from_std(std::cos(to_std(value)));
}
Complex tan(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    if (value.imag == 0.0 && !std::isfinite(value.real)) return {nan, nan};
    if (std::isinf(value.imag)) {
        const double real_zero = std::isfinite(value.real)
            ? std::copysign(0.0, std::sin(2.0 * value.real)) : 0.0;
        return {real_zero, std::copysign(1.0, value.imag)};
    }
    if (std::isnan(value.imag)) {
        if (value.real == 0.0) return {value.real, nan};
        return {nan, nan};
    }
    return from_std(std::tan(to_std(value)));
}
Complex sinh(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double x = value.real;
    const double y = value.imag;

    if (y == 0.0) {
        if (std::isfinite(x)) return {std::sinh(x), y};
        if (std::isinf(x)) return {x, y};
        return {nan, y};
    }
    if (std::isinf(y)) {
        if (std::isinf(x)) return {x, nan};
        if (x == 0.0) return {0.0, nan};
        return {nan, nan};
    }
    if (std::isnan(y)) {
        if (x == 0.0) return {0.0, nan};
        if (std::isinf(x)) return {x, nan};
        return {nan, nan};
    }
    if (std::isinf(x)) {
        const double inf = std::numeric_limits<double>::infinity();
        return {std::copysign(inf, x * std::cos(y)), std::copysign(inf, std::sin(y))};
    }
    if (std::isnan(x)) return {nan, nan};
    return from_std(std::sinh(to_std(value)));
}

Complex cosh(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double x = value.real;
    const double y = value.imag;

    if (y == 0.0) {
        if (std::isfinite(x)) {
            const bool negative_zero = std::signbit(x) != std::signbit(y);
            return {std::cosh(x), std::copysign(0.0, negative_zero ? -1.0 : 1.0)};
        }
        if (std::isinf(x)) {
            const bool negative_zero = std::signbit(x) != std::signbit(y);
            return {inf, std::copysign(0.0, negative_zero ? -1.0 : 1.0)};
        }
        return {nan, 0.0};
    }
    if (std::isinf(y)) {
        if (std::isinf(x)) return {inf, nan};
        if (x == 0.0) return {nan, 0.0};
        return {nan, nan};
    }
    if (std::isnan(y)) {
        if (x == 0.0) return {nan, 0.0};
        if (std::isinf(x)) return {inf, nan};
        return {nan, nan};
    }
    if (std::isinf(x)) {
        return {std::copysign(inf, std::cos(y)), std::copysign(inf, std::sin(y) * x)};
    }
    if (std::isnan(x)) return {nan, nan};
    return from_std(std::cosh(to_std(value)));
}
Complex tanh(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    if (value.real == 0.0 && !std::isfinite(value.imag)) return {nan, nan};
    if (std::isinf(value.real)) {
        const double imag_zero = std::isfinite(value.imag)
            ? std::copysign(0.0, std::sin(2.0 * value.imag)) : 0.0;
        return {std::copysign(1.0, value.real), imag_zero};
    }
    if (std::isnan(value.real) && value.imag == 0.0) {
        return {nan, value.imag};
    }
    if (std::isnan(value.real) || std::isinf(value.imag) || std::isnan(value.imag)) {
        return {nan, nan};
    }
    return from_std(std::tanh(to_std(value)));
}
Complex asin(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double half_pi = std::acos(-1.0) / 2.0;
    const double quarter_pi = std::acos(-1.0) / 4.0;
    const double x = value.real;
    const double y = value.imag;

    if (std::isinf(x) && std::isinf(y)) {
        return {std::copysign(quarter_pi, x), std::copysign(inf, y)};
    }
    if (std::isinf(x)) {
        if (std::isnan(y)) return {nan, inf};
        return {std::copysign(half_pi, x), std::copysign(inf, y)};
    }
    if (std::isinf(y)) {
        if (std::isnan(x)) return {nan, std::copysign(inf, y)};
        return {std::copysign(0.0, x), std::copysign(inf, y)};
    }
    if (std::isnan(y) && x == 0.0) return {x, nan};
    if (std::isnan(x) || std::isnan(y)) return {nan, nan};
    return from_std(std::asin(to_std(value)));
}
Complex acos(Complex value) noexcept {
    // On the real axis the branch side is encoded by the sign of imaginary
    // zero. Handle it directly to preserve that sign and avoid libstdc++ /
    // libc++ discrepancies around the real branch cut and large magnitudes.
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double pi = std::acos(-1.0);
    const double x = value.real;
    const double y = value.imag;

    if (y == 0.0 && std::isfinite(x)) {
        if (x >= -1.0 && x <= 1.0) {
            return {std::acos(x), std::copysign(0.0, -y)};
        }
        if (x > 1.0) {
            return {0.0, std::copysign(std::acosh(x), -y)};
        }
        return {pi, std::copysign(std::acosh(-x), -y)};
    }
    if (std::isinf(x) && std::isinf(y)) {
        const double angle = std::signbit(x) ? 3.0 * pi / 4.0 : pi / 4.0;
        return {angle, std::copysign(inf, -y)};
    }
    if (std::isinf(x)) {
        if (std::isnan(y)) return {nan, inf};
        return {std::signbit(x) ? pi : 0.0, std::copysign(inf, -y)};
    }
    if (std::isinf(y)) {
        if (std::isnan(x)) return {nan, std::copysign(inf, -y)};
        return {pi / 2.0, std::copysign(inf, -y)};
    }
    if (std::isnan(y) && x == 0.0) return {pi / 2.0, nan};
    if (std::isnan(x) || std::isnan(y)) return {nan, nan};
    return from_std(std::acos(to_std(value)));
}
Complex atan(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double half_pi = std::acos(-1.0) / 2.0;
    const double x = value.real;
    const double y = value.imag;

    if (std::isinf(x)) {
        return {std::copysign(half_pi, x), std::copysign(0.0, y)};
    }
    if (std::isinf(y)) {
        if (std::isnan(x)) return {nan, std::copysign(0.0, y)};
        return {std::copysign(half_pi, x), std::copysign(0.0, y)};
    }
    if (std::isnan(x) && y == 0.0) return {nan, y};
    if (std::isnan(x) || std::isnan(y)) return {nan, nan};
    return from_std(std::atan(to_std(value)));
}
Complex asinh(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double quarter_pi = std::acos(-1.0) / 4.0;
    const double half_pi = std::acos(-1.0) / 2.0;
    const double x = value.real;
    const double y = value.imag;

    if (std::isinf(x) && std::isinf(y)) {
        return {x, std::copysign(quarter_pi, y)};
    }
    if (std::isinf(x)) {
        if (std::isnan(y)) return {x, nan};
        return {x, std::copysign(0.0, y)};
    }
    if (std::isinf(y)) {
        if (std::isnan(x)) return {inf, nan};
        return {std::copysign(inf, x), std::copysign(half_pi, y)};
    }
    if (std::isnan(x) && y == 0.0) return {nan, y};
    if (std::isnan(x) && std::isnan(y)) return {nan, nan};
    if (std::isnan(x) || std::isnan(y)) return {nan, nan};
    return from_std(std::asinh(to_std(value)));
}
Complex acosh(Complex value) noexcept {
    // Preserve C99 Annex G special-value results across standard libraries.
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double infinity = std::numeric_limits<double>::infinity();
    if (std::isnan(value.imag)) {
        if (std::isinf(value.real)) return {infinity, nan};
        if (std::isfinite(value.real)) return {nan, nan};
    }
    if (std::isnan(value.real) && std::isinf(value.imag)) {
        return {infinity, nan};
    }
    return from_std(std::acosh(to_std(value)));
}
Complex atanh(Complex value) noexcept {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double half_pi = std::acos(-1.0) / 2.0;
    const double x = value.real;
    const double y = value.imag;

    if (std::isinf(x)) {
        if (std::isnan(y)) return {std::copysign(0.0, x), nan};
        return {std::copysign(0.0, x), std::copysign(half_pi, y)};
    }
    if (std::isinf(y)) {
        if (std::isnan(x)) return {0.0, std::copysign(half_pi, y)};
        return {std::copysign(0.0, x), std::copysign(half_pi, y)};
    }
    if (std::isnan(y) && x == 0.0) return {x, nan};
    if (std::isnan(x) || std::isnan(y)) return {nan, nan};
    return from_std(std::atanh(to_std(value)));
}

} // namespace cmathx
