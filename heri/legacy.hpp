// Extracted HERI synthetic arithmetic kernels, retaining legacy scaling for comparison.
// See README.md for provenance, scope and issues.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

// Network dimensions: Input (64 timesteps x 3 channels) -> Conv1D(16 filters, k=5) -> ReLU -> GlobalAvgPool -> Dense(16->32) -> ReLU -> Dense(32->4)
static constexpr int T_IN = 64;
static constexpr int C_IN = 3;
static constexpr int K_SZ = 5;
static constexpr int T_OUT = T_IN - K_SZ + 1; // 60
static constexpr int F1 = 16;
static constexpr int H1 = 32;
static constexpr int N_CLS = 4;

struct ModelFP32 {
    float conv_w[F1][C_IN][K_SZ];
    float conv_b[F1];
    float fc1_w[H1][F1];
    float fc1_b[H1];
    float fc2_w[N_CLS][H1];
    float fc2_b[N_CLS];
};

struct ModelINT8 {
    int8_t conv_w[F1][C_IN][K_SZ];
    int32_t conv_b[F1];
    float conv_scale;
    int8_t fc1_w[H1][F1];
    int32_t fc1_b[H1];
    float fc1_scale;
    int8_t fc2_w[N_CLS][H1];
    int32_t fc2_b[N_CLS];
    float fc2_scale;
};

static uint32_t rng_state = 0xC0FFEE42u;
static inline float rand_f() {
    rng_state = rng_state * 1664525u + 1013904223u;
    return ((float)(rng_state >> 8) / (float)0x01000000u) * 2.0f - 1.0f;
}

static void init_models(ModelFP32& mf, ModelINT8& mq) {
    float max_c = 0.0f, max_f1 = 0.0f, max_f2 = 0.0f;
    for (int f = 0; f < F1; ++f) {
        mf.conv_b[f] = rand_f() * 0.1f;
        for (int c = 0; c < C_IN; ++c)
            for (int k = 0; k < K_SZ; ++k) {
                float w = rand_f() * 0.4f;
                mf.conv_w[f][c][k] = w;
                max_c = std::max(max_c, std::fabs(w));
            }
    }
    for (int h = 0; h < H1; ++h) {
        mf.fc1_b[h] = rand_f() * 0.1f;
        for (int f = 0; f < F1; ++f) {
            float w = rand_f() * 0.4f;
            mf.fc1_w[h][f] = w;
            max_f1 = std::max(max_f1, std::fabs(w));
        }
    }
    for (int o = 0; o < N_CLS; ++o) {
        mf.fc2_b[o] = rand_f() * 0.05f;
        for (int h = 0; h < H1; ++h) {
            float w = rand_f() * 0.4f;
            mf.fc2_w[o][h] = w;
            max_f2 = std::max(max_f2, std::fabs(w));
        }
    }
    mq.conv_scale = max_c / 127.0f;
    mq.fc1_scale = max_f1 / 127.0f;
    mq.fc2_scale = max_f2 / 127.0f;
    const float in_scale = 1.0f / 32.0f;
    for (int f = 0; f < F1; ++f) {
        mq.conv_b[f] = (int32_t)std::lround(mf.conv_b[f] / (mq.conv_scale * in_scale));
        for (int c = 0; c < C_IN; ++c)
            for (int k = 0; k < K_SZ; ++k)
                mq.conv_w[f][c][k] = (int8_t)std::lround(mf.conv_w[f][c][k] / mq.conv_scale);
    }
    for (int h = 0; h < H1; ++h) {
        mq.fc1_b[h] = (int32_t)std::lround(mf.fc1_b[h] / (mq.fc1_scale * in_scale));
        for (int f = 0; f < F1; ++f)
            mq.fc1_w[h][f] = (int8_t)std::lround(mf.fc1_w[h][f] / mq.fc1_scale);
    }
    for (int o = 0; o < N_CLS; ++o) {
        mq.fc2_b[o] = (int32_t)std::lround(mf.fc2_b[o] / (mq.fc2_scale * in_scale));
        for (int h = 0; h < H1; ++h)
            mq.fc2_w[o][h] = (int8_t)std::lround(mf.fc2_w[o][h] / mq.fc2_scale);
    }
}

static int infer_fp32(const ModelFP32& m, const float in[T_IN][C_IN], float out[N_CLS]) {
    float pool[F1] = {0};
    for (int f = 0; f < F1; ++f) {
        float sum = 0.0f;
        for (int t = 0; t < T_OUT; ++t) {
            float acc = m.conv_b[f];
            for (int c = 0; c < C_IN; ++c)
                for (int k = 0; k < K_SZ; ++k)
                    acc += in[t + k][c] * m.conv_w[f][c][k];
            if (acc > 0.0f) sum += acc;
        }
        pool[f] = sum / (float)T_OUT;
    }
    float h1[H1];
    for (int h = 0; h < H1; ++h) {
        float acc = m.fc1_b[h];
        for (int f = 0; f < F1; ++f) acc += pool[f] * m.fc1_w[h][f];
        h1[h] = acc > 0.0f ? acc : 0.0f;
    }
    int best = 0;
    for (int o = 0; o < N_CLS; ++o) {
        float acc = m.fc2_b[o];
        for (int h = 0; h < H1; ++h) acc += h1[h] * m.fc2_w[o][h];
        out[o] = acc;
        if (acc > out[best]) best = o;
    }
    return best;
}

static int infer_int8(const ModelINT8& m, const int8_t in[T_IN][C_IN], int32_t out[N_CLS]) {
    int32_t pool[F1] = {0};
    for (int f = 0; f < F1; ++f) {
        int32_t sum = 0;
        for (int t = 0; t < T_OUT; ++t) {
            int32_t acc = m.conv_b[f];
            for (int c = 0; c < C_IN; ++c)
                for (int k = 0; k < K_SZ; ++k)
                    acc += (int32_t)in[t + k][c] * (int32_t)m.conv_w[f][c][k];
            if (acc > 0) sum += acc;
        }
        pool[f] = sum / (T_OUT * 127);
    }
    int32_t h1[H1];
    for (int h = 0; h < H1; ++h) {
        int32_t acc = m.fc1_b[h];
        for (int f = 0; f < F1; ++f) acc += pool[f] * (int32_t)m.fc1_w[h][f];
        h1[h] = acc > 0 ? (acc >> 7) : 0;
    }
    int best = 0;
    for (int o = 0; o < N_CLS; ++o) {
        int32_t acc = m.fc2_b[o];
        for (int h = 0; h < H1; ++h) acc += h1[h] * (int32_t)m.fc2_w[o][h];
        out[o] = acc;
        if (acc > out[best]) best = o;
    }
    return best;
}

