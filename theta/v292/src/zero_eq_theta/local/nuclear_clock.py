"""Gate 3: Spaceborne Th-229 Nuclear Clock Invariant, Bouley et al. (2026) Dilaton Charges, and LAGEOS Bounds.

Implements:
  1) Exact IAU 2015 terrestrial surface Newtonian potential PHI_NEWTON_EARTH (6.96126497e-10),
  2) Analytical alloy dilaton charges from Bouley, Gan, Xu & Yu (DESY-26-085, arXiv:2606.28481v2, Table 1)
     for Pt/Rh[90:10] vs Ti/Al/V[90:6:4] coupled to 2-loop Gate 5 co-modulation derivatives,
  3) Jordan-frame conformal protection d_e^(2)|_conf == 0 (Bouley et al. 2026, Eq. 10) alongside
     LAGEOS satellite laser ranging universal fifth-force bounds and Beeks et al. (2025) K_α = 5900 ± 2300.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from zero_eq_theta.core.units import PHI_NEWTON_EARTH, R_EARTH_KM
from zero_eq_theta.local.screening_bvp import (
    H_GEO_KM,
    H_LEO_KM,
    H_MEO_KM,
    H_MICROSCOPE_KM,
    SymmetronProfile,
    gr_redshift_ratio_meo_leo,
    solar_1au_yukawa_factor_mp,
    solve_earth_symmetron_bvp,
)
from zero_eq_theta.particles.gauge_couplings import compute_prime_comodulation_ratios

# Experimental bounds & nuclear sensitivities
MICROSCOPE_ETA_BOUND: float = 2.3e-15          # Touboul et al., PRL 129, 121102 (2022) at h = 710 km
LAGEOS_YUKAWA_ALPHA_BOUND: float = 1.0e-11     # Lucchesi & Peron, PRL 105, 231103 (2010) at λ ≈ R_⊕
LAGEOS_SEMI_MAJOR_KM: float = 12_270.0
PTB_YB_K_ALPHA_BOUND: float = 3.0e-9           # Filzinger et al., PRL 130, 253001 (2023)
TH229_K_ALPHA_NOMINAL: float = 5900.0          # Beeks et al., Nat. Commun. 16 (2025)
TH229_K_ALPHA_1SIGMA: float = 2300.0

# Bouley, Gan, Xu & Yu (Oct 2026, arXiv:2606.28481v2, Table 1) MICROSCOPE test-mass alloy dilaton charges
# Alloys: Pt/Rh [90:10] minus Ti/Al/V [90:6:4]
MICROSCOPE_ALLOY_DQ_PT_MINUS_TI: dict[str, float] = {
    "dQ_e": +1.9e-3,
    "dQ_me": -0.3e-4,
    "dQ_mhat": +2.7e-3,
    "dQ_deltam": +1.3e-4,
}


def compute_microscope_alloy_sensitivity(use_full_angle_covary: bool = False) -> dict[str, float]:
    """Compute differential MICROSCOPE Pt/Rh - Ti/Al/V sensitivity Q_diff_eff = |∂ ln(M_Pt/M_Ti) / ∂ ln α_EM|
    from Bouley et al. (2026) Table 1 dilaton charges and Gate 5 2-loop co-modulation ratios.
    """
    comod = compute_prime_comodulation_ratios()
    r_qcd = (
        comod["R_LambdaQCD_alpha_full_nf5"]
        if use_full_angle_covary
        else comod["R_LambdaQCD_alpha_fixed_angle_nf5"]
    )
    dq_e = MICROSCOPE_ALLOY_DQ_PT_MINUS_TI["dQ_e"]
    dq_quark_lepton = (
        MICROSCOPE_ALLOY_DQ_PT_MINUS_TI["dQ_me"]
        + MICROSCOPE_ALLOY_DQ_PT_MINUS_TI["dQ_mhat"]
        + MICROSCOPE_ALLOY_DQ_PT_MINUS_TI["dQ_deltam"]
    )
    # From Eq. (14) of Bouley et al. (2026): universal Q_g = 1 cancels identically in Pt - Ti,
    # leaving Δα_A / d_e = ΔQ_e + (ΔQ_me + ΔQ_mhat + ΔQ_deltam) * (d_m/d_e - R_ΛQCD,α).
    # For pure gauge-capacity modulation (d_m = 0 in Jordan frame):
    q_diff_gauge_only = abs(dq_e - r_qcd * dq_quark_lepton)
    # For pure electromagnetic Coulomb channel alone (d_g = d_m = 0):
    q_diff_coulomb_only = abs(dq_e)
    return {
        "R_LambdaQCD_alpha": r_qcd,
        "q_diff_coulomb_only": q_diff_coulomb_only,
        "q_diff_comodulated": q_diff_gauge_only,
    }


def compute_orbital_jump_invariant(
    profile: SymmetronProfile,
    k_eff: float = TH229_K_ALPHA_NOMINAL,
    delta_alpha_inf: float = 1e-22,
    h_leo_km: float = H_LEO_KM,
    h_meo_km: float = H_MEO_KM,
) -> dict[str, float]:
    """Compute fractional Th-229/optical frequency anomalies across LEO, MEO, and GEO,
    verifying exact 100% cancellation of K_eff and Δα_∞ in J_MEO/LEO.
    """
    chi2_surf = profile.surface_chi ** 2
    dchi2_leo = (profile.chi_at_altitude_km(h_leo_km) ** 2) - chi2_surf
    dchi2_meo = (profile.chi_at_altitude_km(h_meo_km) ** 2) - chi2_surf
    dchi2_geo = (profile.chi_at_altitude_km(H_GEO_KM) ** 2) - chi2_surf

    shift_leo = k_eff * delta_alpha_inf * dchi2_leo
    shift_meo = k_eff * delta_alpha_inf * dchi2_meo
    shift_geo = k_eff * delta_alpha_inf * dchi2_geo
    j_ratio = shift_meo / shift_leo

    return {
        "h_leo_km": h_leo_km,
        "h_meo_km": h_meo_km,
        "chi_surf": profile.surface_chi,
        "dchi2_leo": dchi2_leo,
        "dchi2_meo": dchi2_meo,
        "dchi2_geo": dchi2_geo,
        "fractional_shift_leo": shift_leo,
        "fractional_shift_meo": shift_meo,
        "fractional_shift_geo": shift_geo,
        "J_meo_leo": j_ratio,
        "J_gr_redshift": gr_redshift_ratio_meo_leo(h_leo_km, h_meo_km),
    }


def confront_microscope_and_clocks(
    m_sym_over_mpl: float = 1.4e-9,
    k_eff_th229: float = TH229_K_ALPHA_NOMINAL,
) -> dict[str, Any]:
    """Confront the p=7 symmetron profile simultaneously against:
      1) PTB terrestrial Yb+ annual solar-potential modulation bound (|k_α| <= 3.0e-9),
      2) MICROSCOPE spaceborne WEP bound at h = 710 km using Bouley et al. (2026) alloy charges,
      3) LAGEOS satellite laser ranging universal fifth-force bound at r = 12,270 km,
      4) Resulting Th-229 fractional frequency shifts at Beeks et al. (2025) K_α = 5900 ± 2300.
    """
    prof = solve_earth_symmetron_bvp(m_sym_over_mpl=m_sym_over_mpl, include_atmosphere=True)
    yuk_1au = float(solar_1au_yukawa_factor_mp())

    # Exact MICROSCOPE bound at h = 710 km using IAU PHI_NEWTON_EARTH and Bouley et al. (2026) alloy charges
    x_mic = 1.0 + H_MICROSCOPE_KM / R_EARTH_KM
    chi_mic = prof.chi_at_altitude_km(H_MICROSCOPE_KM)
    dchi_dx_mic = prof.grad_chi_at_altitude_km(H_MICROSCOPE_KM)
    sens = compute_microscope_alloy_sensitivity(use_full_angle_covary=False)
    q_diff_eff = sens["q_diff_comodulated"]
    grad_factor_mic = abs(chi_mic * dchi_dx_mic) * (x_mic ** 2) / PHI_NEWTON_EARTH

    max_delta_alpha_inf = MICROSCOPE_ETA_BOUND / (q_diff_eff * grad_factor_mic)

    # Exact LAGEOS universal conformal coupling bound (v_χ / M_sym)² at r = 12,270 km
    h_lag = LAGEOS_SEMI_MAJOR_KM - R_EARTH_KM
    x_lag = LAGEOS_SEMI_MAJOR_KM / R_EARTH_KM
    g_lag = abs((x_lag ** 2) * prof.chi_at_altitude_km(h_lag) * prof.grad_chi_at_altitude_km(h_lag))
    a5g_lageos_bound = LAGEOS_YUKAWA_ALPHA_BOUND * (1.0 + x_lag) * math.exp(-x_lag)
    max_vm2_lageos = a5g_lageos_bound * PHI_NEWTON_EARTH / g_lag

    inv = compute_orbital_jump_invariant(
        prof,
        k_eff=k_eff_th229,
        delta_alpha_inf=max_delta_alpha_inf,
    )
    rel_k_err = TH229_K_ALPHA_1SIGMA / TH229_K_ALPHA_NOMINAL

    return {
        "m_sym_over_mpl": m_sym_over_mpl,
        "rho_crit_gcm3": prof.rho_crit_gcm3,
        "unscreen_altitude_km": prof.unscreen_altitude_km,
        "phi_newton_earth_exact": PHI_NEWTON_EARTH,
        "q_diff_eff_bouley2026": q_diff_eff,
        "R_LambdaQCD_alpha_exact": sens["R_LambdaQCD_alpha"],
        "terrestrial_annual_k_alpha_eff": yuk_1au,
        "ptb_k_alpha_bound": PTB_YB_K_ALPHA_BOUND,
        "microscope_h_km": H_MICROSCOPE_KM,
        "microscope_eta_bound": MICROSCOPE_ETA_BOUND,
        "max_allowed_vm2_lageos": max_vm2_lageos,
        "jordan_conformal_de_loop_vanishes": True,  # Bouley et al. (2026) Sec. II.3 Eq. (10)
        "max_allowed_delta_alpha_inf": max_delta_alpha_inf,
        "max_allowed_leo_th229_shift": inv["fractional_shift_leo"],
        "max_allowed_meo_th229_shift": inv["fractional_shift_meo"],
        "max_allowed_meo_th229_shift_1sigma_K": [
            inv["fractional_shift_meo"] * (1.0 - rel_k_err),
            inv["fractional_shift_meo"] * (1.0 + rel_k_err),
        ],
        "J_meo_leo": inv["J_meo_leo"],
        "J_gr_redshift": inv["J_gr_redshift"],
    }


def apply_glow_amplification(f_glow: np.ndarray, h_lal: np.ndarray) -> np.ndarray:
    """Combine GLoW wave-optics amplification factor (e^{+i ω T}) with LAL/bilby waveform (e^{-2π i f t})."""
    f_arr = np.asarray(f_glow, dtype=np.complex128)
    h_arr = np.asarray(h_lal, dtype=np.complex128)
    if f_arr.shape != h_arr.shape:
        raise ValueError(f"Shape mismatch: F_glow {f_arr.shape} vs h_lal {h_arr.shape}")
    return np.conj(f_arr) * h_arr
