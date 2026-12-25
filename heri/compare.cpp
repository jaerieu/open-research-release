// Synthetic quantization audit. No sensors, files, or network calls.
#include "legacy.hpp"
#include <cstdio>


static int calibrated(const ModelINT8& m, const int8_t input[T_IN][C_IN],
                      int32_t output[N_CLS], int precision=1) {
    // Input unit is 1/32. Hidden layers use 1/(32*precision).
    // INT8 weights and input, INT32 accumulators, floating rescaling.
    int32_t pooled[F1]{}, hidden[H1]{};
    for (int f=0; f<F1; ++f) {
        int32_t sum = 0;
        for (int t=0; t<T_OUT; ++t) {
            int32_t z = m.conv_b[f];
            for (int c=0; c<C_IN; ++c)
                for (int k=0; k<K_SZ; ++k)
                    z += int32_t(input[t+k][c]) * m.conv_w[f][c][k];
            sum += std::max(0, z);
        }
        pooled[f] = std::lround(double(sum) * m.conv_scale * precision / T_OUT);
    }
    for (int h=0; h<H1; ++h) {
        int32_t z = m.fc1_b[h] * precision;
        for (int f=0; f<F1; ++f) z += pooled[f] * m.fc1_w[h][f];
        hidden[h] = std::lround(double(std::max(0,z)) * m.fc1_scale);
    }
    for (int o=0; o<N_CLS; ++o) {
        output[o] = m.fc2_b[o] * precision;
        for (int h=0; h<H1; ++h) output[o] += hidden[h] * m.fc2_w[o][h];
    }
    return int(std::max_element(output,output+N_CLS)-output);
}

static bool known_answer() {
    // An exactly representable one-channel path. Only output 2 is nonzero.
    ModelINT8 m{};
    m.conv_scale=0.25f;
    m.fc1_scale=0.125f;
    m.fc2_scale=0.5f;
    m.conv_w[0][0][0]=4;
    m.fc1_w[0][0]=8;
    m.fc2_w[2][0]=2;
    int8_t x[T_IN][C_IN]{};
    for (auto& row:x) row[0]=32;
    int32_t y[N_CLS]{};
    if (calibrated(m,x,y)!=2 || y[2]!=64 || y[0] || y[1] || y[3]) return false;
    if (calibrated(m,x,y,32)!=2 || y[2]!=2048) return false;
    if (infer_int8(m,x,y)==2 || y[2]!=0) return false;
    for (auto& row:x) row[0]=-32;
    return calibrated(m,x,y)==0 && y[2]==0;
}

int main() {
    if (!known_answer()) return 2;
    ModelFP32 fp{};
    ModelINT8 iq{};
    init_models(fp,iq);
    constexpr int n=2048;
    double legacy_mae=0, candidate_mae=0, precise_mae=0;
    int legacy_agree=0, candidate_agree=0, precise_agree=0;
    int histogram[N_CLS]{};
    for (int s=0; s<n; ++s) {
        float x[T_IN][C_IN];
        int8_t q[T_IN][C_IN];
        for (int t=0; t<T_IN; ++t) {
            for (int c=0; c<C_IN; ++c) {
                // Exactly representable inputs isolate layer arithmetic.
                q[t][c] = int8_t(std::lround(32*rand_f()));
                x[t][c] = q[t][c]/32.0f;
            }
        }
        float f[N_CLS];
        int32_t old[N_CLS], revised[N_CLS], precise[N_CLS];
        int label=infer_fp32(fp,x,f);
        ++histogram[label];
        legacy_agree += (label==infer_int8(iq,q,old));
        candidate_agree += (label==calibrated(iq,q,revised));
        precise_agree += (label==calibrated(iq,q,precise,32));
        for (int i=0;i<N_CLS;++i) {
            legacy_mae += std::abs(double(f[i])-double(old[i])*iq.fc2_scale/32);
            precise_mae += std::abs(double(f[i])-double(precise[i])*iq.fc2_scale/1024);
            candidate_mae += std::abs(double(f[i])-double(revised[i])*iq.fc2_scale/32);
        }
    }
    legacy_mae/=n*N_CLS;
    precise_mae/=n*N_CLS;
    candidate_mae/=n*N_CLS;
    std::printf("{\n  \"precise_matches\": %d, \"precise_mae\": %.10f,", precise_agree, precise_mae);
    std::printf("\n  \"known_answer\": true, \"n\": %d, \"argmax_fp32\": [%d,%d,%d,%d],\n"
                "  \"original_matches\": %d, \"candidate_matches\": %d,\n"
                "  \"original_mae\": %.10f, \"candidate_mae\": %.10f,\n"
                "  \"conv_scale\": %.10f, \"fc1_scale\": %.10f, \"fc2_scale\": %.10f\n}\n",
                n,histogram[0],histogram[1],histogram[2],histogram[3],
                legacy_agree,candidate_agree,legacy_mae,candidate_mae,
                iq.conv_scale,iq.fc1_scale,iq.fc2_scale);
    return precise_mae < candidate_mae && candidate_mae < legacy_mae && precise_agree > legacy_agree ? 0 : 1;
}
