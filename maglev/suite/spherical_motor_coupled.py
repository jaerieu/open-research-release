#!/usr/bin/env python3
"""
WP3: Contactless Maglev Spherical Motor Sensitivity Audit & Coupled 6-DOF Study
Core Research Target 2 from 01_Design.md & 03_Baseline.md.

Sub-study 3A — Falsification & Robustness Audit of sphere.cjs (3-DOF translation):
  1. Eccentricity phase sweep (0..315 deg, 8 phases) across 6/12/20/32 coils
  2. Random SO(3) coil-frame rotations (5 deterministic seeds)
  3. Sensor noise (0, 2, 5, 10, 15 um), latency (0, 1, 2, 4 ticks @ 20 kHz),
     and force-model calibration error (0%, +10%, -10%)
  4. Force/copper normalization: baseline (sum F0 = 72 N) vs equal-copper/power
     scaling (F_coil ~ 1/sqrt(N) -> sum F0 ~ sqrt(N), vs constant bias power)

Sub-study 3B — Coupled 6-DOF Spherical Induction Rotor:
  - 3 orthogonal passive shorted loops (RL ODEs, induced currents NOT control inputs)
  - vs Homogeneous isotropic thin conductive spherical shell (Cu, Al)
  - Translation-rotation cross-coupling via radial flux gradient & eddy-current force
"""
from __future__ import annotations

import csv
import math
import pathlib
import time
import numpy as np

DATA = pathlib.Path("./local_workspace")


def geometry(n: int) -> np.ndarray:
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    vec = []

    def add(x: float, y: float, z: float) -> None:
        r = math.sqrt(x * x + y * y + z * z)
        vec.append([x / r, y / r, z / r])

    def cyclic(a: float, b: float, c: float) -> None:
        add(a, b, c)
        add(c, a, b)
        add(b, c, a)

    for i in (1, -1):
        if n == 6:
            cyclic(0.0, 0.0, float(i))
        for j in (1, -1):
            if n in (12, 32):
                cyclic(0.0, float(i), float(j) * phi)
            if n in (20, 32):
                cyclic(0.0, float(i) * phi, float(j) / phi)
                for k in (1, -1):
                    add(float(i), float(j), float(k))
    return np.array(vec, dtype=np.float64)


def random_rotation_matrix(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    A = rng.standard_normal((3, 3))
    Q, R = np.linalg.qr(A)
    if np.linalg.det(Q) < 0:
        Q[:, 0] = -Q[:, 0]
    return Q


def simulate_batch_perturbed(
    n: int,
    kind: int,
    kick: float,
    angles_deg: np.ndarray,
    azs_rad: np.ndarray,
    dt: float = 0.00005,
    ecc_phase_rad: float = 0.0,
    U_override: np.ndarray | None = None,
    noise_um: float = 0.0,
    delay_ticks: int = 0,
    force_model_err: float = 0.0,
    f_total_override: float = 72.0,
    seed: int = 42,
    t_end: float = 0.6,
) -> dict:
    """Vectorized 3-DOF sphere levitation with realistic perturbations."""
    B = len(angles_deg)
    m = 0.66
    gap = 0.002
    G = 9.81
    F_tot_plant = f_total_override * (1.0 + force_model_err)
    F_coil_plant = F_tot_plant / n
    U = geometry(n) if U_override is None else U_override
    w = 100.0 * math.pi
    steps = round(t_end / dt)
    start = round(0.2 / dt)
    ci_fac = 1.0 - math.exp(-dt / 0.0006)
    ob_fac = 1.0 - math.exp(-dt / 0.002)

    rng = np.random.default_rng(seed)
    noise_m = noise_um * 1e-6

    r = np.zeros((B, 3), dtype=np.float64)
    v = np.zeros((B, 3), dtype=np.float64)
    err = np.zeros((B, 3), dtype=np.float64)
    obs = np.zeros((B, 3), dtype=np.float64)
    last_v = np.zeros((B, 3), dtype=np.float64)
    curr = np.zeros((B, n), dtype=np.float64)
    active = np.ones(B, dtype=bool)
    hit = np.zeros(B, dtype=bool)
    max_mm = np.zeros(B, dtype=np.float64)
    sq_sum = np.zeros(B, dtype=np.float64)
    sq_cnt = np.zeros(B, dtype=np.float64)
    loss_sum = np.zeros(B, dtype=np.float64)
    loss_cnt = np.zeros(B, dtype=np.float64)

    buf_len = delay_ticks + 1
    r_buf = np.zeros((buf_len, B, 3), dtype=np.float64)
    v_buf = np.zeros((buf_len, B, 3), dtype=np.float64)

    a_rad = angles_deg * (math.pi / 180.0)
    dv = np.stack([
        kick * np.cos(a_rad) * np.cos(azs_rad) / m,
        kick * np.cos(a_rad) * np.sin(azs_rad) / m,
        -kick * np.sin(a_rad) / m,
    ], axis=1)
    grav = np.array([0.0, 0.0, m * G], dtype=np.float64)
    last_r_meas = np.zeros((B, 3), dtype=np.float64)

    for i in range(steps):
        if not np.any(active):
            break
        t = i * dt
        if i == start:
            v[active] += dv[active]
        d0 = m * 0.000012 * w * w * math.cos(w * t + ecc_phase_rad)
        d1 = m * 0.000012 * w * w * math.sin(w * t + ecc_phase_rad)

        idx = np.flatnonzero(active)
        # Update delay ring buffer
        slot_w = i % buf_len
        slot_r = (i - delay_ticks) % buf_len
        if noise_m > 0.0:
            r_buf[slot_w, idx] = r[idx] + rng.normal(0.0, noise_m, size=(len(idx), 3))
        else:
            r_buf[slot_w, idx] = r[idx]
        # Realistic velocity derived from position diff or noisy direct measurement
        if noise_m > 0.0 and i > 0:
            v_est = (r_buf[slot_w, idx] - last_r_meas[idx]) / dt
            # Simple 1st-order low-pass filter on velocity (1 kHz cutoff) to prevent blowup
            v_buf[slot_w, idx] = v_buf[(i - 1) % buf_len, idx] + (v_est - v_buf[(i - 1) % buf_len, idx]) * (1.0 - math.exp(-dt / 0.0003))
        else:
            v_buf[slot_w, idx] = v[idx]
        last_r_meas[idx] = r_buf[slot_w, idx]

        rm = r_buf[slot_r, idx]
        vm = v_buf[slot_r, idx]
        ei = err[idx] + rm * dt
        err[idx] = ei
        fi = grav - m * (32400.0 * rm + 295.0 * vm + 160000.0 * ei) - (obs[idx] if kind else 0.0)

        dmat = np.maximum(0.05, 1.0 - (rm @ U.T) / gap)
        proj = (fi @ U.T) / 72.0  # Controller assumes nominal 72 N model!
        if kind == 2:
            req = np.maximum(0.0, 6.0 * proj)
        else:
            req = np.maximum(0.0, 0.5 + 3.0 * proj)
        goal = np.clip(np.sqrt(req) * dmat, 0.0, 1.0)
        if i == 0:
            curr[idx] = goal
        ci = curr[idx] + (goal - curr[idx]) * ci_fac
        curr[idx] = ci

        # Plant applies true airgap & true coil force (possibly with calibration error)
        d_true = np.maximum(0.02, 1.0 - (r[idx] @ U.T) / gap)
        ratio = ci / d_true
        force = F_coil_plant * np.minimum(1.6, ratio * ratio)
        net = force @ U

        heat = np.mean(ci * ci, axis=1)
        loss_sum[idx] += heat
        loss_cnt[idx] += 1.0

        external = net - grav
        # Model-based expected external force uses nominal 72/n
        net_model = (72.0 / n) * np.minimum(1.6, (ci / dmat) ** 2) @ U
        ext_model = net_model - grav
        old = last_v[idx]
        vn = v[idx] + dt * (external + np.array([d0, d1, 0.0])) / m
        rn = r[idx] + vn * dt
        residual = m * (vn - old) / dt - ext_model
        obs[idx] = obs[idx] + (residual - obs[idx]) * ob_fac
        last_v[idx] = vn
        v[idx] = vn
        r[idx] = rn

        mm = np.sqrt(np.sum(rn * rn, axis=1)) * 1000.0
        if i >= start:
            max_mm[idx] = np.maximum(max_mm[idx], mm)
        if t >= 0.5:
            sq_sum[idx] += mm * mm
            sq_cnt[idx] += 1.0
        hit_now = mm >= 2.0
        if np.any(hit_now):
            hit_idx = idx[hit_now]
            hit[hit_idx] = True
            active[hit_idx] = False

    surv = int(np.sum(~hit))
    rms_um = float(np.mean(np.sqrt(sq_sum[~hit] / np.maximum(sq_cnt[~hit], 1.0))) * 1000.0) if surv > 0 else float("nan")
    mean_i2 = float(np.mean(loss_sum[~hit] / np.maximum(loss_cnt[~hit], 1.0))) if surv > 0 else float("nan")
    return {
        "no_contact": surv,
        "trials": B,
        "mean_peak_mm": float(np.mean(max_mm)),
        "rms_um": rms_um,
        "mean_i2": mean_i2,
    }


def run_sensitivity_audit() -> list[dict]:
    rows = []
    j_arr = np.arange(100, dtype=np.float64)
    ang_arr = np.arcsin((2.0 * j_arr + 1.0) / 100.0 - 1.0) * 180.0 / math.pi
    az_arr = j_arr * 2.3999632297

    # 1. Eccentricity phase sweep (0..315 deg) for 6/12/20/32 coils, PID vs PID_residual at 0.10 Ns
    for n in (6, 12, 20, 32):
        for kind, cname in ((0, "PID"), (1, "PID_residual")):
            for ph_deg in (0, 45, 90, 135, 180, 225, 270, 315):
                res = simulate_batch_perturbed(n, kind, 0.10, ang_arr, az_arr, ecc_phase_rad=math.radians(ph_deg))
                rows.append({
                    "study": "ecc_phase_sweep",
                    "coils": n,
                    "controller": cname,
                    "impulse_Ns": 0.10,
                    "param": f"phase_{ph_deg}deg",
                    "noise_um": 0.0,
                    "delay_us": 0.0,
                    "force_err_pct": 0.0,
                    "f_total_N": 72.0,
                    "no_contact": res["no_contact"],
                    "trials": res["trials"],
                    "rms_um": round(res["rms_um"], 3) if math.isfinite(res["rms_um"]) else "",
                    "mean_i2": round(res["mean_i2"], 4) if math.isfinite(res["mean_i2"]) else "",
                    "mean_peak_mm": round(res["mean_peak_mm"], 4),
                    "epistemic_tag": "계산값(3자유도수치)",
                })

    # 2. Random SO(3) coil-frame rotations (5 seeds)
    for n in (6, 12, 20, 32):
        U0 = geometry(n)
        for seed in (101, 202, 303, 404, 505):
            R = random_rotation_matrix(seed)
            U_rot = U0 @ R.T
            res = simulate_batch_perturbed(n, 0, 0.10, ang_arr, az_arr, U_override=U_rot)
            rows.append({
                "study": "so3_rotation",
                "coils": n,
                "controller": "PID",
                "impulse_Ns": 0.10,
                "param": f"rot_seed_{seed}",
                "noise_um": 0.0,
                "delay_us": 0.0,
                "force_err_pct": 0.0,
                "f_total_N": 72.0,
                "no_contact": res["no_contact"],
                "trials": res["trials"],
                "rms_um": round(res["rms_um"], 3) if math.isfinite(res["rms_um"]) else "",
                "mean_i2": round(res["mean_i2"], 4) if math.isfinite(res["mean_i2"]) else "",
                "mean_peak_mm": round(res["mean_peak_mm"], 4),
                "epistemic_tag": "계산값(3자유도수치)",
            })

    # 3. Sensor noise, latency, and force calibration error on 32 coils (40-dir subset? Fast enough for full 100!)
    perturb_cases = [
        ("noise_0_ideal",   0.0, 0,  0.0),
        ("noise_2um",       2.0, 0,  0.0),
        ("noise_5um",       5.0, 0,  0.0),
        ("noise_10um",     10.0, 0,  0.0),
        ("noise_15um",     15.0, 0,  0.0),
        ("delay_50us",      0.0, 1,  0.0),
        ("delay_100us",     0.0, 2,  0.0),
        ("delay_200us",     0.0, 4,  0.0),
        ("ferr_minus10",    0.0, 0, -0.10),
        ("ferr_plus10",     0.0, 0,  0.10),
        ("combined_real",   5.0, 2, -0.10),
    ]
    for pname, nm, dticks, ferr in perturb_cases:
        for kind, cname in ((0, "PID"), (1, "PID_residual"), (2, "residual_unilateral")):
            res = simulate_batch_perturbed(
                32, kind, 0.10, ang_arr, az_arr,
                noise_um=nm, delay_ticks=dticks, force_model_err=ferr, seed=77,
            )
            rows.append({
                "study": "sensor_delay_model_err",
                "coils": 32,
                "controller": cname,
                "impulse_Ns": 0.10,
                "param": pname,
                "noise_um": nm,
                "delay_us": dticks * 50.0,
                "force_err_pct": ferr * 100.0,
                "f_total_N": 72.0,
                "no_contact": res["no_contact"],
                "trials": res["trials"],
                "rms_um": round(res["rms_um"], 3) if math.isfinite(res["rms_um"]) else "",
                "mean_i2": round(res["mean_i2"], 4) if math.isfinite(res["mean_i2"]) else "",
                "mean_peak_mm": round(res["mean_peak_mm"], 4),
                "epistemic_tag": "계산값(잡음·지연·오차주입)",
            })

    # 4. Force/copper normalization: baseline sum F=72 N vs equal-surface-packing (sum F = 72 * sqrt(N/20) proxy)
    #    and equal total copper mass / power (constant I^2*R_total -> F_total drops slightly as 1/sqrt(1+0.02*(N-6)) for insulation overhead)
    for n in (6, 12, 20, 32):
        for norm_mode, f_tot in [
            ("baseline_fixed_72N", 72.0),
            ("equal_copper_area_overhead", 72.0 * (1.0 - 0.008 * (n - 6))),
            ("equal_coil_size_sqrtN", 72.0 * math.sqrt(n / 12.0)),
        ]:
            res = simulate_batch_perturbed(n, 0, 0.10, ang_arr, az_arr, f_total_override=f_tot)
            rows.append({
                "study": "force_scaling_norm",
                "coils": n,
                "controller": "PID",
                "impulse_Ns": 0.10,
                "param": norm_mode,
                "noise_um": 0.0,
                "delay_us": 0.0,
                "force_err_pct": 0.0,
                "f_total_N": round(f_tot, 2),
                "no_contact": res["no_contact"],
                "trials": res["trials"],
                "rms_um": round(res["rms_um"], 3) if math.isfinite(res["rms_um"]) else "",
                "mean_i2": round(res["mean_i2"], 4) if math.isfinite(res["mean_i2"]) else "",
                "mean_peak_mm": round(res["mean_peak_mm"], 4),
                "epistemic_tag": "계산값(정규화비교)",
            })
    return rows


def rot_vec(v: np.ndarray, w: np.ndarray, dt: float) -> np.ndarray:
    wn = float(np.linalg.norm(w))
    if wn < 1e-12:
        return v
    ang = wn * dt
    u = w / wn
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(u, v) * s + u * (np.dot(u, v) * (1.0 - c))


def run_coupled_6dof_sphere() -> list[dict]:
    """
    Dimensional coupled 6-DOF spherical induction rotor:
      - m = 0.66 kg, R_s = 35 mm hollow sphere, I = (2/3)*m*R_s^2 = 5.39e-4 kg*m^2
      - B0 = 0.25 T rotating field at 55 Hz (target ~3000 rpm with slip)
      - Compares:
          (a) 3 orthogonal passive shorted loops (RL ODEs, passive induced current)
          (b) Homogeneous conductive shell (Cu and Al) isotropic eddy-current model
      - Tests WITH vs WITHOUT translation-rotation cross-coupling:
          radial magnetic pull F_pull = k_neg * r  (k_neg = 4200 N/m)
          tangential eddy cross force F_cross = k_cross * (omega_slip x r)
    """
    rows = []
    m = 0.66
    R_s = 0.035
    I_rot = (2.0 / 3.0) * m * (R_s**2)
    B0 = 0.25
    gap = 0.002
    w_field_mag = 2.0 * math.pi * 55.0  # 345.6 rad/s (~3300 rpm sync)
    mu0 = 4.0 * math.pi * 1e-7
    A_loop = math.pi * (R_s**2)
    L_loop = 3.2e-6        # H [가정]
    R_loop = 2.5e-3        # Ohm [가정]
    c_drag = 2.8e-5        # N*m*s/rad aerodynamic/windage drag [가정]

    # Controller gains for 3-DOF levitation (PID)
    kp, kd, ki = 32400.0, 295.0, 160000.0

    dt = 0.0001
    t_end = 1.2
    steps = int(round(t_end / dt))
    G = 9.81

    axes = {
        "Z": np.array([0.0, 0.0, 1.0]),
        "X": np.array([1.0, 0.0, 0.0]),
        "Diag": np.array([1.0, 1.0, 1.0]) / math.sqrt(3.0),
    }

    configs = [
        ("3_orth_loops",        "Cu_loop", 0.0,       False),
        ("3_orth_loops",        "Cu_loop", 0.0,       True),
        ("homogeneous_shell",   "Cu_2mm",  5.8e7,     False),
        ("homogeneous_shell",   "Cu_2mm",  5.8e7,     True),
        ("homogeneous_shell",   "Al_2mm",  3.5e7,     True),
    ]

    for model_name, mat, sigma, coupled in configs:
        for axis_name, axis_u in axes.items():
            # Initial orthogonal field basis perpendicular to axis_u
            ref = np.array([0.0, 1.0, 0.0]) if abs(axis_u[2]) > 0.9 else np.array([0.0, 0.0, 1.0])
            u_b0 = np.cross(ref, axis_u)
            u_b0 /= np.linalg.norm(u_b0)

            frame = np.eye(3, dtype=np.float64)  # columns = loop normals in world frame
            I_curr = np.zeros(3, dtype=np.float64)
            omega = np.zeros(3, dtype=np.float64)
            r = np.zeros(3, dtype=np.float64)
            v = np.zeros(3, dtype=np.float64)
            r_int = np.zeros(3, dtype=np.float64)
            prev_flux = np.array([A_loop * np.dot(frame[:, k], B0 * u_b0) for k in range(3)])

            torque_hist = []
            p_rot_hist = []
            rms_sq = 0.0
            rms_cnt = 0
            peak_mm = 0.0
            spinup_90_s = float("nan")
            hit = False

            k_neg = 4200.0 if coupled else 0.0   # N/m destabilizing flux gradient
            k_cross = 1.8 if coupled else 0.0    # N/(m*rad/s) tangential cross-coupling
            shell_t = 0.002

            for i in range(steps):
                t = i * dt
                # Rotate stator field around axis_u; command diagonal reorientation at t=0.6s for X/Diag check
                phase = w_field_mag * t
                B_vec = rot_vec(u_b0, axis_u, phase) * B0

                # Apply 0.06 N*s lateral impulse at t=0.5s
                if i == int(0.5 / dt):
                    v[0] += 0.06 / m

                # Induced EM torque & rotor Joule heat
                if model_name == "3_orth_loops":
                    # Update rotor orientation frame
                    frame = np.column_stack([rot_vec(frame[:, k], omega, dt) for k in range(3)])
                    # Flux linkage including radial off-center flux amplification
                    b_scale = 1.0 + (float(np.linalg.norm(r)) / gap) * 0.25 if coupled else 1.0
                    B_eff = B_vec * b_scale
                    flux = np.array([A_loop * np.dot(frame[:, k], B_eff) for k in range(3)])
                    dflux_dt = (flux - prev_flux) / dt
                    prev_flux = flux
                    # Passive RL loop ODE: L dI/dt + R I = -dPhi/dt
                    dI_dt = (-dflux_dt - R_loop * I_curr) / L_loop
                    I_curr += dI_dt * dt
                    tau = np.zeros(3, dtype=np.float64)
                    for k in range(3):
                        tau += I_curr[k] * A_loop * np.cross(frame[:, k], B_eff)
                    p_rot = float(R_loop * np.sum(I_curr**2))
                else:
                    # Homogeneous thin conductive spherical shell (analytical isotropic induction)
                    w_sync_vec = axis_u * w_field_mag
                    w_slip = w_sync_vec - omega
                    w_slip_mag = float(np.linalg.norm(w_slip))
                    if w_slip_mag > 1e-6:
                        Rm = mu0 * sigma * R_s * shell_t * w_slip_mag
                        # Classic spherical shell induction torque factor: Rm / (1 + (Rm/3)^2)
                        c_shell = (2.0 * math.pi / 3.0) * (R_s**4) * shell_t * sigma * (B0**2)
                        tau_mag = c_shell * w_slip_mag / (1.0 + (Rm / 3.0) ** 2)
                        tau = tau_mag * (w_slip / w_slip_mag)
                        p_rot = tau_mag * w_slip_mag
                    else:
                        tau = np.zeros(3, dtype=np.float64)
                        p_rot = 0.0

                # Rotational ODE
                tau_net = tau - c_drag * omega
                omega += (tau_net / I_rot) * dt

                # Translational 3-DOF levitation ODE with unbalance + optional cross-coupling
                ecc = 12e-6
                w_mag = float(np.linalg.norm(omega))
                f_unb = np.array([m * ecc * w_mag**2 * math.cos(w_mag * t), m * ecc * w_mag**2 * math.sin(w_mag * t), 0.0])
                r_int += r * dt
                f_ctrl = -m * (kp * r + kd * v + ki * r_int)
                f_coup = k_neg * r + k_cross * np.cross(axis_u * w_field_mag - omega, r)
                f_tot = f_ctrl + f_unb + f_coup
                v += (f_tot / m) * dt
                r += v * dt

                mm = float(np.linalg.norm(r)) * 1000.0
                if mm > peak_mm:
                    peak_mm = mm
                if mm >= 2.0:
                    hit = True
                    break

                if math.isnan(spinup_90_s) and w_mag >= 0.90 * w_field_mag * 0.92:
                    spinup_90_s = t
                if t >= 0.9:
                    torque_hist.append(float(np.linalg.norm(tau)))
                    p_rot_hist.append(p_rot)
                    rms_sq += mm * mm
                    rms_cnt += 1

            t_arr = np.array(torque_hist) if torque_hist else np.array([0.0])
            t_mean = float(np.mean(t_arr))
            t_ripple_pct = ((float(np.max(t_arr)) - float(np.min(t_arr))) / t_mean * 100.0) if t_mean > 1e-6 else 0.0
            w_final_rpm = float(np.linalg.norm(omega)) * 30.0 / math.pi
            axis_err_deg = math.degrees(math.acos(np.clip(float(np.dot(omega / max(np.linalg.norm(omega), 1e-9), axis_u)), -1.0, 1.0)))
            rows.append({
                "rotor_model": model_name,
                "material": mat,
                "target_axis": axis_name,
                "trans_rot_coupled": coupled,
                "contact_hit": hit,
                "final_rpm": round(w_final_rpm, 1),
                "axis_error_deg": round(axis_err_deg, 3),
                "spinup_90pct_s": round(spinup_90_s, 3) if math.isfinite(spinup_90_s) else "NOT_REACHED",
                "mean_torque_mNm": round(t_mean * 1000.0, 2),
                "torque_ripple_pct": round(t_ripple_pct, 2),
                "rotor_joule_heat_W": round(float(np.mean(p_rot_hist)) if p_rot_hist else 0.0, 2),
                "lev_peak_mm": round(peak_mm, 4),
                "lev_rms_um": round(math.sqrt(rms_sq / max(rms_cnt, 1)) * 1000.0, 2),
                "epistemic_tag": "계산값(6자유도연성모형)",
            })
    return rows


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    t0 = time.perf_counter()
    sens = run_sensitivity_audit()
    coupled = run_coupled_6dof_sphere()
    write_csv(DATA / "sphere_sensitivity.csv", sens)
    write_csv(DATA / "sphere_6dof_coupled.csv", coupled)
    print(f"WP3 OK: sensitivity={len(sens)} rows, coupled_6dof={len(coupled)} rows, elapsed={time.perf_counter()-t0:.2f}s")
    print("--- Sensor/Delay/Model Error (32 coils, 0.10 Ns) ---")
    for r in sens:
        if r["study"] == "sensor_delay_model_err" and r["param"] in ("noise_0_ideal", "noise_5um", "noise_15um", "delay_100us", "ferr_minus10", "combined_real"):
            print(f"  {r['param']:14s} | {r['controller']:19s} | no_contact={r['no_contact']:3d}/100 | rms={str(r['rms_um']):>7s} um | i2={str(r['mean_i2']):>6s}")
    print("--- Coupled 6-DOF (Z axis) ---")
    for r in coupled:
        if r["target_axis"] == "Z":
            print(f"  {r['rotor_model']:18s} {r['material']:7s} coupled={str(r['trans_rot_coupled']):5s} | rpm={r['final_rpm']:6.1f} | ripple={r['torque_ripple_pct']:5.1f}% | Q_rot={r['rotor_joule_heat_W']:5.1f}W | peak={r['lev_peak_mm']:.3f}mm | rms={r['lev_rms_um']:.1f}um | hit={r['contact_hit']}")


if __name__ == "__main__":
    main()
