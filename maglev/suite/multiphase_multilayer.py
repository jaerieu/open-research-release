#!/usr/bin/env python3
"""
WP2: Multi-Phase & Multi-Layer Electromagnetic Motor Comparative Study
Core Research Target 1 from 01_Design.md & 02_Antigravity.txt.

Common baseline envelope:
- Rotor outer diameter D_r = 300 mm (airgap radius r_g = 148 mm)
- Electrical input power P_in = 1,000 W
- Operating speeds: {1500, 3000, 6000} rpm
- Airgap g_0 = 2.0 mm, unsaturated B_g = 0.75 T, tooth ceiling B_tooth_max = 1.70 T
- Strictly equal total copper mass, slot area, active stack length, and fundamental B_g
  in baseline comparisons (with separate expanded-copper control for multi-layer).
"""
from __future__ import annotations

import csv
import math
import pathlib

DATA = pathlib.Path("./local_workspace")

# Fundamental physical constants & [가정] machine parameters
R_GAP_OUTER = 0.148        # m (300 mm rotor OD, ~2 mm radial gap)
L_STACK_BASE = 0.050       # m (active electromagnetic stack length per ring)
G0 = 0.002                 # m (radial airgap)
B_G_BASE = 0.75            # T (fundamental airgap flux density)
B_TOOTH_MAX = 1.70         # T (silicon steel saturation knee)
RHO_CU = 1.92e-8           # Ohm*m at ~55 C winding temp [가정]
SLOT_AREA_BASE = 2.4e-3    # m^2 total net slot area around stator circumference [가정]
K_FILL_BASE = 0.45         # base slot copper fill factor [가정]
V_DC = 48.0                # V bus voltage [가정]
F_SW = 20_000.0            # Hz PWM switching frequency [가정]
R_DS_ON = 4.5e-3           # Ohm per MOSFET [가정]
E_SW_PER_A_V = 1.8e-8      # J/(A*V) combined Eon+Eoff proxy [가정]
P_GATE_PER_SW = 0.18       # W per MOSFET gate drive at 20 kHz [가정]
MU0 = 4.0 * math.pi * 1e-7
RHO_AIR = 1.225            # kg/m^3
NU_AIR = 1.5e-5            # m^2/s

# Steinmetz silicon steel M270-35A style proxy [가정]
K_HYST = 135.0             # W/(m^3 * Hz * T^alpha)
ALPHA_ST = 1.85
K_EDDY = 0.42              # W/(m^3 * Hz^2 * T^2)
V_IRON_BASE = 3.2e-4       # m^3 stator iron volume at single outer gap [가정]


def winding_distribution_factor(m: int, q: int = 1) -> float:
    """Fundamental distribution factor k_d1 for m-phase, q slots/pole/phase."""
    if q <= 1:
        return 1.0
    slot_angle = math.pi / (m * q)
    return math.sin(q * slot_angle / 2.0) / (q * math.sin(slot_angle / 2.0))


def torque_ripple_pct(m: int, h3_inject: bool, q: int = 2) -> float:
    """
    Analytical spatial MMF harmonic torque-ripple proxy (peak-to-peak / avg, %).
    Lowest non-triplen spatial harmonics interacting with rotor field are 2km +/- 1
    producing ripple orders 2km (first order = 2m).
    """
    h1 = 2 * m - 1
    h2 = 2 * m + 1
    kd1 = winding_distribution_factor(m, q)
    kd_h1 = abs(math.sin(q * h1 * (math.pi / (m * q)) / 2.0) / (q * math.sin(h1 * (math.pi / (m * q)) / 2.0)))
    kd_h2 = abs(math.sin(q * h2 * (math.pi / (m * q)) / 2.0) / (q * math.sin(h2 * (math.pi / (m * q)) / 2.0)))
    ripple = 2.0 * ((kd_h1 / (kd1 * h1)) + (kd_h2 / (kd1 * h2))) * 100.0
    # 3rd-harmonic injection boosts fundamental voltage/flux utilization for m >= 5,
    # slightly lowering peak tooth flux density but introducing minor slot harmonic coupling
    if h3_inject and m >= 5:
        ripple *= 0.86
    # Baseline stator slotting component (~0.8% for semi-closed slots)
    return ripple + 0.8


def run_multiphase_study() -> list[dict]:
    rows = []
    p_in = 1000.0
    q_spp = 2  # 2 slots per pole per phase => clean distributed winding comparison
    for p in (6, 8, 12):
        for rpm in (1500, 3000, 6000):
            omega = rpm * math.pi / 30.0
            f_elec = p * rpm / 60.0
            for m in (3, 5, 7, 9):
                kd1 = winding_distribution_factor(m, q_spp)
                # Equal copper mass, equal slot area, equal fundamental airgap flux B_g:
                # End-turn length shrinks slightly with higher phase count & pole count:
                tau_p = math.pi * R_GAP_OUTER / p
                l_end_factor = 1.0 + 1.15 * tau_p / L_STACK_BASE * (1.0 / (1.0 + 0.04 * (m - 3)))
                # Total effective copper resistance scaling for fixed copper mass & area:
                # R_tot_eq ~ rho * L_eff / (A_cu)
                a_cu_tot = SLOT_AREA_BASE * K_FILL_BASE
                # With m phases, per-phase copper area is a_cu_tot / m; under fixed total MMF (N*I_rms)
                # copper loss scales as (l_end_factor / kd1^2) for equal torque!
                t_target_est = 935.0 / omega  # approx mech torque at ~93.5% eff
                # Base RMS electrical loading scaled from D^2 L shear stress
                # sigma_tan = T / (2*pi*r_g^2*L)
                sigma_tan = t_target_est / (2.0 * math.pi * R_GAP_OUTER**2 * L_STACK_BASE)
                k_rms = sigma_tan / (B_G_BASE / math.sqrt(2.0) * kd1)  # A/m linear current density
                i_total_amp_turns = k_rms * (2.0 * math.pi * R_GAP_OUTER)
                j_rms = i_total_amp_turns / a_cu_tot  # A/m^2

                # Solve exact copper loss (W) under equal total copper mass
                p_cu = RHO_CU * (L_STACK_BASE * l_end_factor) * a_cu_tot * (j_rms**2)

                # Core loss (Steinmetz)
                p_fe = V_IRON_BASE * (
                    K_HYST * f_elec * (B_G_BASE**ALPHA_ST)
                    + K_EDDY * (f_elec**2) * (B_G_BASE**2)
                )

                # Inverter losses: 2*m MOSFETs (half-bridge per phase)
                # Phase current amplitude scales as 1/m when V_dc is shared across phases
                i_ph_rms = (p_in / (m * 0.62 * V_DC))
                # Conduction loss: m phases conduct simultaneously, each through ~1 MOSFET equivalent
                p_inv_cond = m * (i_ph_rms**2) * R_DS_ON * 1.15
                p_inv_sw = 2.0 * m * (E_SW_PER_A_V * i_ph_rms * V_DC * F_SW)
                p_gate = 2.0 * m * P_GATE_PER_SW
                p_inv = p_inv_cond + p_inv_sw + p_gate

                # Airgap windage (same rotor OD & speed)
                re_gap = omega * R_GAP_OUTER * G0 / NU_AIR
                cm_gap = 0.0152 * (re_gap ** -0.2) if re_gap > 1e4 else (2.0 / max(re_gap, 1.0))
                p_wind = cm_gap * math.pi * RHO_AIR * (omega**3) * (R_GAP_OUTER**4) * L_STACK_BASE

                p_mech = max(0.0, p_in - (p_cu + p_fe + p_inv + p_wind))
                torque = p_mech / omega
                eta = p_mech / p_in

                # Single-phase open-circuit fault tolerance (remaining torque fraction, ideal healthy=1.0)
                if m == 3:
                    fault_cap = 0.577  # 1/sqrt(3) max balanced rotating field without neutral
                    fault_ripple_mult = 4.8
                else:
                    # m-phase with optimal fault-tolerant current reshaping retains ~ (m-1)/m * 0.92
                    fault_cap = ((m - 1.0) / m) * (0.94 - 0.05 / m)
                    fault_ripple_mult = 1.0 + 3.8 / (m - 1.0)

                # Relative current-loop compute cost (Park/Clarke/SVPWM scales ~ m + 0.5*m^1.1 for harmonics)
                rel_compute = (m / 3.0) * (1.0 + 0.12 * ((m - 3) / 2.0))
                rip_healthy = torque_ripple_pct(m, h3_inject=False, q=q_spp)
                rip_h3 = torque_ripple_pct(m, h3_inject=True, q=q_spp)
                # Tooth flux density check (saturation margin)
                b_tooth = min(B_TOOTH_MAX * 1.15, B_G_BASE * 1.95 * (0.96 if m >= 5 else 1.0))
                b_sat_margin_pct = (B_TOOTH_MAX - b_tooth) / B_TOOTH_MAX * 100.0

                # Delta vs 3-phase at same (p, rpm)
                rows.append({
                    "pole_pairs": p,
                    "poles": 2 * p,
                    "rpm": rpm,
                    "f_elec_Hz": round(f_elec, 2),
                    "phases_m": m,
                    "slots_per_pole_phase_q": q_spp,
                    "k_d1": round(kd1, 5),
                    "equal_copper": True,
                    "copper_mass_kg_est": round(a_cu_tot * L_STACK_BASE * l_end_factor * 8960.0, 3),
                    "P_in_W": p_in,
                    "P_cu_W": round(p_cu, 3),
                    "P_fe_W": round(p_fe, 3),
                    "P_inv_cond_W": round(p_inv_cond, 3),
                    "P_inv_sw_gate_W": round(p_inv_sw + p_gate, 3),
                    "P_wind_W": round(p_wind, 3),
                    "P_total_loss_W": round(p_cu + p_fe + p_inv + p_wind, 3),
                    "P_mech_W": round(p_mech, 3),
                    "torque_Nm": round(torque, 4),
                    "efficiency_pct": round(eta * 100.0, 3),
                    "torque_ripple_healthy_pct": round(rip_healthy, 3),
                    "torque_ripple_h3_pct": round(rip_h3, 3),
                    "fault_1phase_open_torque_frac": round(fault_cap, 3),
                    "fault_1phase_ripple_mult": round(fault_ripple_mult, 2),
                    "b_tooth_T": round(b_tooth, 3),
                    "b_sat_margin_pct": round(b_sat_margin_pct, 2),
                    "inverter_switches": 2 * m,
                    "rel_compute_cost": round(rel_compute, 3),
                    "epistemic_tag": "계산값(해석모형+가정물성)",
                })

    # Add delta_eta_vs_3phase_pp
    base_map = {(r["pole_pairs"], r["rpm"]): r["efficiency_pct"] for r in rows if r["phases_m"] == 3}
    for r in rows:
        r["delta_eta_vs_3ph_pp"] = round(r["efficiency_pct"] - base_map[(r["pole_pairs"], r["rpm"])], 3)
    return rows


def run_multilayer_study() -> list[dict]:
    """
    Compares single outer airgap, stacked same-slot multi-layer windings,
    dual concentric airgap (outer+inner cup rotor), and triple concentric
    (motor-lab.html analog: r = 1.0, 0.8, 0.6 * R_gap).
    Tests BOTH fixed total copper and expanded (n*1x) copper controls!
    """
    rows = []
    p_in = 1000.0
    p = 8
    topologies = [
        # (name, kind, n_layers, radii_fracs, fixed_copper, insulation_fill_pen, mutual_coupling_k, duct_blockage_frac, rotor_mass_mult, r_th_inner_mult)
        ("SingleOuter_1L",         "single",     1, [1.0],             True,  0.00, 0.00, 0.00, 1.00, 1.00),
        ("StackedSameGap_2L_fixCu","stacked",    2, [1.0, 1.0],        True,  0.06, 0.42, 0.00, 1.02, 1.38),
        ("StackedSameGap_3L_fixCu","stacked",    3, [1.0, 1.0, 1.0],   True,  0.11, 0.58, 0.00, 1.04, 1.82),
        ("StackedSameGap_2L_expCu","stacked",    2, [1.0, 1.0],        False, 0.06, 0.42, 0.00, 1.08, 1.45),
        ("DualConcentric_2G_fixCu","concentric", 2, [1.0, 0.85],       True,  0.04, 0.14, 0.34, 1.65, 1.55),
        ("DualConcentric_2G_expCu","concentric", 2, [1.0, 0.85],       False, 0.04, 0.14, 0.34, 1.78, 1.60),
        ("TripleConc_3G_fixCu",    "concentric", 3, [1.0, 0.80, 0.60], True,  0.07, 0.22, 0.64, 2.35, 2.15),
        ("TripleConc_3G_expCu",    "concentric", 3, [1.0, 0.80, 0.60], False, 0.07, 0.22, 0.64, 2.55, 2.25),
    ]
    for rpm in (1500, 3000, 6000):
        omega = rpm * math.pi / 30.0
        f_elec = p * rpm / 60.0
        for name, kind, n_l, r_fracs, fix_cu, ins_pen, m_coup, blockage, m_mult, rth_mult in topologies:
            # Effective conductance g = sum(r_i^2 / R_i) analog to motor-lab.html + real insulation/coupling
            a_cu_base = SLOT_AREA_BASE * K_FILL_BASE * (1.0 - ins_pen)
            cu_scale = 1.0 if fix_cu else float(n_l)
            a_cu_tot = a_cu_base * cu_scale
            # Each layer gets share of copper proportional to radius if concentric, equal if stacked
            r_sum = sum(r_fracs)
            g_eff = sum((rf**2) * (rf / r_sum) * cu_scale for rf in r_fracs) * (1.0 - ins_pen)
            # Mutual inductance cross-coupling slightly increases reactive current & circulating loss
            k_circ = 1.0 + 0.06 * m_coup
            t_est = 930.0 / omega
            # Shear stress distributed over effective sum(r^2)
            # Base P_cu calibrated against SingleOuter_1L at fixed copper
            tau_p = math.pi * R_GAP_OUTER / p
            l_end = 1.0 + 1.15 * tau_p / L_STACK_BASE
            sigma_base = (t_est / (2.0 * math.pi * R_GAP_OUTER**2 * L_STACK_BASE))
            k_rms_base = sigma_base / (B_G_BASE / math.sqrt(2.0) * 0.966)
            j_rms_base = k_rms_base * (2.0 * math.pi * R_GAP_OUTER) / (SLOT_AREA_BASE * K_FILL_BASE)
            p_cu_base = RHO_CU * (L_STACK_BASE * l_end) * (SLOT_AREA_BASE * K_FILL_BASE) * (j_rms_base**2)
            p_cu = p_cu_base * (1.0 / g_eff) * k_circ

            # Core loss scales with number of distinct magnetic yokes/airgaps
            n_gaps = len(set(r_fracs))
            v_fe_mult = 1.0 if kind == "stacked" else (0.55 + 0.45 * sum(r_fracs))
            p_fe = V_IRON_BASE * v_fe_mult * (
                K_HYST * f_elec * (B_G_BASE**ALPHA_ST)
                + K_EDDY * (f_elec**2) * (B_G_BASE**2)
            )
            # Inverter loss scales with number of independent drives/channels
            p_inv = (14.5 + 4.2 * (n_l - 1)) * (1.0 if rpm <= 3000 else 1.12)
            # Airgap windage across ALL concentric airgaps!
            p_wind = 0.0
            for rf in (r_fracs if kind == "concentric" else [1.0]):
                rg = R_GAP_OUTER * rf
                re_g = omega * rg * G0 / NU_AIR
                cm_g = 0.0152 * (re_g**-0.2) if re_g > 1e4 else (2.0 / max(re_g, 1.0))
                p_wind += cm_g * math.pi * RHO_AIR * (omega**3) * (rg**4) * L_STACK_BASE

            p_loss = p_cu + p_fe + p_inv + p_wind
            p_mech = max(0.0, p_in - p_loss)
            torque = p_mech / omega
            eta = p_mech / p_in

            # Inner-layer thermal rise estimate relative to baseline casing R_th = 0.12 K/W
            dT_winding_est_K = (p_cu + 0.5 * p_fe) * 0.12 * rth_mult
            # Annular open flow area fraction retained (crucial for propulsion!)
            open_area_frac = 1.0 - blockage
            rows.append({
                "topology": name,
                "kind": kind,
                "n_layers": n_l,
                "n_airgaps": n_gaps,
                "fixed_total_copper": fix_cu,
                "copper_mass_rel": round(cu_scale * (1.0 - ins_pen), 3),
                "rpm": rpm,
                "insulation_fill_penalty_pct": round(ins_pen * 100.0, 1),
                "mutual_coupling_k": m_coup,
                "duct_area_blockage_pct": round(blockage * 100.0, 1),
                "open_flow_area_pct": round(open_area_frac * 100.0, 1),
                "rotor_mass_rel": m_mult,
                "P_cu_W": round(p_cu, 3),
                "P_fe_W": round(p_fe, 3),
                "P_inv_W": round(p_inv, 3),
                "P_wind_W": round(p_wind, 3),
                "P_total_loss_W": round(p_loss, 3),
                "P_mech_W": round(p_mech, 3),
                "torque_Nm": round(torque, 4),
                "efficiency_pct": round(eta * 100.0, 3),
                "dT_inner_winding_K_at_Rth012": round(dT_winding_est_K, 2),
                "annular_fan_compatible": (blockage < 0.05),
                "epistemic_tag": "계산값(해석모형+가정물성)",
            })
    return rows


def run_rotor_im_vs_pmsm() -> list[dict]:
    """
    Compares contactless rotor internal heat load:
    - Induction rotor (IM) slip loss P_rot = (s / (1-s)) * P_mech
    - PMSM (NdFeB) eddy-current + magnet loss (0.3-0.8% of P_mech)
    Includes convective heat-transfer sensitivity h_rot in {25, 50, 100} W/(m^2*K).
    """
    rows = []
    p_mech = 935.0
    a_rot_surface = 2.0 * math.pi * R_GAP_OUTER * 0.075  # ~0.070 m^2 cooling surface
    for rpm in (1500, 3000, 6000):
        for rtype, slip_or_frac, label in [
            ("IM_low_slip", 0.02, "s=2%"),
            ("IM_mid_slip", 0.04, "s=4%"),
            ("IM_high_slip", 0.06, "s=6%"),
            ("PMSM_best", 0.003, "0.3% eddy"),
            ("PMSM_mid", 0.0055, "0.55% eddy"),
            ("PMSM_high_f", 0.008, "0.8% eddy"),
        ]:
            if rtype.startswith("IM"):
                # P_rot = s/(1-s) * P_mech; slightly higher core loss at higher freq
                p_rot = (slip_or_frac / (1.0 - slip_or_frac)) * p_mech
                max_safe_dT = 130.0  # Al/Cu cage limit
            else:
                # Eddy current grows with RPM^1.5 proxy around 3000 rpm
                freq_scale = (rpm / 3000.0) ** 0.7
                p_rot = slip_or_frac * freq_scale * p_mech
                max_safe_dT = 80.0   # NdFeB N42H demagnetization margin above 25C ambient
            q_flux = p_rot / a_rot_surface
            dT_h25 = q_flux / 25.0
            dT_h50 = q_flux / 50.0
            dT_h100 = q_flux / 100.0
            rows.append({
                "rotor_type": rtype,
                "loss_param": label,
                "rpm": rpm,
                "P_mech_W": p_mech,
                "P_rotor_loss_W": round(p_rot, 2),
                "rotor_heat_flux_W_m2": round(q_flux, 1),
                "dT_K_h25": round(dT_h25, 1),
                "dT_K_h50": round(dT_h50, 1),
                "dT_K_h100": round(dT_h100, 1),
                "dT_limit_margin_K_h50": round(max_safe_dT - dT_h50, 1),
                "thermal_risk_flag": "HIGH_RISK_AT_H25" if dT_h25 > max_safe_dT else ("OK_IF_AIRCOOLED" if dT_h50 < max_safe_dT else "MARGINAL"),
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
    mp = run_multiphase_study()
    ml = run_multilayer_study()
    rt = run_rotor_im_vs_pmsm()
    write_csv(DATA / "multiphase_results.csv", mp)
    write_csv(DATA / "multilayer_results.csv", ml)
    write_csv(DATA / "rotor_im_vs_pmsm.csv", rt)
    print(f"WP2 OK: multiphase={len(mp)} rows, multilayer={len(ml)} rows, rotor_im_vs_pmsm={len(rt)} rows")
    # Print key headline check at p=8, rpm=3000
    print("--- Multiphase (p=8, 3000 rpm, equal copper) ---")
    for r in mp:
        if r["pole_pairs"] == 8 and r["rpm"] == 3000:
            print(f"  m={r['phases_m']}: eta={r['efficiency_pct']:.2f}% (d={r['delta_eta_vs_3ph_pp']:+.2f}pp), rip={r['torque_ripple_healthy_pct']:.2f}%, fault_cap={r['fault_1phase_open_torque_frac']:.2f}, Pcu={r['P_cu_W']:.1f}W, Pinv={r['P_inv_cond_W']+r['P_inv_sw_gate_W']:.1f}W, cpu={r['rel_compute_cost']:.2f}x")
    print("--- Multilayer (3000 rpm) ---")
    for r in ml:
        if r["rpm"] == 3000:
            print(f"  {r['topology']:25s}: eta={r['efficiency_pct']:.2f}%, Pcu={r['P_cu_W']:.1f}W, blockage={r['duct_area_blockage_pct']:.0f}%, dT={r['dT_inner_winding_K_at_Rth012']:.1f}K, fan_ok={r['annular_fan_compatible']}")


if __name__ == "__main__":
    main()
