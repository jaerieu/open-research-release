#include "zq_tmac_q3.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now_sec(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}
static uint64_t rs = 0x202612210332ULL;
static float grand(void) {
    rs ^= rs >> 12; rs ^= rs << 25; rs ^= rs >> 27;
    double u1 = (double)((rs * 0x2545F4914F6CDD1DULL) >> 11) * (1.0 / 9007199254740992.0);
    if (u1 < 1e-12) u1 = 1e-12;
    rs ^= rs >> 12; rs ^= rs << 25; rs ^= rs >> 27;
    double u2 = (double)((rs * 0x2545F4914F6CDD1DULL) >> 11) * (1.0 / 9007199254740992.0);
    return (float)(sqrt(-2.0 * log(u1)) * cos(6.283185307179586 * u2));
}
static void check_proj(const char *name, const float *W, const zq_tmac_q3_matrix *mat, int M, int K, zq_tmac_q3_workspace *ws, double *cos_o, double *sqnr_o) {
    float *x = aligned_alloc(64, (size_t)K * sizeof(float));
    float *yq = aligned_alloc(64, (size_t)M * sizeof(float));
    for (int k = 0; k < K; k++) x[k] = grand();
    zq_tmac_q3_gemv(mat, x, yq, ws, 4);
    double dot = 0, nr = 0, nq = 0, err = 0;
    for (int r = 0; r < M; r++) {
        const float *rw = W + (size_t)r * K;
        double ref = 0.0; for (int k = 0; k < K; k++) ref += (double)rw[k] * x[k];
        double q = yq[r]; dot += ref * q; nr += ref * ref; nq += q * q; err += (ref - q) * (ref - q);
    }
    *cos_o = dot / (sqrt(nr * nq) + 1e-18);
    *sqnr_o = 10.0 * log10((nr + 1e-18) / (err + 1e-18));
    (void)name; free(x); free(yq);
}
int main(void) {
    // Exact Llama-3-8B single Transformer layer (7 projections = 218,103,808 weights!)
    const int sh[7][2] = {{4096,4096},{1024,4096},{1024,4096},{4096,4096},{14336,4096},{14336,4096},{4096,14336}};
    zq_tmac_q3_matrix *mats[7];
    zq_tmac_q3_workspace *ws = zq_tmac_q3_alloc_workspace(14336);
    double q_cos=0, q_sqnr=0, d_cos=0, d_sqnr=0;
    size_t total_w = 0, total_disk_b = 0;
    double t_q0 = now_sec();
    for (int i = 0; i < 7; i++) {
        int m = sh[i][0], k = sh[i][1];
        total_w += (size_t)m * k;
        float *W = aligned_alloc(64, (size_t)m * k * sizeof(float));
        int inject = (i == 0 || i == 6);
        for (size_t j = 0; j < (size_t)m * k; j++) W[j] = grand() * ((inject && (j % 100 == 0)) ? 10.0f : 1.0f);
        mats[i] = zq_tmac_q3_quantize(W, m, k);
        total_disk_b += mats[i]->disk_bytes_fp16_scales;
        if (i == 0) check_proj("q_proj", W, mats[i], m, k, ws, &q_cos, &q_sqnr);
        if (i == 6) check_proj("down_proj", W, mats[i], m, k, ws, &d_cos, &d_sqnr);
        free(W);
    }
    double quant_sec = now_sec() - t_q0;
    float *x_h = aligned_alloc(64, 4096 * sizeof(float));
    float *x_m = aligned_alloc(64, 14336 * sizeof(float));
    float *y4k = aligned_alloc(64, 4096 * sizeof(float));
    float *y1k = aligned_alloc(64, 1024 * sizeof(float));
    float *y14 = aligned_alloc(64, 14336 * sizeof(float));
    for (int i = 0; i < 4096; i++) x_h[i] = grand();
    for (int i = 0; i < 14336; i++) x_m[i] = grand();
    // Warmup
    float sx = zq_tmac_q3_prepare_x(x_h, 4096, ws);
    zq_tmac_q3_gemv_prepared(mats[0], ws, sx, y4k, 4);
    printf("{\"model\": \"Llama-3-8B single Transformer layer (7 projections)\", \"layer_weights\": %zu, ", total_w);
    printf("\"layer_fp16_mb\": %.2f, \"layer_q3_3p25bpe_mb\": %.2f, \"full_32layer_gb_fp16\": %.2f, \"full_32layer_gb_q3\": %.2f, ",
        (double)total_w*2.0/1048576.0, (double)total_disk_b/1048576.0, (double)total_w*32.0*2.0/1073741824.0, (double)total_disk_b*32.0/1073741824.0);
    printf("\"quantize_7proj_sec\": %.2f, \"q_proj_10s\": {\"cos\": %.6f, \"sqnr_db\": %.2f}, \"down_proj_10s\": {\"cos\": %.6f, \"sqnr_db\": %.2f}, \"throughput\": [",
        quant_sec, q_cos, q_sqnr, d_cos, d_sqnr);
    int nts[4] = {1, 2, 4, 8};
    for (int ti = 0; ti < 4; ti++) {
        int nt = nts[ti]; const int ITERS = 10;
        double t0 = now_sec();
        for (int it = 0; it < ITERS; it++) {
            float sx1 = zq_tmac_q3_prepare_x(x_h, 4096, ws);
            zq_tmac_q3_gemv_prepared(mats[0], ws, sx1, y4k, nt);
            zq_tmac_q3_gemv_prepared(mats[1], ws, sx1, y1k, nt);
            zq_tmac_q3_gemv_prepared(mats[2], ws, sx1, y1k, nt);
            float sx2 = zq_tmac_q3_prepare_x(y4k, 4096, ws);
            zq_tmac_q3_gemv_prepared(mats[3], ws, sx2, y4k, nt);
            float sx3 = zq_tmac_q3_prepare_x(y4k, 4096, ws);
            zq_tmac_q3_gemv_prepared(mats[4], ws, sx3, y14, nt);
            zq_tmac_q3_gemv_prepared(mats[5], ws, sx3, y14, nt);
            float sx4 = zq_tmac_q3_prepare_x(x_m, 14336, ws);
            zq_tmac_q3_gemv_prepared(mats[6], ws, sx4, y4k, nt);
        }
        double ms = (now_sec() - t0) * 1000.0 / ITERS;
        double tok_s = 1000.0 / (ms * 32.0);
        double gws = ((double)total_w / 1e9) / (ms / 1000.0);
        printf("{\"threads\": %d, \"layer_ms\": %.3f, \"proj_32layer_tok_s\": %.2f, \"eff_gw_s\": %.2f}%s", nt, ms, tok_s, gws, ti < 3 ? "," : "");
    }
    printf("]}\n");
    for (int i = 0; i < 7; i++) zq_tmac_q3_free_matrix(mats[i]);
    zq_tmac_q3_free_workspace(ws); free(x_h); free(x_m); free(y4k); free(y1k); free(y14);
    return 0;
}
