/*
 * DRAFT / UNCOMPILED ON X86_64 HOST — Portable ARM64 NEON + SDOT kernel draft for GGML_TYPE_Q3_ZQ
 * Target file in upstream llama.cpp: ggml/src/ggml-cpu/arch/arm/quants.c
 * Requires ARMv8.2-A (__ARM_NEON && __ARM_FEATURE_DOTPROD) compile & 3-way parity test on Apple Silicon / ARM64.
 *
 * Design parity with verified x86_64 AVX2 kernel (ggml/src/ggml-cpu/arch/x86/quants.c):
 *   - block_q3_zq layout: hmask[32], qs[64], int8_t scales[16], ggml_half d (114 B / 256 weights)
 *   - ZERO 6-bit scale unpacking: scales[0..15] loaded directly via vld1q_s8
 *   - Combines c = lo2 | hi4 (c in [0..7]) before vdotq_s32, subtracting -4 * sum_g(scales[g] * bsums[g])
 */
#if defined(__ARM_NEON) && defined(__ARM_FEATURE_DOTPROD)
#include <arm_neon.h>

void ggml_vec_dot_q3_zq_q8_K_neon_draft(int n, float * GGML_RESTRICT s, size_t bs,
                                        const void * GGML_RESTRICT vx, size_t bx,
                                        const void * GGML_RESTRICT vy, size_t by, int nrc) {
    assert(n % QK_K == 0);
    assert(nrc == 1);
    GGML_UNUSED(bs); GGML_UNUSED(bx); GGML_UNUSED(by); GGML_UNUSED(nrc);

    const uint32_t nb = n / QK_K;
    const block_q3_zq * GGML_RESTRICT x = (const block_q3_zq *) vx;
    const block_q8_K  * GGML_RESTRICT y = (const block_q8_K  *) vy;

    const uint8x16_t m3 = vdupq_n_u8(0x03);
    const uint8x16_t m4 = vdupq_n_u8(0x04);
    float sumf = 0.0f;

    for (uint32_t i = 0; i < nb; ++i) {
        const float d = y[i].d * GGML_CPU_FP16_TO_FP32(x[i].d);
        const uint8_t * GGML_RESTRICT q3 = x[i].qs;
        const uint8_t * GGML_RESTRICT hm = x[i].hmask;
        const int8_t  * GGML_RESTRICT q8 = y[i].qs;

        // Direct int8 scale load (1 instruction, zero 6-bit bit-unpacking)
        const int8x16_t sc8 = vld1q_s8(x[i].scales);
        const int16x8_t sc_lo = vmovl_s8(vget_low_s8(sc8));
        const int16x8_t sc_hi = vmovl_s8(vget_high_s8(sc8));

        // 1-to-1 Q8_K bsums bias correction: -4 * sum_{g=0..15} scales[g] * bsums[g]
        const int16x8_t bs_lo = vld1q_s16(y[i].bsums);
        const int16x8_t bs_hi = vld1q_s16(y[i].bsums + 8);
        int32x4_t bsum_acc = vmull_s16(vget_low_s16(sc_lo), vget_low_s16(bs_lo));
        bsum_acc = vmlal_s16(bsum_acc, vget_high_s16(sc_lo), vget_high_s16(bs_lo));
        bsum_acc = vmlal_s16(bsum_acc, vget_low_s16(sc_hi), vget_low_s16(bs_hi));
        bsum_acc = vmlal_s16(bsum_acc, vget_high_s16(sc_hi), vget_high_s16(bs_hi));
        int32_t sum_bias = -4 * vaddvq_s32(bsum_acc);

        int8_t sc_arr[16];
        vst1q_s8(sc_arr, sc8);
        int32_t sum_pos = 0;
        uint8_t hmask_bit = 1;
        int is = 0;

        for (int n128 = 0; n128 < 2; ++n128) {
            const uint8x16_t ql0 = vld1q_u8(q3 + 0);
            const uint8x16_t ql1 = vld1q_u8(q3 + 16);
            const uint8x16_t hm0 = vld1q_u8(hm + 0);
            const uint8x16_t hm1 = vld1q_u8(hm + 16);
            for (int shift = 0; shift < 8; shift += 2) {
                const uint8x16_t mb = vdupq_n_u8(hmask_bit);
                const uint8x16_t lo0 = vandq_u8(vshrq_n_u8(ql0, shift), m3);
                const uint8x16_t lo1 = vandq_u8(vshrq_n_u8(ql1, shift), m3);
                const uint8x16_t hi0 = vandq_u8(vtstq_u8(hm0, mb), m4);
                const uint8x16_t hi1 = vandq_u8(vtstq_u8(hm1, mb), m4);
                // c in [0..7] fits in signed int8 -> direct SDOT (vdotq_s32)!
                const int8x16_t c0 = vreinterpretq_s8_u8(vorrq_u8(lo0, hi0));
                const int8x16_t c1 = vreinterpretq_s8_u8(vorrq_u8(lo1, hi1));
                const int32x4_t p0 = vdotq_s32(vdupq_n_s32(0), c0, vld1q_s8(q8 + 0));
                const int32x4_t p1 = vdotq_s32(vdupq_n_s32(0), c1, vld1q_s8(q8 + 16));
                sum_pos += (int32_t) sc_arr[is + 0] * vaddvq_s32(p0);
                sum_pos += (int32_t) sc_arr[is + 1] * vaddvq_s32(p1);
                q8 += 32; is += 2; hmask_bit <<= 1;
            }
            q3 += 32;
        }
        sumf += d * (float) (sum_pos + sum_bias);
    }
    *s = sumf;
}
#endif
