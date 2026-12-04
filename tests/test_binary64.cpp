#include "cmath/complex.hxx"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>

namespace {

void require(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(EXIT_FAILURE);
    }
}

bool near(double actual, double expected, double tolerance = 1e-12) {
    return std::abs(actual - expected) <= tolerance;
}

} // namespace

int main() {
    using cmathx::Complex;

    const Complex a{3.0, 4.0};
    const Complex b{1.0, -2.0};

    const auto sum = a + b;
    require(near(sum.real, 4.0) && near(sum.imag, 2.0), "complex addition");

    const auto product = a * b;
    require(near(product.real, 11.0) && near(product.imag, -2.0), "complex multiplication");

    const auto quotient = a / b;
    require(near(quotient.real, -1.0) && near(quotient.imag, 2.0), "complex division");

    require(near(cmathx::magnitude(a), 5.0), "hypot-based magnitude");
    require(near(cmathx::argument({0.0, 1.0}), std::acos(-1.0) / 2.0), "argument");

    const auto square_root = cmathx::sqrt({-4.0, -0.0});
    require(near(square_root.real, 0.0), "sqrt negative real real component");
    require(near(square_root.imag, -2.0), "sqrt preserves lower-side branch selection");

    const auto logarithm = cmathx::log({-1.0, -0.0});
    require(near(logarithm.real, 0.0), "log negative real real component");
    require(near(logarithm.imag, -std::acos(-1.0)), "log signed-zero branch selection");

    const double inf = std::numeric_limits<double>::infinity();
    const double nan = std::numeric_limits<double>::quiet_NaN();
    require(cmathx::classify({inf, 0.0}) == cmathx::Classification::infinite,
            "infinity classification");
    require(cmathx::is_nan({0.0, nan}), "NaN classification");
    require(cmathx::is_finite({1.0, -2.0}), "finite classification");

    const double pi = std::acos(-1.0);
    const auto acos_upper = cmathx::acos({2.0, 0.0});
    const auto acos_lower = cmathx::acos({2.0, -0.0});
    require(acos_upper.real == 0.0 && near(acos_upper.imag, -std::acosh(2.0)),
            "acos real-axis upper branch");
    require(acos_lower.real == 0.0 && near(acos_lower.imag, std::acosh(2.0)),
            "acos real-axis lower branch");
    const auto acos_negative = cmathx::acos({-2.0, 0.0});
    require(near(acos_negative.real, pi) && near(acos_negative.imag, -std::acosh(2.0)),
            "acos negative real-axis branch");

    const auto tan_invalid = cmathx::tan({inf, 0.0});
    require(std::isnan(tan_invalid.real) && std::isnan(tan_invalid.imag),
            "tan infinite real-axis input");
    const auto tanh_invalid = cmathx::tanh({0.0, inf});
    require(std::isnan(tanh_invalid.real) && std::isnan(tanh_invalid.imag),
            "tanh infinite imaginary-axis input");

    const auto sin_inf_real = cmathx::sin({inf, 0.0});
    require(std::isnan(sin_inf_real.real) && sin_inf_real.imag == 0.0,
            "sin infinite real input preserves zero component");
    const auto sin_inf_imag = cmathx::sin({0.0, inf});
    require(sin_inf_imag.real == 0.0 && std::isinf(sin_inf_imag.imag),
            "sin infinite imaginary input");
    const auto cos_inf_real = cmathx::cos({inf, -0.0});
    require(std::isnan(cos_inf_real.real) && cos_inf_real.imag == 0.0,
            "cos infinite real input preserves zero component");
    const auto sinh_inf_real = cmathx::sinh({-inf, -0.0});
    require(std::isinf(sinh_inf_real.real) && std::signbit(sinh_inf_real.real) &&
                sinh_inf_real.imag == 0.0 && std::signbit(sinh_inf_real.imag),
            "sinh preserves signed zeros for infinite real input");
    const auto cosh_inf_real = cmathx::cosh({-inf, 0.0});
    require(std::isinf(cosh_inf_real.real) && cosh_inf_real.real > 0.0 &&
                cosh_inf_real.imag == 0.0 && std::signbit(cosh_inf_real.imag),
            "cosh preserves signed zero for negative infinite real input");
    const auto tan_inf_imag = cmathx::tan({1.4, inf});
    require(tan_inf_imag.real == 0.0 && tan_inf_imag.imag == 1.0,
            "tan infinite imaginary input");
    const auto tanh_inf_real = cmathx::tanh({-inf, 2.1});
    require(tanh_inf_real.real == -1.0 && tanh_inf_real.imag == 0.0,
            "tanh infinite real input");

    const auto zero_conjugate = cmathx::conjugate({2.0, 0.0});
    require(std::signbit(zero_conjugate.imag), "conjugate flips imaginary zero sign");

    std::cout << "CMath binary64 smoke tests passed\n";
    return EXIT_SUCCESS;
}
