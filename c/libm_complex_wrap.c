#include <complex.h>
#include <string.h>

static void wrap_cacos(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacos(in_re + in_im * I);
#include <fenv.h>
#include <string.h>

static void wrap_cacos(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacos(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_cacosh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = cacosh(in_re + in_im * I);
    double complex res = cacosh(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_casin(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = casin(in_re + in_im * I);
    double complex res = casin(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_casinh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = casinh(in_re + in_im * I);
    double complex res = casinh(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_catan(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = catan(in_re + in_im * I);
    double complex res = catan(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_catanh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = catanh(in_re + in_im * I);
    double complex res = catanh(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_ccos(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = ccos(in_re + in_im * I);
    double complex res = ccos(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_ccosh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = ccosh(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_csin(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = csin(in_re + in_im * I);
    double complex res = csin(CMPLX(in_re, in_im));
    *out_re = creal(res);
    *out_im = cimag(res);
}

static void wrap_csinh(double in_re, double in_im, double *out_re, double *out_im) {
    double complex res = csinh(in_re + in_im * I);
    double complex res = csinh(CMPLX(in_re, in_im));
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


/* Stable flag mask: divide-by-zero=1, overflow=2, invalid=4. */
int eval_c99_complex_fenv(const char *name, double in_re, double in_im,
                          double *out_re, double *out_im) {
    if (!name || !out_re || !out_im) return -1;
    (void)feclearexcept(FE_ALL_EXCEPT);
    eval_c99_complex(name, in_re, in_im, out_re, out_im);
    const int raised = fetestexcept(FE_DIVBYZERO | FE_OVERFLOW | FE_INVALID);
    int result = 0;
    if (raised & FE_DIVBYZERO) result |= 1;
    if (raised & FE_OVERFLOW) result |= 2;
    if (raised & FE_INVALID) result |= 4;
    return result;
}
