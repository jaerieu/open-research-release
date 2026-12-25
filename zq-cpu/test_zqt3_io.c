#include "zq_tmac_q3.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// C1-S17: ZQT3 Binary Serialization Format (EXACT 3.250 bpe on disk with IEEE-754 fp16 scales + CRC32!)
// Header (24 bytes): magic[4]='ZQT3', version=1, M, K, grp=64, crc32_payload
// Payload: W_base (2.00 bpe) + W_res (1.00 bpe) + W_scale_fp16 (0.25 bpe)

static uint16_t fp32_to_fp16(float f) {
    // GCC binary16 cast with one rounding, including carry into the exponent.
    _Float16 h = (_Float16) f;
    uint16_t bits;
    memcpy(&bits, &h, sizeof bits);
    return bits;
}

static float fp16_to_fp32(uint16_t h) {
    uint32_t sign = ((uint32_t)(h & 0x8000U)) << 16;
    uint32_t exp  = (h >> 10) & 0x1FU;
    uint32_t mant = h & 0x03FFU;
    uint32_t x;
    if (exp == 0) {
        if (mant == 0) x = sign;
        else {
            exp = 127 - 14;
            while ((mant & 0x0400U) == 0) { mant <<= 1; exp--; }
            mant &= 0x03FFU;
            x = sign | (exp << 23) | (mant << 13);
        }
    } else if (exp == 31) {
        x = sign | 0x7F800000U | (mant << 13);
    } else {
        x = sign | ((exp - 15 + 127) << 23) | (mant << 13);
    }
    float f; memcpy(&f, &x, 4); return f;
}

static uint32_t crc32_update(uint32_t crc, const uint8_t *buf, size_t len) {
    crc = ~crc;
    for (size_t i = 0; i < len; i++) {
        crc ^= buf[i];
        for (int b = 0; b < 8; b++) crc = (crc >> 1) ^ (0xEDB88320U & (uint32_t)(-(int32_t)(crc & 1U)));
    }
    return ~crc;
}

typedef struct {
    char magic[4];
    uint32_t version;
    int32_t M;
    int32_t K;
    uint32_t grp;
    uint32_t crc32;
} zqt3_header;

int zq_tmac_q3_save(const zq_tmac_q3_matrix *mat, const char *path) {
    if (!mat || !path) return -1;
    size_t np = (size_t)(mat->M / 32), ng = (size_t)(mat->K / 64);
    size_t b_sz = np * ng * 32 * 16;
    size_t r_sz = np * ng * 16 * 16;
    size_t s_cnt = np * ng * 32;
    uint16_t *s16 = (uint16_t*)malloc(s_cnt * sizeof(uint16_t));
    for (size_t i = 0; i < s_cnt; i++) s16[i] = fp32_to_fp16(mat->W_scale[i]);
    uint32_t crc = 0;
    crc = crc32_update(crc, mat->W_base, b_sz);
    crc = crc32_update(crc, mat->W_res,  r_sz);
    crc = crc32_update(crc, (const uint8_t*)s16, s_cnt * 2);
    zqt3_header hdr = {{'Z','Q','T','3'}, 1, mat->M, mat->K, 64, crc};
    FILE *f = fopen(path, "wb");
    if (!f) { free(s16); return -2; }
    fwrite(&hdr, sizeof(hdr), 1, f);
    fwrite(mat->W_base, 1, b_sz, f);
    fwrite(mat->W_res,  1, r_sz, f);
    fwrite(s16, 2, s_cnt, f);
    fclose(f); free(s16);
    return 0;
}

zq_tmac_q3_matrix* zq_tmac_q3_load(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    zqt3_header hdr;
    if (fread(&hdr, sizeof(hdr), 1, f) != 1 || memcmp(hdr.magic, "ZQT3", 4) != 0 || hdr.version != 1 || hdr.grp != 64) { fclose(f); return NULL; }
    size_t np = (size_t)(hdr.M / 32), ng = (size_t)(hdr.K / 64);
    size_t b_sz = np * ng * 32 * 16, r_sz = np * ng * 16 * 16, s_cnt = np * ng * 32;
    zq_tmac_q3_matrix *mat = (zq_tmac_q3_matrix*)calloc(1, sizeof(zq_tmac_q3_matrix));
    mat->M = hdr.M; mat->K = hdr.K; mat->disk_bytes_fp16_scales = b_sz + r_sz + s_cnt * 2;
    mat->W_base  = (uint8_t*)aligned_alloc(64, (b_sz + 63) & ~(size_t)63);
    mat->W_res   = (uint8_t*)aligned_alloc(64, (r_sz + 63) & ~(size_t)63);
    mat->W_scale = (float*)aligned_alloc(64, (s_cnt * sizeof(float) + 63) & ~(size_t)63);
    uint16_t *s16 = (uint16_t*)malloc(s_cnt * sizeof(uint16_t));
    if (fread(mat->W_base, 1, b_sz, f) != b_sz || fread(mat->W_res, 1, r_sz, f) != r_sz || fread(s16, 2, s_cnt, f) != s_cnt) {
        fclose(f); free(s16); zq_tmac_q3_free_matrix(mat); return NULL;
    }
    fclose(f);
    uint32_t crc = 0;
    crc = crc32_update(crc, mat->W_base, b_sz);
    crc = crc32_update(crc, mat->W_res,  r_sz);
    crc = crc32_update(crc, (const uint8_t*)s16, s_cnt * 2);
    if (crc != hdr.crc32) { free(s16); zq_tmac_q3_free_matrix(mat); return NULL; }
    for (size_t i = 0; i < s_cnt; i++) mat->W_scale[i] = fp16_to_fp32(s16[i]);
    free(s16);
    return mat;
}

int main(void) {
    // Regression: previous bitwise OR rounded 1.9999f down to 1.0.
    if (fp32_to_fp16(1.9999f) != 0x4000 ||
        fp32_to_fp16(1.00048828125f) != 0x3c00 ||
        fp32_to_fp16(-1.9999f) != 0xc000) return 4;
    for (unsigned i = 0; i < 65536; ++i) {
        if ((i & 0x7c00) == 0x7c00) continue;
        if (fp32_to_fp16(fp16_to_fp32(i)) != i) return 5;
    }
    const int M = 1024, K = 1024;
    float *W = aligned_alloc(64, (size_t)M * K * sizeof(float));
    float *x = aligned_alloc(64, K * sizeof(float));
    float *y1 = aligned_alloc(64, M * sizeof(float));
    float *y2 = aligned_alloc(64, M * sizeof(float));
    uint32_t s = 20261221U;
    for (size_t i = 0; i < (size_t)M * K; i++) { s = s*1664525U+1013904223U; W[i] = ((float)(int)(s>>16)/32768.0f - 1.0f) * ((i%100==0)?10.0f:1.0f); }
    for (int i = 0; i < K; i++) { s = s*1664525U+1013904223U; x[i] = (float)(int)(s>>16)/32768.0f - 1.0f; }
    zq_tmac_q3_matrix *m1 = zq_tmac_q3_quantize(W, M, K);
    const char *fn = "test_1024x1024.zqt3";
    if (zq_tmac_q3_save(m1, fn) != 0) { fprintf(stderr, "save failed\n"); return 1; }
    zq_tmac_q3_matrix *m2 = zq_tmac_q3_load(fn);
    if (!m2) { fprintf(stderr, "load/crc failed\n"); return 2; }
    // Verify file size == 24 + 3.25 bpe EXACT!
    FILE *f = fopen(fn, "rb"); fseek(f, 0, SEEK_END); long fsz = ftell(f); fclose(f);
    long expected = 24L + (long)((size_t)M * K * 13 / 32);
    zq_tmac_q3_workspace *ws = zq_tmac_q3_alloc_workspace(K);
    zq_tmac_q3_gemv(m1, x, y1, ws, 4);
    zq_tmac_q3_gemv(m2, x, y2, ws, 4);
    double err2 = 0.0, dot = 0, n1 = 0, n2 = 0;
    for (int i = 0; i < M; i++) {
        double d = (double)y1[i] - (double)y2[i];
        err2 += d * d;
        dot += (double)y1[i]*y2[i]; n1 += (double)y1[i]*y1[i]; n2 += (double)y2[i]*y2[i];
    }
    double cos_reload = dot / sqrt(n1 * n2);
    double rel_l2 = sqrt(err2 / (n1 + 1e-18));
    // Negative test: flip 1 byte in file -> CRC32 MUST reject!
    FILE *fc = fopen(fn, "r+b"); fseek(fc, 100, SEEK_SET); int b = fgetc(fc); fseek(fc, 100, SEEK_SET); fputc(b ^ 0xFF, fc); fclose(fc);
    int corrupt_rejected = (zq_tmac_q3_load(fn) == NULL) ? 1 : 0;
    printf("{\"zqt3_serialization_test\": \"%s\", \"file_bytes\": %ld, \"expected_bytes\": %ld, \"exact_bpe_payload\": %.4f, \"fp16_reload_cos\": %.8f, \"rel_l2_diff\": %.6f, \"crc32_tamper_rejected\": %s}\n",
        (fsz == expected && cos_reload > 0.9999 && rel_l2 < 0.01 && corrupt_rejected) ? "PASS" : "FAIL",
        fsz, expected, (double)(fsz - 24) * 8.0 / ((double)M * K), cos_reload, rel_l2, corrupt_rejected ? "true" : "false");
    zq_tmac_q3_free_matrix(m1); zq_tmac_q3_free_matrix(m2); zq_tmac_q3_free_workspace(ws);
    free(W); free(x); free(y1); free(y2); remove(fn);
    return (fsz == expected && cos_reload > 0.9999 && rel_l2 < 0.01 && corrupt_rejected) ? 0 : 3;
}
