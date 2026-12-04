from pathlib import Path

c_code = r"""#include <complex.h>
#include <string.h>

static void wrap_cacos(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacos(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_cacosh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacosh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_casin(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = casin(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_casinh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = casinh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_catan(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = catan(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_catanh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = catanh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_ccos(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = ccos(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_ccosh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = ccosh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_csin(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = csin(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_csinh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = csinh(in_re + in_im * I);
    *out_re = creal(res);
    *out_im = cimag(res);
}

void eval_c99_complex(const char *name, double in_re, double in_im, double *out_re, double *out_im) {
    if (!name || !out_re || !out_im) return;

    if (strcmp(name, "acos") == 0) {
        wrap_cacos(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "acosh") == 0) {
        wrap_cacosh(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "asin") == 0) {
        wrap_casin(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "asinh") == 0) {
        wrap_casinh(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "atan") == 0) {
        wrap_catan(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "atanh") == 0) {
        wrap_catanh(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "cos") == 0) {
        wrap_ccos(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "cosh") == 0) {
        wrap_ccosh(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "sin") == 0) {
        wrap_csin(in_re, in_im, out_re, out_im);
    } else if (strcmp(name, "sinh") == 0) {
        wrap_csinh(in_re, in_im, out_re, out_im);
    }
}
"""

out_path = Path("libm_complex_wrap.c")
out_path.write_text(c_code, encoding="utf-8")
print("Wrote", out_path.resolve())
