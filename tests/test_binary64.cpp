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

    const auto acosh_zero_nan = cmathx::acosh({0.0, nan});
    require(std::isnan(acosh_zero_nan.real) && std::isnan(acosh_zero_nan.imag),
            "acosh finite real with NaN imaginary follows Annex G");

    const auto acosh_inf_nan = cmathx::acosh({inf, nan});
    require(std::isinf(acosh_inf_nan.real) && std::isnan(acosh_inf_nan.imag),
            "acosh infinity with NaN imaginary follows Annex G");

    const auto tanh_zero_inf = cmathx::tanh({0.0, inf});
    require(std::isnan(tanh_zero_inf.real) && std::isnan(tanh_zero_inf.imag),
            "tanh zero real with infinite imaginary follows Annex G");

    const auto tan_inf_zero = cmathx::tan({inf, -0.0});
    require(std::isnan(tan_inf_zero.real) && std::isnan(tan_inf_zero.imag),
            "tan infinite real with zero imaginary follows Annex G");

    const auto zero_conjugate = cmathx::conjugate({2.0, 0.0});
    require(std::signbit(zero_conjugate.imag), "conjugate flips imaginary zero sign");

    std::cout << "CMath binary64 smoke tests passed\n";
    return EXIT_SUCCESS;
}
