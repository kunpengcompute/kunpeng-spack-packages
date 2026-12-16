/* fftw3_compat.c - Compatibility stubs for KML FFTW3 wrapper
 *
 * KML's libfftw3.so is a wrapper around libkfft.so, but it doesn't
 * export some functions.  This file provides:
 * 1. fftw_alloc_complex / fftwf_alloc_complex (missing allocators)
 * 2. dfftw_plan_dft_r2c_1d_ / dfftw_plan_dft_r2c_2d_ etc. (missing
 *    Fortran 77 wrappers for 1d/2d variants, used by octopus 5.0.1)
 *
 * The 1d/2d wrappers call the existing dfftw_plan_dft_r2c_ / 
 * dfftw_plan_dft_c2r_ (multi-dim) functions.
 */

#include <stddef.h>
#include <stdlib.h>

/* fftw_complex is double[2], size = 16 bytes */
extern void *fftw_malloc(size_t n);
extern void fftw_free(void *p);

void *fftw_alloc_complex(size_t n) {
    return fftw_malloc(n * 16);
}

void *fftw_alloc_real(size_t n) {
    return fftw_malloc(n * sizeof(double));
}

/* float versions */
void *fftwf_alloc_complex(size_t n) {
    return malloc(n * 8);
}

void *fftwf_alloc_real(size_t n) {
    return malloc(n * sizeof(float));
}

/* ----------------------------------------------------------------
 * Fortran 77 wrappers for missing dfftw_plan_dft_r2c_1d/2d and
 * dfftw_plan_dft_c2r_1d/2d.  KML exports the generic (multi-dim)
 * versions but not the 1d/2d convenience wrappers.
 *
 * The generic prototype (from KML) is:
 *   void dfftw_plan_dft_r2c_(int *rank, int *n, double *in,
 *       double *out, int *sign, unsigned *flags);
 * But octopus 5.0.1 calls the 1d/2d-specific forms:
 *   void dfftw_plan_dft_r2c_1d_(int *n, double *in, double *out,
 *       unsigned *flags);
 *   void dfftw_plan_dft_r2c_2d_(int *n0, int *n1, double *in,
 *       double *out, unsigned *flags);
 *
 * We call the C API versions (fftw_plan_dft_r2c_1d etc.) which
 * ARE exported by KML's libfftw3.so.
 * ---------------------------------------------------------------- */

/* KML exports these C functions: */
extern void *fftw_plan_dft_r2c_1d(int n, double *in, double *out,
                                  unsigned flags);
extern void *fftw_plan_dft_r2c_2d(int n0, int n1, double *in, double *out,
                                  unsigned flags);
extern void *fftw_plan_dft_c2r_1d(int n, double *in, double *out,
                                  unsigned flags);
extern void *fftw_plan_dft_c2r_2d(int n0, int n1, double *in, double *out,
                                  unsigned flags);
extern void *fftw_plan_r2r_1d(int n, double *in, double *out,
                               int kind, unsigned flags);
extern void *fftw_plan_r2r_2d(int n0, int n1, double *in, double *out,
                               int kind0, int kind1, unsigned flags);
extern void *fftw_plan_r2r_3d(int n0, int n1, int n2, double *in,
                              double *out, int kind0, int kind1, int kind2,
                              unsigned flags);
extern void fftw_destroy_plan(void *plan);
extern void fftw_execute(const void *plan);
extern void fftw_execute_dft_r2c(const void *plan, const double *in,
                                  double *out);
extern void fftw_execute_dft_c2r(const void *plan, const double *in,
                                  double *out);
extern void fftw_execute_r2r(const void *plan, const double *in,
                             double *out);

/* Fortran 77 wrappers (double precision, underscore suffix) */
/* dfftw_plan_dft_r2c_1d_(n, in, out, flags) */
void *dfftw_plan_dft_r2c_1d_(int *n, double *in, double *out,
                              unsigned *flags) {
    return fftw_plan_dft_r2c_1d(*n, in, out, *flags);
}

/* dfftw_plan_dft_r2c_2d_(n0, n1, in, out, flags) */
void *dfftw_plan_dft_r2c_2d_(int *n0, int *n1, double *in, double *out,
                              unsigned *flags) {
    return fftw_plan_dft_r2c_2d(*n0, *n1, in, out, *flags);
}

/* dfftw_plan_dft_c2r_1d_(n, in, out, flags) */
void *dfftw_plan_dft_c2r_1d_(int *n, double *in, double *out,
                              unsigned *flags) {
    return fftw_plan_dft_c2r_1d(*n, in, out, *flags);
}

/* dfftw_plan_dft_c2r_2d_(n0, n1, in, out, flags) */
void *dfftw_plan_dft_c2r_2d_(int *n0, int *n1, double *in, double *out,
                              unsigned *flags) {
    return fftw_plan_dft_c2r_2d(*n0, *n1, in, out, *flags);
}

/* dfftw_plan_r2r_1d_(n, in, out, kind, flags) */
void *dfftw_plan_r2r_1d_(int *n, double *in, double *out,
                           int *kind, unsigned *flags) {
    return fftw_plan_r2r_1d(*n, in, out, *kind, *flags);
}

/* dfftw_plan_r2r_2d_(n0, n1, in, out, kind0, kind1, flags) */
void *dfftw_plan_r2r_2d_(int *n0, int *n1, double *in, double *out,
                          int *kind0, int *kind1, unsigned *flags) {
    return fftw_plan_r2r_2d(*n0, *n1, in, out, *kind0, *kind1, *flags);
}

/* dfftw_plan_r2r_3d_(n0, n1, n2, in, out, kind0, kind1, kind2, flags) */
void *dfftw_plan_r2r_3d_(int *n0, int *n1, int *n2, double *in,
                         double *out, int *kind0, int *kind1, int *kind2,
                         unsigned *flags) {
    return fftw_plan_r2r_3d(*n0, *n1, *n2, in, out, *kind0, *kind1,
                             *kind2, *flags);
}

/* dfftw_destroy_plan_(plan) */
void dfftw_destroy_plan_(void **plan) {
    fftw_destroy_plan(*plan);
}

/* dfftw_execute_(plan) */
void dfftw_execute_(void **plan) {
    fftw_execute(*plan);
}

/* dfftw_execute_dft_r2c_(plan, in, out) */
void dfftw_execute_dft_r2c_(void **plan, double *in, double *out) {
    fftw_execute_dft_r2c(*plan, in, out);
}

/* dfftw_execute_dft_c2r_(plan, in, out) */
void dfftw_execute_dft_c2r_(void **plan, double *in, double *out) {
    fftw_execute_dft_c2r(*plan, in, out);
}

/* dfftw_execute_r2r_(plan, in, out) */
void dfftw_execute_r2r_(void **plan, double *in, double *out) {
    fftw_execute_r2r(*plan, in, out);
}
