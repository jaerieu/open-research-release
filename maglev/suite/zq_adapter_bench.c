// Read-only adapter benchmark comparing:
//   Track A: Real local zq-cpu (zq_tmac_q3.c) vs FP64_dense vs FP32_AVX2_dense
//            at identical control matrices & input vectors (M % 32 == 0, K % 64 == 0)
//   Track B: ZQ-inspired cyclic-symmetry orbit-reduced current allocator vs dense QP
//            & vectorized closed-form allocator at identical FP64 precision.
// Also exports quantized force-allocation error for closed-loop impact check.
#define _POSIX_C_SOURCE 200809L
#include "zq_tmac_q3.h"
#include <immintrin.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static uint64_t rng_state = 0x123456789ABCDEF0ULL;
static float rand_normal(void) {
    // Box-Muller deterministic LCG
    rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
    double u1 = ((rng_state >> 11) + 0.5) / (double)(1ULL << 53);
    rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
    double u2 = ((rng_state >> 11) + 0.5) / (double)(1ULL << 53);
    return (float)(sqrt(-2.0 * log(u1)) * cos(2.0 * 3.14159265358979323846 * u2));
}

static inline double now_us(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1e6 + (double)ts.tv_nsec * 1e-3;
}

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a, db = *(const double *)b;
    return (da > db) - (da < db);
}

static void fp64_gemv(const double *W, const double *x, double *y, int M, int K) {
    for (int i = 0; i < M; i++) {
        double s = 0.0;
        const double *row = W + (size_t)i * K;
        for (int j = 0; j < K; j++) s += row[j] * x[j];
        y[i] = s;
    }
}

static void fp32_avx2_gemv(const float *W, const float *x, float *y, int M, int K) {
    for (int i = 0; i < M; i++) {
        const float *row = W + (size_t)i * K;
        __m256 acc = _mm256_setzero_ps();
        int j = 0;
        for (; j + 7 < K; j += 8) {
            __m256 vw = _mm256_loadu_ps(row + j);
            __m256 vx = _mm256_loadu_ps(x + j);
            acc = _mm256_fmadd_ps(vw, vx, acc);
        }
        float tmp[8];
        _mm256_storeu_ps(tmp, acc);
        float s = tmp[0]+tmp[1]+tmp[2]+tmp[3]+tmp[4]+tmp[5]+tmp[6]+tmp[7];
        for (; j < K; j++) s += row[j] * x[j];
        y[i] = s;
    }
}

static void summarize_stats(
    FILE *fp, const char *mode, int M, int K,
    double *lat, int N, double rel_l2, double sqnr_db
) {
    double sum = 0.0;
    int miss50 = 0, miss25 = 0;
    for (int i = 0; i < N; i++) {
        sum += lat[i];
        if (lat[i] > 50.0) miss50++;
        if (lat[i] > 25.0) miss25++;
    }
    qsort(lat, (size_t)N, sizeof(double), cmp_double);
    double mean = sum / N;
    double p50 = lat[(int)(0.50 * (N - 1))];
    double p95 = lat[(int)(0.95 * (N - 1))];
    double p99 = lat[(int)(0.99 * (N - 1))];
    double mx  = lat[N - 1];
    fprintf(fp, "%s,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%d,%.6e,%.3f\n",
            mode, M, K, N, mean, p50, p95, p99, mx, miss50, miss25, rel_l2, sqnr_db);
}

static void compute_accuracy(const double *y_ref, const float *y_got, int M, double *rel_l2, double *sqnr_db) {
    double err2 = 0.0, ref2 = 0.0;
    for (int i = 0; i < M; i++) {
        double d = (double)y_got[i] - y_ref[i];
        err2 += d * d;
        ref2 += y_ref[i] * y_ref[i];
    }
    *rel_l2 = sqrt(err2 / (ref2 > 1e-30 ? ref2 : 1e-30));
    *sqnr_db = (err2 > 1e-30) ? (10.0 * log10(ref2 / err2)) : 99.0;
}

static void bench_track_a(const char *out_csv) {
    FILE *fp = fopen(out_csv, "w");
    if (!fp) { perror("fopen track A"); exit(1); }
    fprintf(fp, "method,M,K,trials,mean_us,p50_us,p95_us,p99_us,max_us,miss_50us,miss_25us,rel_l2_err,sqnr_db\n");

    const int sizes[][2] = {{32,64},{64,64},{128,128},{256,256},{512,512}};
    const int n_sizes = 5;
    const int N_TRIALS = 5000;
    double *lat = malloc(sizeof(double) * N_TRIALS);

    for (int s = 0; s < n_sizes; s++) {
        int M = sizes[s][0], K = sizes[s][1];
        float *Wf = malloc(sizeof(float) * (size_t)M * K);
        double *Wd = malloc(sizeof(double) * (size_t)M * K);
        float *xf = malloc(sizeof(float) * K);
        double *xd = malloc(sizeof(double) * K);
        double *yd = malloc(sizeof(double) * M);
        float *yf = malloc(sizeof(float) * M);
        float *yz = malloc(sizeof(float) * M);

        for (size_t i = 0; i < (size_t)M * K; i++) { Wf[i] = rand_normal() * 0.25f; Wd[i] = (double)Wf[i]; }
        for (int j = 0; j < K; j++) { xf[j] = rand_normal(); xd[j] = (double)xf[j]; }

        zq_tmac_q3_matrix *zq_mat = zq_tmac_q3_quantize(Wf, M, K);
        zq_tmac_q3_workspace *ws = zq_tmac_q3_alloc_workspace(K);

        // Warmup + accuracy
        fp64_gemv(Wd, xd, yd, M, K);
        fp32_avx2_gemv(Wf, xf, yf, M, K);
        zq_tmac_q3_gemv(zq_mat, xf, yz, ws, 1);

        double rel_f32, sqnr_f32, rel_zq, sqnr_zq;
        compute_accuracy(yd, yf, M, &rel_f32, &sqnr_f32);
        compute_accuracy(yd, yz, M, &rel_zq, &sqnr_zq);

        // 1. FP64 dense
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            fp64_gemv(Wd, xd, yd, M, K);
            lat[t] = now_us() - t0;
        }
        summarize_stats(fp, "FP64_dense", M, K, lat, N_TRIALS, 0.0, 99.0);

        // 2. FP32 AVX2 FMA dense
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            fp32_avx2_gemv(Wf, xf, yf, M, K);
            lat[t] = now_us() - t0;
        }
        summarize_stats(fp, "FP32_AVX2_dense", M, K, lat, N_TRIALS, rel_f32, sqnr_f32);

        // 3. Real ZQ_TMAC_Q3 full (prepare_x + gemv)
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            zq_tmac_q3_gemv(zq_mat, xf, yz, ws, 1);
            lat[t] = now_us() - t0;
        }
        summarize_stats(fp, "ZQ_TMAC_Q3_full", M, K, lat, N_TRIALS, rel_zq, sqnr_zq);

        // 4. Real ZQ_TMAC_Q3 prepared (amortized prepare_x)
        float sx = zq_tmac_q3_prepare_x(xf, K, ws);
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            zq_tmac_q3_gemv_prepared(zq_mat, ws, sx, yz, 1);
            lat[t] = now_us() - t0;
        }
        summarize_stats(fp, "ZQ_TMAC_Q3_prepared", M, K, lat, N_TRIALS, rel_zq, sqnr_zq);

        printf("TrackA (%dx%d): ZQ rel_L2=%.4f (SQNR=%.2f dB)\n", M, K, rel_zq, sqnr_zq);
        zq_tmac_q3_free_workspace(ws);
        zq_tmac_q3_free_matrix(zq_mat);
        free(Wf); free(Wd); free(xf); free(xd); free(yd); free(yf); free(yz);
    }
    free(lat);
    fclose(fp);
}

// Track B: ZQ-inspired cyclic-symmetry current allocator surrogate (FP64 identical precision)
static void bench_track_b(const char *out_csv) {
    FILE *fp = fopen(out_csv, "w");
    if (!fp) { perror("fopen track B"); exit(1); }
    fprintf(fp, "method,n_phases_coils,trials,mean_us,p95_us,p99_us,max_us,miss_50us,miss_25us,alloc_residual,copper_loss_i2\n");

    const int ns[] = {3, 5, 7, 12, 20, 32, 64};
    const int n_cnt = 7;
    const int N_TRIALS = 5000;
    double *lat = malloc(sizeof(double) * N_TRIALS);

    for (int s = 0; s < n_cnt; s++) {
        int N = ns[s];
        double *ux = malloc(sizeof(double) * N);
        double *uy = malloc(sizeof(double) * N);
        double *curr = malloc(sizeof(double) * N);
        double *g = malloc(sizeof(double) * N);
        for (int b = 0; b < N; b++) {
            double th = 2.0 * 3.14159265358979323846 * b / N;
            ux[b] = cos(th); uy[b] = sin(th);
        }
        double fx = 0.25, fy = -0.15;

        // 1. Dense iterative projected-gradient QP (15 iters)
        double resid_qp = 0.0, i2_qp = 0.0;
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            for (int b = 0; b < N; b++) curr[b] = 0.5;
            for (int it = 0; it < 15; it++) {
                double sx = 0.0, sy = 0.0;
                for (int b = 0; b < N; b++) { sx += ux[b] * curr[b]; sy += uy[b] * curr[b]; }
                double ex = sx - fx * N * 0.5, ey = sy - fy * N * 0.5;
                for (int b = 0; b < N; b++) {
                    g[b] = curr[b] - 0.08 * (ux[b] * ex + uy[b] * ey + 0.05 * curr[b]);
                    curr[b] = g[b] < 0.0 ? 0.0 : (g[b] > 1.0 ? 1.0 : g[b]);
                }
            }
            lat[t] = now_us() - t0;
        }
        double sx = 0.0, sy = 0.0, i2 = 0.0;
        for (int b = 0; b < N; b++) { sx += ux[b]*curr[b]; sy += uy[b]*curr[b]; i2 += curr[b]*curr[b]/N; }
        resid_qp = hypot(sx - fx*N*0.5, sy - fy*N*0.5); i2_qp = i2;
        qsort(lat, N_TRIALS, sizeof(double), cmp_double);
        double sum = 0; int m50=0, m25=0;
        for (int t=0;t<N_TRIALS;t++){sum+=lat[t]; if(lat[t]>50)m50++; if(lat[t]>25)m25++;}
        fprintf(fp, "dense_proj_QP,%d,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%.3e,%.4f\n",
                N, N_TRIALS, sum/N_TRIALS, lat[(int)(0.95*(N_TRIALS-1))], lat[(int)(0.99*(N_TRIALS-1))], lat[N_TRIALS-1], m50, m25, resid_qp, i2_qp);

        // 2. Standard closed-form symmetric allocator
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            for (int b = 0; b < N; b++) {
                double proj = ux[b] * fx + uy[b] * fy;
                double v = 0.5 + proj;
                curr[b] = v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v);
            }
            lat[t] = now_us() - t0;
        }
        sx=sy=i2=0;
        for (int b=0;b<N;b++){sx+=ux[b]*curr[b];sy+=uy[b]*curr[b];i2+=curr[b]*curr[b]/N;}
        qsort(lat, N_TRIALS, sizeof(double), cmp_double);
        sum=0; m50=m25=0;
        for (int t=0;t<N_TRIALS;t++){sum+=lat[t]; if(lat[t]>50)m50++; if(lat[t]>25)m25++;}
        fprintf(fp, "closed_form_full,%d,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%.3e,%.4f\n",
                N, N_TRIALS, sum/N_TRIALS, lat[(int)(0.95*(N_TRIALS-1))], lat[(int)(0.99*(N_TRIALS-1))], lat[N_TRIALS-1], m50, m25, hypot(sx-fx*N*0.5, sy-fy*N*0.5), i2);

        // 3. ZQ-inspired cyclic-symmetry orbit-reduced allocator (exact antipodal pair reuse for even N)
        int half = (N % 2 == 0) ? (N / 2) : N;
        for (int t = 0; t < N_TRIALS; t++) {
            double t0 = now_us();
            if (N % 2 == 0) {
                for (int b = 0; b < half; b++) {
                    double proj = ux[b] * fx + uy[b] * fy;
                    double vp = 0.5 + proj;
                    double vm = 0.5 - proj;
                    curr[b] = vp < 0.0 ? 0.0 : (vp > 1.0 ? 1.0 : vp);
                    curr[b + half] = vm < 0.0 ? 0.0 : (vm > 1.0 ? 1.0 : vm);
                }
            } else {
                for (int b = 0; b < N; b++) {
                    double proj = ux[b] * fx + uy[b] * fy;
                    double v = 0.5 + proj;
                    curr[b] = v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v);
                }
            }
            lat[t] = now_us() - t0;
        }
        sx=sy=i2=0;
        for (int b=0;b<N;b++){sx+=ux[b]*curr[b];sy+=uy[b]*curr[b];i2+=curr[b]*curr[b]/N;}
        qsort(lat, N_TRIALS, sizeof(double), cmp_double);
        sum=0; m50=m25=0;
        for (int t=0;t<N_TRIALS;t++){sum+=lat[t]; if(lat[t]>50)m50++; if(lat[t]>25)m25++;}
        fprintf(fp, "cyclic_orbit_surrogate,%d,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%.3e,%.4f\n",
                N, N_TRIALS, sum/N_TRIALS, lat[(int)(0.95*(N_TRIALS-1))], lat[(int)(0.99*(N_TRIALS-1))], lat[N_TRIALS-1], m50, m25, hypot(sx-fx*N*0.5, sy-fy*N*0.5), i2);

        free(ux); free(uy); free(curr); free(g);
    }
    free(lat);
    fclose(fp);
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s <track_a.csv> <track_b.csv>\n", argv[0]);
        return 1;
    }
    bench_track_a(argv[1]);
    bench_track_b(argv[2]);
    printf("ZQ adapter benchmark complete.\n");
    return 0;
}
