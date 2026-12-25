"""Track C-2 & Track C-3 Exploratory Modules: Freeze-Out Inflation and Riemann Scattering Operator.

Implements:
  - Freeze-out primordial tilt and tensor ratio across ΔS_{7->5} = S_4 - S_3 with exact vacuum_mass_scale_ev,
  - Lax-Phillips / Pavlov-Faddeev modular cusp scattering reformulation (explicitly marked non-deductive).
"""

from __future__ import annotations

import math
from typing import Any

import mpmath as mp
import sympy as sp

from zero_eq_theta.core.primes import prime_adjoint_capacity
from zero_eq_theta.core.units import M_PL_REDUCED_GEV, vacuum_mass_scale_ev

PLANCK_NS_OBS: tuple[float, float] = (0.9649, 0.0042)
ACT_DR6_PURE_NS_OBS: tuple[float, float] = (0.9666, 0.0076)
EVOLVING_DE_PLANCK_DESI_NS_OBS: tuple[float, float] = (0.9638, 0.0038)
BICEP_KECK_R_UPPER: float = 0.036
FIRAS_MU_UPPER: float = 9.0e-5


def evaluate_freezeout_inflation(h_cosmo: float = 0.68403503, omega_theta0: float = 0.68346630) -> dict[str, Any]:
    """Evaluate Track C-2 evanescent channel freeze-out inflation across ΔS_{7->5} = S_4 - S_3."""
    s3 = prime_adjoint_capacity(5)
    s4 = prime_adjoint_capacity(7)
    delta_s = s4 - s3

    n_s = 1.0 - (2.0 / delta_s) - 1.5 / (delta_s * delta_s)
    r_tensor = 12.0 / (delta_s * delta_s)

    a_s = 2.1005e-9
    rho_i_quarter_gev = ((1.5 * (math.pi ** 2) * a_s * r_tensor) ** 0.25) * M_PL_REDUCED_GEV

    m_theta_gev = vacuum_mass_scale_ev(h=h_cosmo, omega_theta0=omega_theta0) * 1.0e-9
    present_radiation_suppression = (m_theta_gev / rho_i_quarter_gev) ** 4

    ns_z_score = (n_s - PLANCK_NS_OBS[0]) / PLANCK_NS_OBS[1]
    act_pure_z = (n_s - ACT_DR6_PURE_NS_OBS[0]) / ACT_DR6_PURE_NS_OBS[1]
    evol_de_z = (n_s - EVOLVING_DE_PLANCK_DESI_NS_OBS[0]) / EVOLVING_DE_PLANCK_DESI_NS_OBS[1]

    return {
        "status": "exploratory_track_c2",
        "S_3": s3,
        "S_4": s4,
        "delta_S_7_to_5": delta_s,
        "n_s": n_s,
        "one_minus_ns_horizon_rate": 1.0 - n_s,
        "r_tensor": r_tensor,
        "m_theta_vacuum_gev_exact": m_theta_gev,
        "rho_I_quarter_gev": rho_i_quarter_gev,
        "present_radiation_suppression": present_radiation_suppression,
        "planck_ns_z_score": ns_z_score,
        "act_dr6_pure_ns_z_score": act_pure_z,
        "evolving_de_planck_desi_ns_z_score": evol_de_z,
        "passes_planck_1sigma": abs(ns_z_score) < 1.0,
        "passes_bicep_keck": r_tensor < BICEP_KECK_R_UPPER,
        "passes_firas": present_radiation_suppression < FIRAS_MU_UPPER,
    }


def completed_riemann_xi_mp(z: mp.mpc, dps: int = 50) -> mp.mpc:
    """Completed Riemann xi function ξ_R(z) = (1/2) z (z - 1) π^(-z/2) Γ(z/2) ζ(z)."""
    mp.mp.dps = dps
    z_c = mp.mpc(z)
    return mp.mpf("0.5") * z_c * (z_c - 1) * mp.power(mp.pi, -z_c / 2) * mp.gamma(z_c / 2) * mp.zeta(z_c)


def verify_riemann_modular_scattering_reformulation(num_zeros: int = 5, dps: int = 50) -> dict[str, Any]:
    """Verify Track C-3 Lax-Phillips / Pavlov-Faddeev modular cusp scattering identities."""
    mp.mp.dps = dps

    x = sp.Symbol("x", positive=True)
    sigma, tau = sp.symbols("sigma tau", real=True)
    s_sym = sigma + sp.I * tau
    psi = x ** (-s_sym)
    d_psi = -sp.I * (x * sp.diff(psi, x) + sp.Rational(1, 2) * psi)
    eig_ratio = sp.simplify(d_psi / psi)
    imag_part_eig = sp.simplify(sp.im(eig_ratio) - (sigma - sp.Rational(1, 2)))

    unitarity_max_err = mp.mpf("0")
    symmetry_max_err = mp.mpf("0")
    for k_val in [mp.mpf("1.7"), mp.mpf("5.3"), mp.mpf("11.9")]:
        s_line = mp.mpc(mp.mpf("0.5"), k_val)
        num = completed_riemann_xi_mp(2 * s_line - 1, dps=dps)
        den = completed_riemann_xi_mp(2 * s_line, dps=dps)
        phi_val = num / den
        unitarity_max_err = max(unitarity_max_err, abs(abs(phi_val) - 1))

        z_test = mp.mpc("0.37", str(k_val))
        symmetry_max_err = max(
            symmetry_max_err,
            abs(completed_riemann_xi_mp(z_test, dps=dps) - completed_riemann_xi_mp(1 - z_test, dps=dps)),
        )

    max_pole_den_residual = mp.mpf("0")
    max_horocycle_deviation = mp.mpf("0")
    sampled_resonances: list[dict[str, float]] = []
    for n in range(1, num_zeros + 1):
        rho_n = mp.zetazero(n)
        s_n = rho_n / 2
        gamma_n = mp.mpf("0.5") - mp.re(s_n)
        e_n = 2 * mp.im(s_n)
        den_at_pole = abs(completed_riemann_xi_mp(2 * s_n, dps=dps))
        max_pole_den_residual = max(max_pole_den_residual, den_at_pole)
        max_horocycle_deviation = max(max_horocycle_deviation, abs(gamma_n - mp.mpf("0.25")))
        sampled_resonances.append({
            "n": n,
            "E_n": float(e_n),
            "gamma_n": float(gamma_n),
        })

    e_sym = sp.Symbol("E", positive=True)
    n_smooth = (e_sym / (2 * sp.pi)) * sp.log(e_sym / (2 * sp.pi * sp.E)) + 1
    dn_de_residual = sp.simplify(sp.diff(n_smooth, e_sym) - sp.log(e_sym / (2 * sp.pi)) / (2 * sp.pi))

    return {
        "status": "exploratory_operator_reformulation_only",
        "is_deductive_rh_proof": False,
        "open_mathematical_boundary": "Global Weil positivity (gamma_n >= 1/4 on H_perp) requires independent analytic proof.",
        "dilation_imag_residual_is_zero": bool(imag_part_eig == 0),
        "phase_space_density_residual_is_zero": bool(dn_de_residual == 0),
        "unitarity_max_err": float(unitarity_max_err),
        "xi_symmetry_max_err": float(symmetry_max_err),
        "max_pole_den_residual": float(max_pole_den_residual),
        "max_horocycle_deviation": float(max_horocycle_deviation),
        "sampled_resonances": sampled_resonances,
    }
