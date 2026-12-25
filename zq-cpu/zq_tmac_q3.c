#include "zq_tmac_q3.h"
#include <immintrin.h>
#include <math.h>
#include <omp.h>
#include <stdlib.h>
#include <string.h>

#define GRP 64
#define PANEL 32
#define NPAIRS_G (GRP / 2)
#define NQUADS_G (GRP / 4)

static const int8_t BASE_A[16] = {-15,-15,-15,-15, -5,-5,-5,-5,  5, 5, 5, 5, 15,15,15,15};
static const int8_t BASE_B[16] = {-15, -5,  5, 15,-15,-5, 5,15,-15,-5, 5,15,-15,-5, 5,15};
static const float LEVELS8[8]  = {-18.0f, -12.0f, -8.0f, -2.0f, 2.0f, 8.0f, 12.0f, 18.0f};

static void* alloc64(size_t n) {
    size_t sz = (n + 63) & ~(size_t)63;
    return aligned_alloc(64, sz ? sz : 64);
}

static void fwht64_inplace(float *v) {
    for (int len = 1; len < 64; len <<= 1) {
        for (int i = 0; i < 64; i += (len << 1)) {
            for (int j = 0; j < len; j++) {
                float a = v[i + j], b = v[i + j + len];
                v[i + j] = a + b; v[i + j + len] = a - b;
            }
        }
    }
    for (int i = 0; i < 64; i++) v[i] *= 0.125f;
}

static inline int quant_level8(float z) {
    if (z < 0.0f) {
        if (z < -10.0f) return (z < -15.0f) ? 0 : 1;
        else            return (z < -5.0f)  ? 2 : 3;
    } else {
        if (z < 10.0f)  return (z < 5.0f)   ? 4 : 5;
        else            return (z < 15.0f)  ? 6 : 7;
    }
}

static float solve_opt_scale64(const float *tmp, int *codes_out) {
    double ss = 0.0;
    for (int i = 0; i < GRP; i++) ss += (double)tmp[i] * tmp[i];
    float rms = (float)sqrt(ss / GRP);
    float sc = (rms > 1e-8f) ? (rms / 8.2f) : 1e-8f;
    for (int iter = 0; iter < 3; iter++) {
        float inv_sc = 1.0f / sc;
        double num = 0.0, den = 0.0;
        for (int i = 0; i < GRP; i++) {
            int c = quant_level8(tmp[i] * inv_sc);
            codes_out[i] = c;
            double q = LEVELS8[c];
            num += (double)tmp[i] * q; den += q * q;
        }
        if (den > 1e-12) sc = (float)(num / den);
        if (sc < 1e-8f) sc = 1e-8f;
    }
    float inv_sc = 1.0f / sc;
    for (int i = 0; i < GRP; i++) codes_out[i] = quant_level8(tmp[i] * inv_sc);
    return sc;
}

zq_tmac_q3_matrix* zq_tmac_q3_quantize(const float *W_fp32, int M, int K) {
    if (!W_fp32 || M <= 0 || K <= 0 || (M % PANEL) != 0 || (K % GRP) != 0) return NULL;
    zq_tmac_q3_matrix *mat = (zq_tmac_q3_matrix*)calloc(1, sizeof(zq_tmac_q3_matrix));
    mat->M = M; mat->K = K;
    int npanels = M / PANEL, ngrp = K / GRP;
    size_t b_sz = (size_t)npanels * ngrp * NPAIRS_G * 16;
    size_t r_sz = (size_t)npanels * ngrp * NQUADS_G * 16;
    size_t s_cnt = (size_t)npanels * ngrp * PANEL;
    mat->W_base = (uint8_t*)alloc64(b_sz);
    mat->W_res  = (uint8_t*)alloc64(r_sz);
    mat->W_scale = (float*)alloc64(s_cnt * sizeof(float));
    mat->disk_bytes_fp16_scales = b_sz + r_sz + s_cnt * 2;

    #pragma omp parallel for schedule(static)
    for (int pn = 0; pn < npanels; pn++) {
        float tmp[GRP];
        int q_code[PANEL][GRP];
        int r0 = pn * PANEL;
        for (int g = 0; g < ngrp; g++) {
            for (int r = 0; r < PANEL; r++) {
                memcpy(tmp, W_fp32 + (size_t)(r0 + r) * K + g * GRP, GRP * sizeof(float));
                fwht64_inplace(tmp);
                mat->W_scale[(size_t)(pn * ngrp + g) * PANEL + r] = solve_opt_scale64(tmp, q_code[r]);
            }
            uint8_t *pb = mat->W_base + (size_t)(pn * ngrp + g) * NPAIRS_G * 16;
            uint8_t *pr = mat->W_res  + (size_t)(pn * ngrp + g) * NQUADS_G * 16;
            for (int p = 0; p < NPAIRS_G; p++) {
                uint8_t *col = pb + p * 16;
                for (int i = 0; i < 16; i++) {
                    int c_lo = ((q_code[i][2*p] >> 1) << 2) | (q_code[i][2*p + 1] >> 1);
                    int c_hi = ((q_code[16+i][2*p] >> 1) << 2) | (q_code[16+i][2*p + 1] >> 1);
                    col[i] = (uint8_t)(c_lo | (c_hi << 4));
                }
            }
            for (int q = 0; q < NQUADS_G; q++) {
                uint8_t *col = pr + q * 16;
                for (int i = 0; i < 16; i++) {
                    int r_lo = (q_code[i][4*q] & 1) | ((q_code[i][4*q+1] & 1) << 1) | ((q_code[i][4*q+2] & 1) << 2) | ((q_code[i][4*q+3] & 1) << 3);
                    int r_hi = (q_code[16+i][4*q] & 1) | ((q_code[16+i][4*q+1] & 1) << 1) | ((q_code[16+i][4*q+2] & 1) << 2) | ((q_code[16+i][4*q+3] & 1) << 3);
                    col[i] = (uint8_t)(r_lo | (r_hi << 4));
                }
            }
        }
    }
    return mat;
}

void zq_tmac_q3_free_matrix(zq_tmac_q3_matrix *mat) {
    if (!mat) return;
    free(mat->W_base); free(mat->W_res); free(mat->W_scale); free(mat);
}

zq_tmac_q3_workspace* zq_tmac_q3_alloc_workspace(int max_K) {
    zq_tmac_q3_workspace *ws = (zq_tmac_q3_workspace*)calloc(1, sizeof(zq_tmac_q3_workspace));
    ws->max_K = max_K;
    ws->x_rot = (float*)alloc64((size_t)max_K * sizeof(float));
    ws->x_q   = (int16_t*)alloc64((size_t)max_K * sizeof(int16_t));
    ws->blut_lo = (uint8_t*)alloc64((size_t)(max_K / 2) * 16);
    ws->blut_hi = (uint8_t*)alloc64((size_t)(max_K / 2) * 16);
    ws->rlut_lo = (uint8_t*)alloc64((size_t)(max_K / 4) * 16);
    ws->rlut_hi = (uint8_t*)alloc64((size_t)(max_K / 4) * 16);
    return ws;
}

void zq_tmac_q3_free_workspace(zq_tmac_q3_workspace *ws) {
    if (!ws) return;
    free(ws->x_rot); free(ws->x_q); free(ws->blut_lo); free(ws->blut_hi); free(ws->rlut_lo); free(ws->rlut_hi); free(ws);
}

float zq_tmac_q3_prepare_x(const float *x_fp32, int K, zq_tmac_q3_workspace *ws) {
    memcpy(ws->x_rot, x_fp32, (size_t)K * sizeof(float));
    for (int i = 0; i < K; i += 64) fwht64_inplace(ws->x_rot + i);
    float amax = 0.0f;
    for (int i = 0; i < K; i++) { float a = fabsf(ws->x_rot[i]); if (a > amax) amax = a; }
    float scale_x = (amax > 1e-8f) ? (amax / 511.0f) : 1.0f;
    float inv_sx = 1.0f / scale_x;
    for (int i = 0; i < K; i++) {
        int v = (int)lrintf(ws->x_rot[i] * inv_sx);
        if (v > 511) v = 511; else if (v < -511) v = -511;
        ws->x_q[i] = (int16_t)v;
    }
    for (int p = 0; p < K / 2; p++) {
        int x0 = ws->x_q[2*p], x1 = ws->x_q[2*p + 1];
        uint8_t *lo = ws->blut_lo + p * 16, *hi = ws->blut_hi + p * 16;
        for (int c = 0; c < 16; c++) {
            int16_t v = (int16_t)(BASE_A[c] * x0 + BASE_B[c] * x1);
            lo[c] = (uint8_t)(v & 0xFF); hi[c] = (uint8_t)(((uint16_t)v) >> 8);
        }
    }
    for (int q = 0; q < K / 4; q++) {
        int x0 = ws->x_q[4*q], x1 = ws->x_q[4*q+1], x2 = ws->x_q[4*q+2], x3 = ws->x_q[4*q+3];
        uint8_t *lo = ws->rlut_lo + q * 16, *hi = ws->rlut_hi + q * 16;
        for (int m = 0; m < 16; m++) {
            int16_t v = (int16_t)(((m & 1) ? 3 : -3) * x0 + ((m & 2) ? 3 : -3) * x1 + ((m & 4) ? 3 : -3) * x2 + ((m & 8) ? 3 : -3) * x3);
            lo[m] = (uint8_t)(v & 0xFF); hi[m] = (uint8_t)(((uint16_t)v) >> 8);
        }
    }
    return scale_x;
}

void zq_tmac_q3_gemv_prepared(const zq_tmac_q3_matrix *mat, const zq_tmac_q3_workspace *ws, float scale_x, float *y_fp32, int nthreads) {
    const int npanels = mat->M / PANEL, ngrp = mat->K / GRP;
    const __m128i mask0f = _mm_set1_epi8(0x0F);
    const __m256 vsx = _mm256_set1_ps(scale_x);

    #pragma omp parallel for schedule(static) num_threads(nthreads)
    for (int pn = 0; pn < npanels; pn++) {
        __m256 f0 = _mm256_setzero_ps(), f1 = _mm256_setzero_ps();
        __m256 f2 = _mm256_setzero_ps(), f3 = _mm256_setzero_ps();
        for (int g = 0; g < ngrp; g++) {
            const uint8_t *pb = mat->W_base + (size_t)(pn * ngrp + g) * NPAIRS_G * 16;
            const uint8_t *pr = mat->W_res  + (size_t)(pn * ngrp + g) * NQUADS_G * 16;
            const float   *ps = mat->W_scale + (size_t)(pn * ngrp + g) * PANEL;
            const uint8_t *blo = ws->blut_lo + g * NPAIRS_G * 16, *bhi = ws->blut_hi + g * NPAIRS_G * 16;
            const uint8_t *rlo = ws->rlut_lo + g * NQUADS_G * 16, *rhi = ws->rlut_hi + g * NQUADS_G * 16;
            __m256i a0 = _mm256_setzero_si256(), a1 = _mm256_setzero_si256();
            __m256i a2 = _mm256_setzero_si256(), a3 = _mm256_setzero_si256();
            for (int p = 0; p < NPAIRS_G; p += 2) {
                __m128i tlo0 = _mm_load_si128((const __m128i *)(blo + p * 16));
                __m128i thi0 = _mm_load_si128((const __m128i *)(bhi + p * 16));
                __m128i tlo1 = _mm_load_si128((const __m128i *)(blo + (p+1) * 16));
                __m128i thi1 = _mm_load_si128((const __m128i *)(bhi + (p+1) * 16));
                __m128i c0 = _mm_load_si128((const __m128i *)(pb + p * 16));
                __m128i c1 = _mm_load_si128((const __m128i *)(pb + (p+1) * 16));
                __m128i c0l = _mm_and_si128(c0, mask0f), c0h = _mm_and_si128(_mm_srli_epi16(c0, 4), mask0f);
                __m128i c1l = _mm_and_si128(c1, mask0f), c1h = _mm_and_si128(_mm_srli_epi16(c1, 4), mask0f);
                __m128i l0 = _mm_shuffle_epi8(tlo0, c0l), h0 = _mm_shuffle_epi8(thi0, c0l);
                __m128i l1 = _mm_shuffle_epi8(tlo1, c1l), h1 = _mm_shuffle_epi8(thi1, c1l);
                a0 = _mm256_add_epi32(a0, _mm256_cvtepi16_epi32(_mm_add_epi16(_mm_unpacklo_epi8(l0, h0), _mm_unpacklo_epi8(l1, h1))));
                a1 = _mm256_add_epi32(a1, _mm256_cvtepi16_epi32(_mm_add_epi16(_mm_unpackhi_epi8(l0, h0), _mm_unpackhi_epi8(l1, h1))));
                __m128i rl0 = _mm_shuffle_epi8(tlo0, c0h), rh0 = _mm_shuffle_epi8(thi0, c0h);
                __m128i rl1 = _mm_shuffle_epi8(tlo1, c1h), rh1 = _mm_shuffle_epi8(thi1, c1h);
                a2 = _mm256_add_epi32(a2, _mm256_cvtepi16_epi32(_mm_add_epi16(_mm_unpacklo_epi8(rl0, rh0), _mm_unpacklo_epi8(rl1, rh1))));
                a3 = _mm256_add_epi32(a3, _mm256_cvtepi16_epi32(_mm_add_epi16(_mm_unpackhi_epi8(rl0, rh0), _mm_unpackhi_epi8(rl1, rh1))));
            }
            for (int q = 0; q < NQUADS_G; q += 4) {
                __m128i sl0 = _mm_setzero_si128(), sl1 = _mm_setzero_si128();
                __m128i sh0 = _mm_setzero_si128(), sh1 = _mm_setzero_si128();
                for (int u = 0; u < 4; u++) {
                    __m128i tlo = _mm_load_si128((const __m128i *)(rlo + (q+u) * 16));
                    __m128i thi = _mm_load_si128((const __m128i *)(rhi + (q+u) * 16));
                    __m128i c = _mm_load_si128((const __m128i *)(pr + (q+u) * 16));
                    __m128i cl = _mm_and_si128(c, mask0f), ch = _mm_and_si128(_mm_srli_epi16(c, 4), mask0f);
                    __m128i ll = _mm_shuffle_epi8(tlo, cl), lh = _mm_shuffle_epi8(thi, cl);
                    sl0 = _mm_add_epi16(sl0, _mm_unpacklo_epi8(ll, lh)); sl1 = _mm_add_epi16(sl1, _mm_unpackhi_epi8(ll, lh));
                    __m128i hl = _mm_shuffle_epi8(tlo, ch), hh = _mm_shuffle_epi8(thi, ch);
                    sh0 = _mm_add_epi16(sh0, _mm_unpacklo_epi8(hl, hh)); sh1 = _mm_add_epi16(sh1, _mm_unpackhi_epi8(hl, hh));
                }
                a0 = _mm256_add_epi32(a0, _mm256_cvtepi16_epi32(sl0)); a1 = _mm256_add_epi32(a1, _mm256_cvtepi16_epi32(sl1));
                a2 = _mm256_add_epi32(a2, _mm256_cvtepi16_epi32(sh0)); a3 = _mm256_add_epi32(a3, _mm256_cvtepi16_epi32(sh1));
            }
            f0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(a0), _mm256_load_ps(ps + 0),  f0);
            f1 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(a1), _mm256_load_ps(ps + 8),  f1);
            f2 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(a2), _mm256_load_ps(ps + 16), f2);
            f3 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(a3), _mm256_load_ps(ps + 24), f3);
        }
        float *yo = y_fp32 + pn * PANEL;
        _mm256_storeu_ps(yo + 0,  _mm256_mul_ps(f0, vsx));
        _mm256_storeu_ps(yo + 8,  _mm256_mul_ps(f1, vsx));
        _mm256_storeu_ps(yo + 16, _mm256_mul_ps(f2, vsx));
        _mm256_storeu_ps(yo + 24, _mm256_mul_ps(f3, vsx));
    }
}

void zq_tmac_q3_gemv(const zq_tmac_q3_matrix *mat, const float *x_fp32, float *y_fp32, zq_tmac_q3_workspace *ws, int nthreads) {
    float sx = zq_tmac_q3_prepare_x(x_fp32, mat->K, ws);
    zq_tmac_q3_gemv_prepared(mat, ws, sx, y_fp32, nthreads);
}
