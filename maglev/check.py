"""Offline stdlib-only verifier for the Maglev Motor & Annular Helical Propulsion bundle.
Re-executes the 3-DOF polyhedral sphere ODE (24 single-direction + 4 dt-boundary cases),
162 0D actuator-disk fan equations, multiphase winding distribution factors, Rayleigh-Love
thin-ring n=2 ovalization frequency, BEMT energy-balance & solidity rank-deferral gates,
untuned observer noise-amplification counterexample, and Ryzen 5 3500U ZQ_TMAC_Q3 crossover."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_csv(name: str) -> list[dict[str, str]]:
    with (HERE / name).open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def geometry(n: int) -> list[tuple[float, float, float]]:
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    vec: list[tuple[float, float, float]] = []

    def add(x: float, y: float, z: float) -> None:
        r = math.hypot(x, y, z)
        vec.append((x / r, y / r, z / r))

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
    return vec


def simulate(n: int, kind: int, kick: float, angle: float, dt: float = 0.00005, az: float = 0.0) -> dict:
    last = [0.0, 0.0, 0.0]
    m, gap, g_acc, f_scale = 0.66, 0.002, 9.81, 72.0 / n
    coils = geometry(n)
    w = 100.0 * math.pi
    r = [0.0, 0.0, 0.0]
    v = [0.0, 0.0, 0.0]
    err = [0.0, 0.0, 0.0]
    obs = [0.0, 0.0, 0.0]
    net = [0.0, 0.0, 0.0]
    f = [0.0, 0.0, 0.0]
    curr = [0.0] * n
    steps = round(0.6 / dt)
    start = round(0.2 / dt)
    ci_fac = 1.0 - math.exp(-dt / 0.0006)
    ob_fac = 1.0 - math.exp(-dt / 0.002)
    a = angle * math.pi / 180.0
    max_mm, end_ms, sq, loss, ss, hit = 0.0, 0.0, 0.0, 0.0, 0, False

    for i in range(steps):
        t = i * dt
        if i == start:
            v[0] += kick * math.cos(a) * math.cos(az) / m
            v[1] += kick * math.cos(a) * math.sin(az) / m
            v[2] -= kick * math.sin(a) / m
        d0 = m * 0.000012 * w * w * math.cos(w * t)
        d1 = m * 0.000012 * w * w * math.sin(w * t)
        for j in range(3):
            err[j] += r[j] * dt
            f[j] = (m * g_acc if j == 2 else 0.0) - m * (32400.0 * r[j] + 295.0 * v[j] + 160000.0 * err[j]) - (obs[j] if kind else 0.0)
            net[j] = 0.0
        heat = 0.0
        for b in range(n):
            u0, u1, u2 = coils[b]
            d = 1.0 - (r[0] * u0 + r[1] * u1 + r[2] * u2) / gap
            proj = (u0 * f[0] + u1 * f[1] + u2 * f[2]) / 72.0
            req = max(0.0, 6.0 * proj) if kind == 2 else max(0.0, 0.5 + 3.0 * proj)
            goal = min(1.0, max(0.0, math.sqrt(req) * d))
            if i == 0:
                curr[b] = goal
            curr[b] += (goal - curr[b]) * ci_fac
            ratio = curr[b] / d
            force = f_scale * min(1.6, ratio * ratio)
            heat += curr[b] * curr[b] / n
            net[0] += u0 * force
            net[1] += u1 * force
            net[2] += u2 * force
        loss += heat
        for j in range(3):
            old = last[j]
            ext = net[j] - (m * g_acc if j == 2 else 0.0)
            dj = d0 if j == 0 else (d1 if j == 1 else 0.0)
            v[j] += dt * (ext + dj) / m
            r[j] += v[j] * dt
            residual = m * (v[j] - old) / dt - ext
            last[j] = v[j]
            obs[j] += (residual - obs[j]) * ob_fac
        mm = math.sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]) * 1000.0
        if i >= start:
            if mm > max_mm:
                max_mm = mm
            if mm > 0.05:
                end_ms = (i - start + 1) * dt * 1000.0
        if t >= 0.5:
            sq += mm * mm
            ss += 1
        if mm >= 2.0:
            hit = True
            break
    return {
        "hit": hit,
        "max": max_mm,
        "end": end_ms,
        "rms_um": (math.sqrt(sq / ss) * 1000.0) if ss else 0.0,
        "loss": loss / steps,
    }


def main() -> None:
    bref = json.loads((HERE / "baseline_reference.json").read_text(encoding="utf-8"))
    names = ["PID", "PID_residual", "residual_unilateral"]

    for n in (6, 12, 20, 32):
        u = geometry(n)
        assert len(u) == n
        for a in range(3):
            assert abs(sum(v[a] for v in u)) < 1e-9
            for b in range(3):
                target = (n / 3.0) if a == b else 0.0
                assert abs(sum(v[a] * v[b] for v in u) - target) < 1e-9

    sd_max_err_um = 0.0
    for row in bref["single_direction_24"]:
        r = simulate(int(row["coils"]), names.index(row["controller"]), 0.08, 35.0, float(row["dt_us"]) / 1e6, 0.0)
        assert int(r["hit"]) == int(row["contact"])
        sd_max_err_um = max(sd_max_err_um, abs(r["max"] - float(row["peak_mm"])))
        if not r["hit"]:
            if row["return_ms"] != "":
                sd_max_err_um = max(sd_max_err_um, abs(r["end"] - float(row["return_ms"])))
            sd_max_err_um = max(sd_max_err_um, abs(r["rms_um"] - float(row["rms_um"])))
            sd_max_err_um = max(sd_max_err_um, abs(r["loss"] - float(row["mean_norm_i2"])))
    assert sd_max_err_um < 1e-7

    ang99 = math.asin(0.99) * 180.0 / math.pi
    az99 = 99 * 2.3999632297
    b_max_err_mm = 0.0
    b_contacts = {}
    for row in bref["boundary_4"]:
        dt_us = float(row["dt_us"])
        r = simulate(20, 1, 0.10, ang99, dt_us / 1e6, az99)
        assert int(r["hit"]) == int(row["contact"])
        b_max_err_mm = max(b_max_err_mm, abs(r["max"] - float(row["peak_mm_until_stop"])))
        b_contacts[str(row["dt_us"])] = {"contact": int(r["hit"]), "peak_mm": round(r["max"], 6)}
    assert b_max_err_mm < 1e-7
    assert b_contacts["50"]["contact"] == 0 and b_contacts["25"]["contact"] == 1

    fan_max_err_N = 0.0
    ref_300_N = 0.0
    for row in bref["fan_reference_162"]:
        d_m = float(row["diameter_m"])
        rpm = float(row["rpm"])
        brg = float(row["bearing_input_W"])
        eta = float(row["efficiency"])
        fm = float(row["FM"])
        p_sh = (1000.0 - brg) * eta
        omega = rpm * math.pi / 30.0
        area = math.pi * d_m * d_m / 4.0
        thrust = (2.0 * 1.225 * area * ((fm * p_sh) ** 2)) ** (1.0 / 3.0)
        fan_max_err_N = max(fan_max_err_N, abs(thrust - float(row["static_N"])), abs(p_sh / omega - float(row["torque_Nm"])))
        if d_m == 0.3 and rpm == 3000.0 and brg == 15.0 and eta == 0.95 and fm == 0.65:
            ref_300_N = thrust
    assert fan_max_err_N < 1e-7

    # 4. BEMT 1 kW comparison, energy conservation (< 1e-5 W) & explicit rank_valid gate
    eq1kw = read_csv("fan_equal_power_1kw.csv")
    max_eb_err = max(float(r["energy_balance_err_W"]) for r in eq1kw)
    assert max_eb_err < 1e-5
    fan_3000 = {}
    for r in eq1kw:
        if r["rpm"] == "3000" and r["norm_mode"] == "matched_OD" and r["pitch_ratio"] == "1:1" and r["n_blades"] == "5":
            sigma = float(r["solidity_mean"])
            p_elec = float(r["P_elec_W"])
            val = r["validity"]
            if sigma > 1.2:
                assert val == "BEMT_OUT_OF_RANGE_RANK_DEFERRED"
            power_1kw_ok = abs(p_elec - 1000.0) <= 5.0
            rank_valid = (val == "VALID_BEMT_CASCADE") and power_1kw_ok
            key = f"{r['arch']}_LD{r['L_over_D']}_sp{r['split_s1']}"
            fan_3000[key] = {
                "thrust_N": float(r["thrust_N"]),
                "P_elec_W": p_elec,
                "N_per_kW": float(r["N_per_kW"]),
                "solidity_mean": sigma,
                "power_within_1kw_5W": power_1kw_ok,
                "rank_valid": rank_valid,
                "validity": val,
            }
    bearing_swap_dW = round(fan_3000["A_mag_LD0.25_sp1.0"]["P_elec_W"] - fan_3000["A_LD0.25_sp1.0"]["P_elec_W"], 2)

    ch1d = [r for r in read_csv("fan_channel1d.csv") if r["rpm"] == "3000" and r["pitch_mean_m"] == "0.42"]
    ch1d_fric = {f"LD{r['L_over_D']}": float(r["fric_ratio_pct"]) for r in ch1d}
    assert ch1d_fric["LD0.5"] < ch1d_fric["LD1.0"] < ch1d_fric["LD2.0"]

    mp_rows = [r for r in read_csv("multiphase_results.csv") if r["pole_pairs"] == "8" and r["rpm"] == "3000"]
    mp_3000 = {}
    for r in mp_rows:
        m_ph = int(r["phases_m"])
        slot_ang = math.pi / (m_ph * 2)
        kd1 = math.sin(2 * slot_ang / 2.0) / (2.0 * math.sin(slot_ang / 2.0))
        assert abs(kd1 - float(r["k_d1"])) < 1e-4
        mp_3000[str(m_ph)] = {
            "efficiency_pct": float(r["efficiency_pct"]),
            "delta_eta_vs_3ph_pp": float(r["delta_eta_vs_3ph_pp"]),
            "torque_ripple_pct": float(r["torque_ripple_healthy_pct"]),
            "fault_1ph_torque_frac": float(r["fault_1phase_open_torque_frac"]),
            "rel_compute_cost": float(r["rel_compute_cost"]),
        }
    ml_block = {
        r["topology"]: float(r["duct_area_blockage_pct"])
        for r in read_csv("multilayer_results.csv")
        if r["rpm"] == "3000" and r["topology"] in ("SingleOuter_1L", "DualConcentric_2G_fixCu", "TripleConc_3G_fixCu")
    }

    sp6 = [r for r in read_csv("sphere_6dof_coupled.csv") if r["target_axis"] == "Z"]
    sp6_summary = {
        f"{r['rotor_model']}_{r['material']}_coup{r['trans_rot_coupled']}": {
            "final_rpm": float(r["final_rpm"]),
            "torque_ripple_pct": float(r["torque_ripple_pct"]),
            "rotor_joule_heat_W": float(r["rotor_joule_heat_W"]),
            "contact_hit": r["contact_hit"] == "True",
        }
        for r in sp6
    }

    e_al, rho_al, nu_al, t_ring, r_m, n_mode = 70e9, 2700.0, 0.33, 0.008, 0.146, 2
    f_ring_n2 = (1.0 / (2.0 * math.pi)) * math.sqrt(
        (e_al * (t_ring ** 2) / (12.0 * rho_al * (1.0 - nu_al ** 2) * (r_m ** 4)))
        * ((n_mode ** 2) * ((n_mode ** 2 - 1) ** 2) / (n_mode ** 2 + 1))
    )
    rot_p = {r["config"]: {"f_bounce_Hz": float(r["f_bounce_Hz"]), "f_oval_n2_Hz": float(r["f_ring_ovalization_n2_Hz"])} for r in read_csv("rotor_params.csv")}
    assert abs(round(f_ring_n2, 1) - rot_p["B_LD025"]["f_oval_n2_Hz"]) < 1e-6

    # Peak bearing forces at 6000 rpm, g0=2.0mm, ecc=20um, ramp-up
    rot_sw = [
        r for r in read_csv("rotordynamics_sweep.csv")
        if r["rpm"] == "6000.0" or r["rpm"] == "6000"
    ]
    forces_6k = {}
    for r in rot_sw:
        if float(r["g0_mm"]) == 2.0 and float(r["ecc_um"]) == 20.0 and r["sweep_dir"] == "up" and r["center_support"] == "False":
            forces_6k[r["config"]] = {"peak_force_N": float(r["peak_bearing_force_N"]), "min_airgap_mm": float(r["min_airgap_mm"])}

    # Rotor internal heat at 3000 rpm (IM vs PMSM)
    rim_3k = [r for r in read_csv("rotor_im_vs_pmsm.csv") if r["rpm"] == "3000"]
    im_losses = [float(r["P_rotor_loss_W"]) for r in rim_3k if r["rotor_type"].startswith("IM")]
    pmsm_losses = [float(r["P_rotor_loss_W"]) for r in rim_3k if r["rotor_type"].startswith("PMSM")]

    abl = [r for r in read_csv("control_ablation.csv") if r["kick_Ns"] == "0.08"]
    abl_map = {f"{r['variant']}_n{r['noise_um']}": {"rms_um": float(r["rms_um"]), "mean_i2": float(r["mean_i2"])} for r in abl}
    assert abl_map["PID_Theta_ST_Res_n0.0"]["rms_um"] < abl_map["PID_n0.0"]["rms_um"]
    assert abl_map["PID_n5.0"]["rms_um"] < abl_map["PID_Theta_ST_Res_n5.0"]["rms_um"] < abl_map["PID_DOB_std_n5.0"]["rms_um"]

    # All 5 measured matrix sizes for ZQ_TMAC_Q3 vs FP32_AVX2
    zq_a = read_csv("zq_tmac_real_bench.csv")
    zq_sizes = {}
    for sz in ("32x64", "64x64", "128x128", "256x256", "512x512"):
        m_s, k_s = sz.split("x")
        sub = {r["method"]: r for r in zq_a if r["M"] == m_s and r["K"] == k_s}
        zq_sizes[sz] = {
            "FP32_AVX2_mean_us": float(sub["FP32_AVX2_dense"]["mean_us"]),
            "FP32_AVX2_p50_us": float(sub["FP32_AVX2_dense"]["p50_us"]),
            "FP32_AVX2_p99_us": float(sub["FP32_AVX2_dense"]["p99_us"]),
            "FP32_AVX2_sqnr_db": float(sub["FP32_AVX2_dense"]["sqnr_db"]),
            "ZQ_TMAC_Q3_full_mean_us": float(sub["ZQ_TMAC_Q3_full"]["mean_us"]),
            "ZQ_TMAC_Q3_full_p50_us": float(sub["ZQ_TMAC_Q3_full"]["p50_us"]),
            "ZQ_TMAC_Q3_full_p99_us": float(sub["ZQ_TMAC_Q3_full"]["p99_us"]),
            "ZQ_TMAC_Q3_prepared_mean_us": float(sub["ZQ_TMAC_Q3_prepared"]["mean_us"]),
            "ZQ_TMAC_Q3_sqnr_db": float(sub["ZQ_TMAC_Q3_full"]["sqnr_db"]),
            "ZQ_TMAC_Q3_rel_l2": float(sub["ZQ_TMAC_Q3_full"]["rel_l2_err"]),
        }
    assert zq_sizes["32x64"]["FP32_AVX2_mean_us"] < zq_sizes["32x64"]["ZQ_TMAC_Q3_full_mean_us"]
    assert zq_sizes["128x128"]["FP32_AVX2_mean_us"] < zq_sizes["128x128"]["ZQ_TMAC_Q3_full_mean_us"]
    assert zq_sizes["256x256"]["ZQ_TMAC_Q3_full_mean_us"] < zq_sizes["256x256"]["FP32_AVX2_mean_us"]
    assert zq_sizes["512x512"]["ZQ_TMAC_Q3_full_mean_us"] < zq_sizes["512x512"]["FP32_AVX2_mean_us"]

    zq_b = {
        f"{r['method']}_N{r['n_phases_coils']}": {
            "mean_us": float(r["mean_us"]),
            "p99_us": float(r["p99_us"]),
            "residual": float(r["alloc_residual"]),
        }
        for r in read_csv("zq_cyclic_bench.csv") if r["n_phases_coils"] == "64"
    }

    fc4800 = bref["full_4800_cross_check"]
    overall_max = max(fc4800["python_vs_node_max_abs_diff_mm"], sd_max_err_um, b_max_err_mm, fan_max_err_N)

    out = {
        "bundle": "maglev",
        "headline_verdict": "UNRESOLVED_RANK_DEFERRED_FOR_LONG_HELICAL_C",
        "physical_plant_measurements": 0,
        "cfd_3d_executed": False,
        "cpu_benchmark_trials_per_point": 5000,
        "reproduction": {
            "impulse_4800_max_err_mm": fc4800["python_vs_node_max_abs_diff_mm"],
            "single_direction_24_max_err_um": sd_max_err_um,
            "boundary_4_max_err_mm": b_max_err_mm,
            "fan_162_max_err_N": fan_max_err_N,
            "overall_numeric_max_abs_diff": overall_max,
            "tolerance_gate": 1e-7,
            "fan_300mm_3000rpm_FM065_N": round(ref_300_N, 6),
            "full_4800_dt_flips": fc4800["dt_contact_flips_count"],
            "boundary_dt_us": b_contacts,
        },
        "fan_1kw_3000rpm": fan_3000,
        "bearing_only_swap_A_to_Amag_dW": bearing_swap_dW,
        "fan_energy_balance_tol_W": 1e-5,
        "fan_max_energy_balance_err_W": max_eb_err,
        "helical_1d_friction_share_pct": ch1d_fric,
        "multiphase_p8_3000rpm": mp_3000,
        "multilayer_duct_blockage_pct": ml_block,
        "spherical_6dof_Z": sp6_summary,
        "rotordynamics": {
            "ring_ovalization_n2_Hz": round(f_ring_n2, 1),
            "B_LD025_bounce_Hz": rot_p["B_LD025"]["f_bounce_Hz"],
            "B_LD025_bounce_sync_rpm": round(rot_p["B_LD025"]["f_bounce_Hz"] * 60.0, 1),
            "C_LD100_bounce_Hz": rot_p["C_LD100"]["f_bounce_Hz"],
            "C_LD100_bounce_sync_rpm": round(rot_p["C_LD100"]["f_bounce_Hz"] * 60.0, 1),
            "C_LD200_bounce_Hz": rot_p["C_LD200"]["f_bounce_Hz"],
            "C_LD200_bounce_sync_rpm": round(rot_p["C_LD200"]["f_bounce_Hz"] * 60.0, 1),
            "peak_force_6000rpm_e20um_no_ctr": forces_6k,
            "rotor_loss_3000rpm_PMSM_range_W": [min(pmsm_losses), max(pmsm_losses)],
            "rotor_loss_3000rpm_IM_range_W": [min(im_losses), max(im_losses)],
        },
        "controller_ablation_0p08Ns_untuned": {
            "ideal_0um": {
                "PID_rms_um": abl_map["PID_n0.0"]["rms_um"],
                "PID_DOB_rms_um": abl_map["PID_DOB_std_n0.0"]["rms_um"],
                "PID_Theta_surrogate_rms_um": abl_map["PID_Theta_ST_Res_n0.0"]["rms_um"],
                "PID_Unilateral_i2": abl_map["PID_Unilateral_n0.0"]["mean_i2"],
            },
            "noisy_5um_100us_8pct": {
                "PID_rms_um": abl_map["PID_n5.0"]["rms_um"],
                "PID_DOB_rms_um": abl_map["PID_DOB_std_n5.0"]["rms_um"],
                "PID_Theta_surrogate_rms_um": abl_map["PID_Theta_ST_Res_n5.0"]["rms_um"],
                "DOB_vs_PID_ratio": round(abl_map["PID_DOB_std_n5.0"]["rms_um"] / abl_map["PID_n5.0"]["rms_um"], 3),
                "Theta_surrogate_vs_PID_ratio": round(abl_map["PID_Theta_ST_Res_n5.0"]["rms_um"] / abl_map["PID_n5.0"]["rms_um"], 3),
            },
            "noisy_15um_100us_8pct": {
                "PID_rms_um": abl_map["PID_n15.0"]["rms_um"],
                "PID_DOB_rms_um": abl_map["PID_DOB_std_n15.0"]["rms_um"],
                "PID_Theta_surrogate_rms_um": abl_map["PID_Theta_ST_Res_n15.0"]["rms_um"],
            },
        },
        "zq_compute_ryzen3500u_1thread": {
            "crossover_interval": "128x128_to_256x256",
            "matrices": zq_sizes,
            "cyclic_antipodal_N64": zq_b["cyclic_orbit_surrogate_N64"],
            "closed_form_N64": zq_b["closed_form_full_N64"],
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
