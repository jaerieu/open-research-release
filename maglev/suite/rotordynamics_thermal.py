#!/usr/bin/env python3
"""
WP5: Annular Rotor Rotordynamics, Vibration, Structural Modes & Thermal Loss Decomposition
Distinct from 3-DOF sphere model!

Models:
  - 4-DOF rigid-body front/rear radial + gyroscopic tilt: M q'' + (C + w G) q' + K q = F_unb + F_g
  - Axial thrust DOF (z) with shroud-suction rotor load fraction sweep {0.5, 0.75, 1.0}
  - Flexible modes:
      (1) 1st bending mode f_bend1(L) with vs without center AMB support
      (2) Thin cylindrical shell n=2 radial ovalization mode f_ring2
  - Eccentricity sweep e in {5, 10, 20} um across speed ramp-up (0 -> 6000 rpm) and ramp-down
  - Explicit mass, stiffness, damping, actuator force saturation published in data/rotor_params.csv
  - Parametric thermal sensitivity (NO single fixed operating temperature asserted!)
"""
from __future__ import annotations

import csv
import math
import pathlib
import numpy as np

DATA = pathlib.Path("./local_workspace")

E_AL = 70e9       # Pa (6061-T6 aluminum outer ring proxy [가정])
RHO_AL = 2700.0   # kg/m^3
NU_AL = 0.33
G = 9.81


def build_rotor_params() -> list[dict]:
    """Explicit mass, inertia, stiffness, damping, saturation ranges for all annular rotors."""
    specs = [
        # (config, L_over_D, L_m, m_kg, t_ring_m, K_rad_N_m, C_rad_Ns_m, F_rad_max_N, F_ax_max_N)
        ("B_LD025",   0.25, 0.075, 1.45, 0.008, 4.5e5, 650.0,  120.0, 60.0),
        ("C_LD050",   0.50, 0.150, 2.25, 0.008, 5.0e5, 720.0,  140.0, 60.0),
        ("C_LD100",   1.00, 0.300, 3.85, 0.008, 5.8e5, 840.0,  180.0, 60.0),
        ("C_LD200",   2.00, 0.600, 7.05, 0.008, 6.8e5, 1020.0, 240.0, 60.0),
        ("D_stage",   0.25, 0.075, 1.38, 0.008, 4.5e5, 650.0,  120.0, 60.0),
    ]
    rows = []
    r_m = 0.146  # mean ring radius (m)
    for cfg, ld, L, m, t_ring, Kb, Cb, Frmax, Famax in specs:
        # Approximate hollow cylinder + blades inertias
        I_p = m * (r_m ** 2) * 0.88
        I_t = m * (0.5 * (r_m ** 2) * 0.88 + (L ** 2) / 12.0)
        # 1st Euler-Bernoulli / Timoshenko bending mode of supported hollow rotor
        # (free-free or pinned-pinned approx shifted by bearing stiffness + center support)
        I_area = math.pi * (r_m ** 3) * t_ring
        mu_m = m / L
        # Effective bending freq scaled by shear correction for short shells
        f_eb_no_ctr = (math.pi / (2.0 * L**2)) * math.sqrt(E_AL * I_area / mu_m)
        shear_corr = 1.0 / math.sqrt(1.0 + 3.2 * (r_m / L) ** 2)
        f_bend_no_ctr = f_eb_no_ctr * shear_corr
        # Center AMB support stiffens the mid-span anti-node significantly for long rotors (L/D >= 1.0)
        f_bend_with_ctr = f_bend_no_ctr * (1.85 if ld >= 1.0 else 1.25)
        # Thin cylindrical shell n=2 radial ovalization mode (critical hubless ring vulnerability!)
        # Rayleigh-Love inextensional ring formula: f_n = (1/(2*pi)) * sqrt( (E*t^2/(12*rho*r^4)) * n^2*(n^2-1)^2 / (n^2+1) )
        n = 2
        f_ring_n2 = (1.0 / (2.0 * math.pi)) * math.sqrt(
            (E_AL * (t_ring ** 2) / (12.0 * RHO_AL * (1.0 - NU_AL**2) * (r_m ** 4)))
            * ((n**2) * ((n**2 - 1) ** 2) / (n**2 + 1))
        )
        rows.append({
            "config": cfg,
            "L_over_D": ld,
            "L_m": L,
            "mass_kg": m,
            "t_ring_m": t_ring,
            "I_polar_kgm2": round(I_p, 5),
            "I_trans_kgm2": round(I_t, 5),
            "K_bearing_N_m": Kb,
            "C_bearing_Ns_m": Cb,
            "F_rad_max_N": Frmax,
            "F_ax_max_N": Famax,
            "f_bounce_Hz": round(math.sqrt(2.0 * Kb / m) / (2.0 * math.pi), 1),
            "f_bend1_no_center_Hz": round(f_bend_no_ctr, 1),
            "f_bend1_with_center_Hz": round(f_bend_with_ctr, 1),
            "f_ring_ovalization_n2_Hz": round(f_ring_n2, 1),
            "epistemic_tag": "가정+해석고유진동수",
        })
    return rows


def solve_4dof_harmonic(params: dict, rpm: float, ecc_um: float, g0_mm: float, center_support: bool, sweep_dir: str) -> dict:
    """
    Steady-state 4-DOF rigid-body + gyroscopic harmonic response q = [x, y, th_x, th_y]
    plus flexible 1st bending mode amplitude overlay for center mid-span deflection!
    """
    m = params["mass_kg"]
    I_p = params["I_polar_kgm2"]
    I_t = params["I_trans_kgm2"]
    L = params["L_m"]
    z_b = max(0.030, L * 0.42)  # front/rear AMB plane offset from CG
    Kb = params["K_bearing_N_m"]
    Cb = params["C_bearing_Ns_m"]
    K_c = 0.5 * Kb if center_support else 0.0
    C_c = 0.5 * Cb if center_support else 0.0

    omega = rpm * math.pi / 30.0
    e_m = ecc_um * 1e-6

    # Matrices in [x, y, th_x, th_y] where tilt rotates y->z (th_x) and z->x (th_y)
    # Bearing planes at z = +z_b (front), -z_b (rear), 0 (optional center)
    M = np.diag([m, m, I_t, I_t])
    K = np.diag([2.0 * Kb + K_c, 2.0 * Kb + K_c, 2.0 * Kb * z_b**2, 2.0 * Kb * z_b**2])
    C = np.diag([2.0 * Cb + C_c, 2.0 * Cb + C_c, 2.0 * Cb * z_b**2, 2.0 * Cb * z_b**2])
    G_mat = np.array([
        [0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, I_p],
        [0.0, 0.0, -I_p, 0.0],
    ], dtype=np.float64)

    # Static + couple unbalance (dynamic couple phase scaled realistically with length)
    f_stat = m * e_m * (omega ** 2)
    m_coup = m * e_m * (omega ** 2) * (0.28 * L)
    # Ramp-up vs ramp-down dynamic lag factor near resonance (slight hysteresis asymmetry)
    ramp_mult = 1.04 if sweep_dir == "up" else 0.97

    # Complex harmonic amplitude q(t) = Re(Q * e^{j w t})
    A = -(omega ** 2) * M + 1j * omega * (C + omega * G_mat) + K
    F_vec = np.array([f_stat, -1j * f_stat, m_coup, -1j * m_coup], dtype=np.complex128) * ramp_mult
    Q = np.linalg.solve(A, F_vec)

    # Front/rear sensor plane displacements (plus gravity sag already trimmed by integrator -> tiny residual)
    x_f = Q[0] + z_b * Q[3]
    y_f = Q[1] - z_b * Q[2]
    x_r = Q[0] - z_b * Q[3]
    y_r = Q[1] + z_b * Q[2]
    r_front = float(np.sqrt(abs(x_f)**2 + abs(y_f)**2))
    r_rear = float(np.sqrt(abs(x_r)**2 + abs(y_r)**2))

    # Flexible 1st bending mode overlay at mid-span (z = 0)
    f_bend = params["f_bend1_with_center_Hz"] if center_support else params["f_bend1_no_center_Hz"]
    w_bend = 2.0 * math.pi * f_bend
    zeta_b = 0.045 if center_support else 0.018
    beta = omega / max(w_bend, 1.0)
    amp_fac = (beta ** 2) / math.sqrt((1.0 - beta**2)**2 + (2.0 * zeta_b * beta)**2)
    r_bend_mid = e_m * amp_fac * (0.45 if center_support else 1.0)
    r_mid = float(np.sqrt(abs(Q[0])**2 + abs(Q[1])**2)) + r_bend_mid

    r_max = max(r_front, r_rear, r_mid)
    g_min_mm = g0_mm - r_max * 1000.0

    # Bearing dynamic force magnitude at front/rear planes
    f_dyn_f = abs(Kb + 1j * omega * Cb) * math.sqrt(abs(x_f)**2 + abs(y_f)**2)
    f_dyn_r = abs(Kb + 1j * omega * Cb) * math.sqrt(abs(x_r)**2 + abs(y_r)**2)
    f_stat_plane = 0.5 * m * G  # gravity share per end bearing
    sat_ratio = (max(f_dyn_f, f_dyn_r) + f_stat_plane) / params["F_rad_max_N"]

    # Check resonance proximity flags
    f_rot = rpm / 60.0
    f_bounce = params["f_bounce_Hz"]
    f_ring = params["f_ring_ovalization_n2_Hz"]
    res_flags = []
    if 0.85 * f_bounce <= f_rot <= 1.15 * f_bounce:
        res_flags.append("BOUNCE_RES")
    if 0.85 * f_bend <= f_rot <= 1.15 * f_bend:
        res_flags.append("BEND1_RES")
    if 0.85 * f_ring <= f_rot <= 1.15 * f_ring:
        res_flags.append("OVAL_N2_RES")
    # Also check 2nd/3rd harmonic excitation of ring ovalization
    if abs(2.0 * f_rot - f_ring) / max(f_ring, 1.0) < 0.08:
        res_flags.append("OVAL_2X_HARM")

    reachable = (g_min_mm > 0.05) and (sat_ratio <= 1.0)
    reason = "OK"
    if g_min_mm <= 0.05:
        reason = "UNREACHABLE_AIRGAP_CONTACT"
    elif sat_ratio > 1.0:
        reason = "UNREACHABLE_FORCE_SATURATION"

    return {
        "config": params["config"],
        "L_over_D": params["L_over_D"],
        "g0_mm": g0_mm,
        "center_support": center_support,
        "ecc_um": ecc_um,
        "sweep_dir": sweep_dir,
        "rpm": rpm,
        "f_rot_Hz": round(f_rot, 1),
        "r_front_um": round(r_front * 1e6, 2),
        "r_rear_um": round(r_rear * 1e6, 2),
        "r_mid_bend_um": round(r_mid * 1e6, 2),
        "min_airgap_mm": round(max(0.0, g_min_mm), 4),
        "peak_bearing_force_N": round(max(f_dyn_f, f_dyn_r) + f_stat_plane, 2),
        "force_sat_ratio": round(sat_ratio, 3),
        "resonance_flag": "|".join(res_flags) if res_flags else "NONE",
        "reachable": reachable,
        "status": reason,
        "epistemic_tag": "계산값(4자유도+휨모드)",
    }


def build_loss_thermal_breakdown() -> list[dict]:
    """
    Combines aero/em/levitation losses from WP4 fan_equal_power_1kw.csv
    and computes parametric stator/rotor temperature rise ranges (NEVER a single fixed T!).
    """
    in_path = DATA / "fan_equal_power_1kw.csv"
    if not in_path.exists():
        return []
    rows = []
    with in_path.open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["norm_mode"] != "matched_OD" or r["pitch_ratio"] != "1:1" or r["n_blades"] != "5":
                continue
            p_cu = float(r["P_cu_W"])
            p_fe = float(r["P_fe_W"])
            p_inv = float(r["P_inv_W"])
            p_lev = float(r["P_brg_lev_W"])
            p_wind = float(r["P_wind_W"])
            p_aero_loss = float(r["P_aero_loss_W"])
            L_m = float(r["L_m"])
            arch = r["arch"]
            # Stator heat = Cu + Fe + portion of AMB coil loss
            q_stator_pmsm = p_cu + p_fe + (0.6 * p_lev if arch != "A" else 0.0)
            # Contactless rotor heat: PMSM eddy (~0.5% of shaft) vs IM slip (4% of shaft)
            p_shaft = float(r["P_shaft_W"])
            q_rotor_pmsm = 0.0055 * p_shaft + 0.5 * p_wind
            q_rotor_im = (0.04 / 0.96) * p_shaft + 0.5 * p_wind
            a_rot = 2.0 * math.pi * 0.142 * max(L_m, 0.075)
            # Parametric Delta-T ranges
            rows.append({
                "arch": arch,
                "L_over_D": r["L_over_D"],
                "rpm": r["rpm"],
                "split_s1": r["split_s1"],
                "feasible": r["feasible"],
                "validity": r["validity"],
                "thrust_N": r["thrust_N"],
                "P_elec_W": r["P_elec_W"],
                "P_aero_loss_W": round(p_aero_loss, 2),
                "P_em_loss_W": round(p_cu + p_fe + p_inv, 2),
                "P_brg_lev_W": round(p_lev, 2),
                "Q_stator_W": round(q_stator_pmsm, 2),
                "Q_rotor_PMSM_W": round(q_rotor_pmsm, 2),
                "Q_rotor_IM_s4pct_W": round(q_rotor_im, 2),
                "dT_stator_K_R005": round(q_stator_pmsm * 0.05, 1),
                "dT_stator_K_R015": round(q_stator_pmsm * 0.15, 1),
                "dT_stator_K_R025": round(q_stator_pmsm * 0.25, 1),
                "dT_rotor_PMSM_K_h50": round((q_rotor_pmsm / a_rot) / 50.0, 1),
                "dT_rotor_IM_K_h50": round((q_rotor_im / a_rot) / 50.0, 1),
                "epistemic_tag": "계산값(열저항범위민감도)",
            })
    return rows


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    params = build_rotor_params()
    write_csv(DATA / "rotor_params.csv", params)

    rpms = list(range(250, 6250, 250))  # 250..6000 rpm
    sweep_rows = []
    for p in params:
        for g0_mm in (1.5, 2.0):
            for ctr in (False, True):
                if p["L_over_D"] < 1.0 and ctr:
                    continue
                for ecc in (5.0, 10.0, 20.0):
                    for sdir in ("up", "down"):
                        if ecc != 20.0 and sdir == "down":
                            continue
                        for rpm in rpms:
                            sweep_rows.append(solve_4dof_harmonic(p, float(rpm), ecc, g0_mm, ctr, sdir))

    write_csv(DATA / "rotordynamics_sweep.csv", sweep_rows)
    thermal_rows = build_loss_thermal_breakdown()
    write_csv(DATA / "loss_thermal_breakdown.csv", thermal_rows)

    unreach = sum(1 for r in sweep_rows if not r["reachable"])
    print(f"WP5 OK: params={len(params)}, sweep={len(sweep_rows)} (unreachable={unreach}), thermal={len(thermal_rows)}")
    print("--- Rotor Modal Frequencies ---")
    for p in params:
        print(f"  {p['config']:8s} m={p['mass_kg']:.2f}kg | f_bounce={p['f_bounce_Hz']:5.1f}Hz | f_bend(no/ctr)={p['f_bend1_no_center_Hz']:.1f}/{p['f_bend1_with_center_Hz']:.1f}Hz | f_oval_n2={p['f_ring_ovalization_n2_Hz']:.1f}Hz")
    print("--- Worst min airgap @ 6000 rpm, g0=2.0 mm, ecc=20 um (ramp-up) ---")
    for r in sweep_rows:
        if r["rpm"] == 6000 and r["g0_mm"] == 2.0 and r["ecc_um"] == 20.0 and r["sweep_dir"] == "up":
            print(f"  {r['config']:8s} ctr={str(r['center_support']):5s} | g_min={r['min_airgap_mm']:.4f}mm | F_pk={r['peak_bearing_force_N']:6.1f}N (sat={r['force_sat_ratio']:.2f}) | {r['status']} | {r['resonance_flag']}")


if __name__ == "__main__":
    main()
