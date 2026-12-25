#ifndef ZQ_TMAC_Q3_H
#define ZQ_TMAC_Q3_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// ZQ-TMAC-Q3: 3.25-bpe Lloyd-Max Grp-64 FWHT + Zero-Multiply T-MAC AVX2 Library
// Constraints: M % 32 == 0, K % 64 == 0.
typedef struct {
    int M;
    int K;
    uint8_t *W_base;   // (M/32) * (K/64) * 32 * 16 bytes (2.00 bpe)
    uint8_t *W_res;    // (M/32) * (K/64) * 16 * 16 bytes (1.00 bpe)
    float   *W_scale;  // (M/32) * (K/64) * 32 floats (stored fp32 in RAM; 0.25 bpe if fp16 on disk)
    size_t   disk_bytes_fp16_scales;
} zq_tmac_q3_matrix;

typedef struct {
    int max_K;
    float   *x_rot;
    int16_t *x_q;
    uint8_t *blut_lo;
    uint8_t *blut_hi;
    uint8_t *rlut_lo;
    uint8_t *rlut_hi;
} zq_tmac_q3_workspace;

zq_tmac_q3_matrix* zq_tmac_q3_quantize(const float *W_fp32, int M, int K);
void zq_tmac_q3_free_matrix(zq_tmac_q3_matrix *mat);
zq_tmac_q3_workspace* zq_tmac_q3_alloc_workspace(int max_K);
void zq_tmac_q3_free_workspace(zq_tmac_q3_workspace *ws);
// Prepare x once (FWHT-64 + int16 quant + activation LUTs) so shared-input projections (Q/K/V or Gate/Up) reuse x!
float zq_tmac_q3_prepare_x(const float *x_fp32, int K, zq_tmac_q3_workspace *ws);
void zq_tmac_q3_gemv_prepared(const zq_tmac_q3_matrix *mat, const zq_tmac_q3_workspace *ws, float scale_x, float *y_fp32, int nthreads);
void zq_tmac_q3_gemv(const zq_tmac_q3_matrix *mat, const float *x_fp32, float *y_fp32, zq_tmac_q3_workspace *ws, int nthreads);

#ifdef __cplusplus
}
#endif
#endif
