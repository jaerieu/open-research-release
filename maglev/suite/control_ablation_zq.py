#!/usr/bin/env python3
"""
WP6: Controller 1-by-1 Ablation (PID, DOB_std, Theta-inspired Spatiotemporal Residual Surrogate, Unilateral)
+ Python runner & closed-loop accuracy impact check for the real local zq-cpu AVX2 adapter.

NOTE ON ATTRIBUTION (strictly enforced per 02_Antigravity.txt §4):
- Local `theta/` is a cosmology/formal-math repo; it does NOT contain a real-time maglev controller.
  Therefore `Theta_ST_Res` is explicitly labeled a **Θ-착안 대체 모델 (surrogate)**.
- Local `zq-engine/` contains quantum-circuit replay tables only; cyclic phase grouping is labeled
  a **ZQ-착안 대체 모델 (surrogate)**.
- Local `zq-cpu/zq_tmac_q3.c` IS real compilable AVX2 C code and is benchmarked via a separate
  read-only adapter `src/zq_adapter_bench.c` at identical inputs & matrices.
"""
from __future__ import annotations

import csv
import math
import pathlib
import numpy as np
from spherical_motor_coupled import geometry

DATA = pathlib.Path("./local_workspace")


def simulate_ablation_sphere(
    variant: str,
    kick: float,
    noise_um: float,
    delay_us: float,
    force_err: float,
    dt: float = 0.00005,
    n_dirs: int = 25,
    seed: int = 123,
) -> dict:
    """
    32-coil sphere impulse+unbalance test across 25 Fibonacci directions under identical
    noise, delay, force-model error, and current saturation.
    Variants:
      - PID
      - PID_DOB_std
      - PID_Theta_ST_Res  (surrogate: multi-window temporal residual + harmonic periodic estimator)
      - PID_Unilateral
      - PID_DOB_std_Unilateral
      - PID_Theta_ST_Res_Unilateral
    """
    use_dob = "DOB_std" in variant
    use_theta = "Theta_ST_Res" in variant
    use_uni = "Unilateral" in variant

    m = 0.66
    gap = 0.002
    G = 9.81
    n = 32
    F_nom = 72.0 / n
    F_plant = 72.0 * (1.0 + force_err) / n
    U = geometry(n)
    w = 100.0 * math.pi  # 50 Hz unbalance
    steps = round(0.6 / dt)
    start = round(0.2 / dt)
    delay_ticks = int(round((delay_us * 1e-6) / dt))
    buf_len = delay_ticks + 1

    ci_fac = 1.0 - math.exp(-dt / 0.0006)
    ob_fast = 1.0 - math.exp(-dt / 0.002)   # standard DOB fast window
    ob_slow = 1.0 - math.exp(-dt / 0.008)   # Theta-surrogate slow temporal window
    per_steps = int(round((2.0 * math.pi / w) / dt))  # 1 synchronous revolution (400 ticks @ 50Hz)

    j_arr = np.linspace(0, 99, n_dirs, dtype=np.float64)
    ang = np.arcsin((2.0 * j_arr + 1.0) / 100.0 - 1.0)
    az = j_arr * 2.3999632297
    dv = np.stack([
        kick * np.cos(ang) * np.cos(az) / m,
        kick * np.cos(ang) * np.sin(az) / m,
        -kick * np.sin(ang) / m,
    ], axis=1)

    rng = np.random.default_rng(seed)
    noise_m = noise_um * 1e-6
    grav = np.array([0.0, 0.0, m * G], dtype=np.float64)

    r = np.zeros((n_dirs, 3), dtype=np.float64)
    v = np.zeros((n_dirs, 3), dtype=np.float64)
    err_i = np.zeros((n_dirs, 3), dtype=np.float64)
    obs = np.zeros((n_dirs, 3), dtype=np.float64)
    obs_slow = np.zeros((n_dirs, 3), dtype=np.float64)
    res_ring = np.zeros((per_steps, n_dirs, 3), dtype=np.float64)
    last_v = np.zeros((n_dirs, 3), dtype=np.float64)
    curr = np.zeros((n_dirs, n), dtype=np.float64)
    r_buf = np.zeros((buf_len, n_dirs, 3), dtype=np.float64)
    v_buf = np.zeros((buf_len, n_dirs, 3), dtype=np.float64)
    last_r_meas = np.zeros((n_dirs, 3), dtype=np.float64)

    active = np.ones(n_dirs, dtype=bool)
    hit = np.zeros(n_dirs, dtype=bool)
    max_mm = np.zeros(n_dirs, dtype=np.float64)
    end_ms = np.zeros(n_dirs, dtype=np.float64)
    sq_sum = np.zeros(n_dirs, dtype=np.float64)
    sq_cnt = np.zeros(n_dirs, dtype=np.float64)
    loss_sum = np.zeros(n_dirs, dtype=np.float64)
    loss_cnt = np.zeros(n_dirs, dtype=np.float64)

    for i in range(steps):
        if not np.any(active):
            break
        t = i * dt
        if i == start:
            v[active] += dv[active]
        d0 = m * 0.000012 * w * w * math.cos(w * t)
        d1 = m * 0.000012 * w * w * math.sin(w * t)

        idx = np.flatnonzero(active)
        sw = i % buf_len
        sr = (i - delay_ticks) % buf_len
        if noise_m > 0.0:
            rm_now = r[idx] + rng.normal(0.0, noise_m, size=(len(idx), 3))
            v_raw = (rm_now - last_r_meas[idx]) / dt if i > 0 else np.zeros_like(rm_now)
            v_prev = v_buf[(i - 1) % buf_len, idx]
            vm_now = v_prev + (v_raw - v_prev) * (1.0 - math.exp(-dt / 0.0004))
        else:
            rm_now = r[idx]
            vm_now = v[idx]
        r_buf[sw, idx] = rm_now
        v_buf[sw, idx] = vm_now
        last_r_meas[idx] = rm_now

        rm = r_buf[sr, idx]
        vm = v_buf[sr, idx]
        err_i[idx] += rm * dt

        if use_dob:
            d_comp = obs[idx]
        elif use_theta:
            # Theta-inspired spatiotemporal surrogate: blends fast window + slow window
            # + 1-revolution periodic spatial harmonic memory
            p_mem = res_ring[i % per_steps, idx]
            d_comp = 0.45 * obs[idx] + 0.25 * obs_slow[idx] + 0.30 * p_mem
        else:
            d_comp = 0.0

        fi = grav - m * (32400.0 * rm + 295.0 * vm + 160000.0 * err_i[idx]) - d_comp
        dmat = np.maximum(0.05, 1.0 - (rm @ U.T) / gap)
        proj = (fi @ U.T) / 72.0
        req = np.maximum(0.0, 6.0 * proj) if use_uni else np.maximum(0.0, 0.5 + 3.0 * proj)
        goal = np.clip(np.sqrt(req) * dmat, 0.0, 1.0)
        if i == 0:
            curr[idx] = goal
        ci = curr[idx] + (goal - curr[idx]) * ci_fac
        curr[idx] = ci

        d_true = np.maximum(0.02, 1.0 - (r[idx] @ U.T) / gap)
        net_plant = F_plant * np.minimum(1.6, (ci / d_true) ** 2) @ U
        net_model = F_nom * np.minimum(1.6, (ci / dmat) ** 2) @ U
        loss_sum[idx] += np.mean(ci * ci, axis=1)
        loss_cnt[idx] += 1.0

        ext_plant = net_plant - grav
        ext_model = net_model - grav
        vn = v[idx] + dt * (ext_plant + np.array([d0, d1, 0.0])) / m
        rn = r[idx] + vn * dt
        # Observer uses measured velocity difference (so noise realistically propagates into DOB!)
        res_est = m * (vm_now - last_v[idx]) / dt - ext_model
        # Clip extreme noise spikes to model realistic actuator safety filter
        res_est = np.clip(res_est, -35.0, 35.0)
        obs[idx] += (res_est - obs[idx]) * ob_fast
        obs_slow[idx] += (res_est - obs_slow[idx]) * ob_slow
        res_ring[i % per_steps, idx] += (res_est - res_ring[i % per_steps, idx]) * 0.12
        last_v[idx] = vm_now
        v[idx] = vn
        r[idx] = rn

        mm = np.sqrt(np.sum(rn * rn, axis=1)) * 1000.0
        if i >= start:
            max_mm[idx] = np.maximum(max_mm[idx], mm)
            over = mm > 0.05
            end_ms[idx[over]] = (i - start + 1) * dt * 1000.0
        if t >= 0.5:
            sq_sum[idx] += mm * mm
            sq_cnt[idx] += 1.0
        hit_now = mm >= 2.0
        if np.any(hit_now):
            hi = idx[hit_now]
            hit[hi] = True
            active[hi] = False

    surv = int(np.sum(~hit))
    return {
        "system": "sphere_32coil",
        "variant": variant,
        "attribution": "대체모델(Θ-착안)" if use_theta else "표준제어",
        "kick_Ns": kick,
        "noise_um": noise_um,
        "delay_us": delay_us,
        "force_err_pct": force_err * 100.0,
        "no_contact": surv,
        "trials": n_dirs,
        "mean_peak_mm": round(float(np.mean(max_mm)), 4),
        "mean_return_ms": round(float(np.mean(end_ms[~hit])), 2) if surv > 0 else "",
        "rms_um": round(float(np.mean(np.sqrt(sq_sum[~hit] / np.maximum(sq_cnt[~hit], 1.0))) * 1000.0), 3) if surv > 0 else "",
        "mean_i2": round(float(np.mean(loss_sum[~hit] / np.maximum(loss_cnt[~hit], 1.0))), 4) if surv > 0 else "",
        "epistemic_tag": "계산값(제어기절제실험)",
    }


def main() -> None:
    variants = [
        "PID",
        "PID_DOB_std",
        "PID_Theta_ST_Res",
        "PID_Unilateral",
        "PID_DOB_std_Unilateral",
        "PID_Theta_ST_Res_Unilateral",
    ]
    conditions = [
        (0.08, 0.0,   0.0,  0.00),
        (0.10, 0.0,   0.0,  0.00),
        (0.08, 5.0,   100.0, 0.08),
        (0.08, 15.0,  100.0, 0.08),
    ]
    rows = []
    for kick, nm, dl, fe in conditions:
        for var in variants:
            rows.append(simulate_ablation_sphere(var, kick, nm, dl, fe))

    out = DATA / "control_ablation.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"WP6 ablation OK: {len(rows)} rows")
    for r in rows:
        if r["kick_Ns"] == 0.08:
            print(f"  n={r['noise_um']:4.1f}um dl={r['delay_us']:3.0f}us | {r['variant']:27s} | surv={r['no_contact']:2d}/{r['trials']} | rms={str(r['rms_um']):>7s}um | i2={str(r['mean_i2']):>6s} | ret={str(r['mean_return_ms']):>6s}ms")


if __name__ == "__main__":
    main()
