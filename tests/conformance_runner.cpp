#include "cmath/complex.hxx"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cerrno>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>

namespace {

struct TestCase {
    std::string id;
    std::string function;
    cmathx::Complex input;
    cmathx::Complex expected;
    std::unordered_set<std::string> flags;
};

double parse_number(const std::string& token) {
    // strtod preserves representable subnormals even when ERANGE is set
    // because the decimal input underflows during conversion.
    errno = 0;
    char* end = nullptr;
    const double value = std::strtod(token.c_str(), &end);
    if (end == token.c_str() || end != token.c_str() + token.size()) {
        throw std::runtime_error("invalid numeric token: " + token);
    }
    if (errno == ERANGE && std::isinf(value)) {
        // Reject finite decimal overflow (for example, 1e309). Explicit
        // infinity tokens are accepted by strtod without ERANGE.
        throw std::runtime_error("numeric overflow: " + token);
    }
    if (errno == ERANGE && value == 0.0) {
        // A value below the representable range rounds to signed zero.
        return value;
    }
    return value;
}

bool parse_line(const std::string& line, TestCase& test, std::string& error) {
    std::istringstream stream(line);
    std::string real_input;
    std::string imag_input;
    std::string arrow;
    std::string real_expected;
    std::string imag_expected;

    if (!(stream >> test.id >> test.function >> real_input >> imag_input
                 >> arrow >> real_expected >> imag_expected)) {
        error = "expected: id function real imag -> expected_real expected_imag [flags]";
        return false;
    }
    if (arrow != "->") {
        error = "expected '->' separator";
        return false;
    }

    try {
        test.input = {parse_number(real_input), parse_number(imag_input)};
        test.expected = {parse_number(real_expected), parse_number(imag_expected)};
    } catch (const std::exception& exception) {
        error = exception.what();
        return false;
    }

    static const std::unordered_set<std::string> known_flags{
        "divide-by-zero", "overflow", "invalid",
        "ignore-real-sign", "ignore-imag-sign"
    };
    std::string flag;
    while (stream >> flag) {
        if (!known_flags.contains(flag)) {
            error = "unknown flag: " + flag;
            return false;
        }
        test.flags.insert(flag);
    }
    return true;
}

cmathx::Complex evaluate(const TestCase& test) {
    const auto z = test.input;
    if (test.function == "acos") return cmathx::acos(z);
    if (test.function == "acosh") return cmathx::acosh(z);
    if (test.function == "asin") return cmathx::asin(z);
    if (test.function == "asinh") return cmathx::asinh(z);
    if (test.function == "atan") return cmathx::atan(z);
    if (test.function == "atanh") return cmathx::atanh(z);
    if (test.function == "cos") return cmathx::cos(z);
    if (test.function == "cosh") return cmathx::cosh(z);
    if (test.function == "exp") return cmathx::exp(z);
    if (test.function == "log") return cmathx::log(z);
    if (test.function == "log10") return cmathx::log10(z);
    if (test.function == "sin") return cmathx::sin(z);
    if (test.function == "sinh") return cmathx::sinh(z);
    if (test.function == "sqrt") return cmathx::sqrt(z);
    if (test.function == "tan") return cmathx::tan(z);
    if (test.function == "tanh") return cmathx::tanh(z);
    if (test.function == "polar") return cmathx::polar(z);
    if (test.function == "rect") return cmathx::rect(z.real, z.imag);
    throw std::runtime_error("unsupported function: " + test.function);
}

double ulp(double value) {
    const double toward_positive = std::nextafter(
        value, std::numeric_limits<double>::infinity());
    if (std::isinf(toward_positive)) {
        // At DBL_MAX, use the spacing to the previous representable value.
        return std::abs(value - std::nextafter(
            value, -std::numeric_limits<double>::infinity()));
    }
    const double distance = std::abs(toward_positive - value);
    return distance == 0.0 ? std::numeric_limits<double>::denorm_min() : distance;
}

bool component_matches(double actual, double expected, bool ignore_sign) {
    if (std::isnan(expected)) return std::isnan(actual);
    if (std::isinf(expected)) {
        return std::isinf(actual) && (ignore_sign || std::signbit(actual) == std::signbit(expected));
    }
    if (!std::isfinite(actual)) return false;

    if (expected == 0.0 && actual == 0.0) {
        return ignore_sign || std::signbit(actual) == std::signbit(expected);
    }
    if (expected == 0.0 || actual == 0.0) {
        return std::abs(actual - expected) <= 4.0 * std::numeric_limits<double>::denorm_min();
    }
    return std::abs(actual - expected) <= 4.0 * ulp(expected);
}

bool matches(const TestCase& test, cmathx::Complex actual) {
    return component_matches(actual.real, test.expected.real,
                             test.flags.contains("ignore-real-sign")) &&
           component_matches(actual.imag, test.expected.imag,
                             test.flags.contains("ignore-imag-sign"));
}

} // namespace

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "Usage: cmath_conformance_runner <reference-file.math>\n";
        return EXIT_FAILURE;
    }

    std::ifstream input(argv[1]);
    if (!input) {
        std::cerr << "Unable to open corpus: " << argv[1] << '\n';
        return EXIT_FAILURE;
    }

    std::unordered_map<std::string, std::size_t> totals;
    std::unordered_map<std::string, std::size_t> failures;
    std::size_t passed = 0;
    std::size_t failed = 0;
    std::size_t line_number = 0;
    std::string line;

    while (std::getline(input, line)) {
        ++line_number;
        const auto first = line.find_first_not_of(" \t\r");
        if (first == std::string::npos || line.compare(first, 2, "--") == 0) {
            continue;
        }

        TestCase test;
        std::string error;
        if (!parse_line(line, test, error)) {
            std::cerr << "Parse error at line " << line_number << ": " << error
                      << "\n  " << line << '\n';
            return EXIT_FAILURE;
        }

        ++totals[test.function];
        try {
            const auto actual = evaluate(test);
            if (matches(test, actual)) {
                ++passed;
            } else {
                ++failed;
                ++failures[test.function];
                if (failed <= 30) {
                    std::cerr << std::setprecision(17)
                              << "FAIL " << test.id << " (" << test.function << ")"
                              << " input=(" << test.input.real << ", " << test.input.imag << ")"
                              << " expected=(" << test.expected.real << ", " << test.expected.imag << ")"
                              << " actual=(" << actual.real << ", " << actual.imag << ")\n";
                }
            }
        } catch (const std::exception& exception) {
            ++failed;
            ++failures[test.function];
            if (failed <= 30) {
                std::cerr << "ERROR " << test.id << ": " << exception.what() << '\n';
            }
        }
    }

    const std::size_t total = passed + failed;
    std::cout << "CMath conformance: " << passed << "/" << total
              << " passed, " << failed << " failed\n";
    for (const auto& [function, count] : totals) {
        std::cout << "  " << function << ": " << (count - failures[function])
                  << "/" << count << " passed\n";
    }

    if (total != 2097) {
        std::cerr << "Corpus record count mismatch: expected 2097, found " << total << '\n';
        return EXIT_FAILURE;
    }
    return failed == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
