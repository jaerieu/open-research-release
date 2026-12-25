"""Observational Confrontation: DESI DR2 BAO + Planck PR4 CMB + CAMB Boltzmann σ_8 + Weak Lensing.

Implements:
  1) Exact Stefan-Boltzmann + Fermi-Dirac radiation density from core.units.radiation_omega_r0_h2(),
  2) Exact CAMB Boltzmann linear σ_8(z=0) (using freeze-out tilt n_s = 0.96298853) at each model optimum
     alongside three physical weak-lensing observables,
  3) Zero-extra-parameter deductive anchor ξ_0^(hor) = 1 - n_s = 0.03701147 alongside nominal ξ_0 = 0.045
     and free-ξ_0 profile optimization.
"""

from __future__ import annotations

import math
from typing import Any

import camb
import numpy as np
from scipy.optimize import minimize

from zero_eq_theta.core.primes import prime_adjoint_capacity
from zero_eq_theta.core.units import radiation_omega_r0_h2, vacuum_mass_scale_ev
from zero_eq_theta.macro.cosmo_model_v import (
    ModelVParams,
    compute_linear_growth_s8,
    deductive_xi0_anchors,
    solve_model_v_background,
)

# Official DESI DR2 BAO measurements (Table II of Abdul-Karim et al., Phys. Rev. D 112, 083515, 2025; arXiv:2503.14738v3)
DESI_DR2_BAO_DATA: list[dict[str, Any]] = [
    {"tracer": "BGS",       "z_eff": 0.295, "type": "DV", "DV_rd": 7.942,  "err_DV": 0.075},
    {"tracer": "LRG1",      "z_eff": 0.510, "type": "2D", "DM_rd": 13.588, "err_DM": 0.167, "DH_rd": 21.863, "err_DH": 0.425, "r_MH": -0.459},
    {"tracer": "LRG2",      "z_eff": 0.706, "type": "2D", "DM_rd": 17.351, "err_DM": 0.177, "DH_rd": 19.455, "err_DH": 0.330, "r_MH": -0.404},
    {"tracer": "LRG3+ELG1", "z_eff": 0.934, "type": "2D", "DM_rd": 21.576, "err_DM": 0.152, "DH_rd": 17.641, "err_DH": 0.193, "r_MH": -0.416},
    {"tracer": "ELG2",      "z_eff": 1.321, "type": "2D", "DM_rd": 27.601, "err_DM": 0.318, "DH_rd": 14.176, "err_DH": 0.221, "r_MH": -0.434},
    {"tracer": "QSO",       "z_eff": 1.484, "type": "2D", "DM_rd": 30.512, "err_DM": 0.760, "DH_rd": 12.817, "err_DH": 0.516, "r_MH": -0.500},
    {"tracer": "Lya",       "z_eff": 2.330, "type": "2D", "DM_rd": 38.988, "err_DM": 0.531, "DH_rd": 8.632,  "err_DH": 0.101, "r_MH": -0.431},
]

# Official Planck PR4 (CamSpec) compressed early-Universe CMB Gaussian prior (Appendix A, Eq. A1-A2 of arXiv:2503.14738v3)
CMB_MEAN_PR4 = np.array([0.01041, 0.02223, 0.14208], dtype=np.float64)
CMB_COV_PR4 = 1e-9 * np.array(
    [
        [0.006621, 0.12444, -1.1929],
        [0.12444,  21.344,  -94.001],
        [-1.1929,  -94.001, 1488.4],
    ],
    dtype=np.float64,
)
CMB_INV_COV_PR4 = np.linalg.inv(CMB_COV_PR4)

DES_Y6_S8_MEAN = 0.789
DES_Y6_S8_ERR = 0.012
PLANCK_LCDM_S8_REF = 0.832


def _camb_early_universe_calibration() -> dict[str, float]:
    """Use CAMB at the Planck PR4 fiducial early-universe point (ω_b=0.02223, ω_bc=0.14208, ∑m_ν=0.06 eV)
    to extract exact recombination z_*, r_*, r_d, exact CAMB ω_ν, and Stefan-Boltzmann ω_r.
    """
    pars = camb.CAMBparams()
    h_fid = 0.6736
    pars.set_cosmology(
        H0=100.0 * h_fid,
        ombh2=0.02223,
        omch2=0.14208 - 0.02223,
        mnu=0.06,
        omk=0.0,
        TCMB=2.7255,
    )
    bg_camb = camb.get_background(pars)
    derived = bg_camb.get_derived_params()
    omega_nu_exact = float(pars.omnuh2)
    rad = radiation_omega_r0_h2(t_cmb_k=2.7255, n_eff=3.044)
    return {
        "z_star": float(derived["zstar"]),
        "r_star_fid": float(derived["rstar"]),
        "r_d_fid": float(derived["rdrag"]),
        "omega_nu": omega_nu_exact,
        "omega_gamma_neff": rad["omega_r_h2"],
    }


_EARLY_CALIB: dict[str, float] | None = None


def get_early_calibration() -> dict[str, float]:
    global _EARLY_CALIB
    if _EARLY_CALIB is None:
        _EARLY_CALIB = _camb_early_universe_calibration()
    return _EARLY_CALIB


def camb_exact_lcdm_s8_baseline(h_val: float, ob_h2: float, obc_early: float, mnu_ev: float = 0.06) -> float:
    """Compute exact CAMB Boltzmann linear S_8(z=0) for the early-universe matched ΛCDM reference."""
    s3 = prime_adjoint_capacity(5)
    s4 = prime_adjoint_capacity(7)
    ds = s4 - s3
    ns_0theta = 1.0 - 2.0 / ds - 1.5 / (ds * ds)

    pars = camb.CAMBparams()
    pars.set_cosmology(
        H0=100.0 * h_val,
        ombh2=ob_h2,
        omch2=max(obc_early - ob_h2, 0.05),
        mnu=mnu_ev,
        omk=0.0,
        TCMB=2.7255,
    )
    pars.InitPower.set_params(As=2.1005e-9, ns=ns_0theta)
    pars.set_matter_power(redshifts=[0.0], kmax=2.0)
    res = camb.get_results(pars)
    sig8_0 = float(res.get_sigma8_0())
    om_early = (obc_early + float(pars.omnuh2)) / (h_val ** 2)
    return float(sig8_0 * math.sqrt(om_early / 0.3))


def sound_horizons_mpc(omega_b: float, omega_bc_early: float) -> tuple[float, float, float]:
    """Precision CAMB-calibrated early-universe sound horizons (r_d, r_*, z_*)."""
    cal = get_early_calibration()
    om_early = omega_bc_early + cal["omega_nu"]
    om_fid = 0.14208 + cal["omega_nu"]
    scale = ((om_early / om_fid) ** (-0.251)) * ((omega_b / 0.02223) ** (-0.128))
    g1 = 0.0783 * (omega_b ** (-0.238)) / (1.0 + 39.5 * (omega_b ** 0.763))
    g2 = 0.560 / (1.0 + 21.1 * (omega_b ** 1.81))
    z_star_hs = 1048.0 * (1.0 + 0.00124 * (omega_b ** (-0.738))) * (1.0 + g1 * (om_early ** g2))
    g1_0 = 0.0783 * (0.02223 ** (-0.238)) / (1.0 + 39.5 * (0.02223 ** 0.763))
    g2_0 = 0.560 / (1.0 + 21.1 * (0.02223 ** 1.81))
    z_star_hs0 = 1048.0 * (1.0 + 0.00124 * (0.02223 ** (-0.738))) * (1.0 + g1_0 * (om_fid ** g2_0))
    z_star = cal["z_star"] + (z_star_hs - z_star_hs0)
    return cal["r_d_fid"] * scale, cal["r_star_fid"] * scale, z_star


def chi2_desi_bao(bg, r_d_mpc: float) -> tuple[float, list[dict[str, float | str]]]:
    """Compute exact 13-point DESI DR2 BAO χ² including 2x2 (D_M/r_d, D_H/r_d) off-diagonal correlations."""
    chi2_sum = 0.0
    residuals: list[dict[str, float | str]] = []

    for row in DESI_DR2_BAO_DATA:
        z = float(row["z_eff"])
        d = bg.distances_mpc(z)
        if row["type"] == "DV":
            pred_dv = d["D_V"] / r_d_mpc
            diff = pred_dv - float(row["DV_rd"])
            err = float(row["err_DV"])
            c2 = (diff / err) ** 2
            chi2_sum += c2
            residuals.append({
                "tracer": str(row["tracer"]),
                "z_eff": z,
                "obs_DV_rd": float(row["DV_rd"]),
                "err_DV_rd": err,
                "pred_DV_rd": pred_dv,
                "chi2_bin": c2,
            })
        else:
            pred_dm = d["D_M"] / r_d_mpc
            pred_dh = d["D_H"] / r_d_mpc
            s_m = float(row["err_DM"])
            s_h = float(row["err_DH"])
            r_mh = float(row["r_MH"])
            dm_diff = pred_dm - float(row["DM_rd"])
            dh_diff = pred_dh - float(row["DH_rd"])
            inv_det = 1.0 / (1.0 - r_mh ** 2)
            c2 = inv_det * (
                (dm_diff / s_m) ** 2
                - 2.0 * r_mh * (dm_diff / s_m) * (dh_diff / s_h)
                + (dh_diff / s_h) ** 2
            )
            chi2_sum += c2
            pred_dv = (z * (pred_dm ** 2) * pred_dh) ** (1.0 / 3.0)
            obs_dv = (z * (float(row["DM_rd"]) ** 2) * float(row["DH_rd"])) ** (1.0 / 3.0)
            residuals.append({
                "tracer": str(row["tracer"]),
                "z_eff": z,
                "obs_DM_rd": float(row["DM_rd"]),
                "err_DM_rd": s_m,
                "pred_DM_rd": pred_dm,
                "obs_DH_rd": float(row["DH_rd"]),
                "err_DH_rd": s_h,
                "pred_DH_rd": pred_dh,
                "obs_DV_rd": obs_dv,
                "pred_DV_rd": pred_dv,
                "chi2_bin": c2,
            })

    return float(chi2_sum), residuals


def evaluate_desi_cmb_confrontation(use_camb_exact_s8_at_optima: bool = True) -> dict[str, Any]:
    """Run head-to-head confrontation of Flat ΛCDM vs 0 = Θ Model V (including deductive ξ_0 = 1 - n_s)."""
    cal = get_early_calibration()
    xi_deductive = deductive_xi0_anchors()["uv_ir_horizon_duality_1_minus_ns"]

    def loss_desi_only_lcdm(theta: np.ndarray) -> float:
        om0, hrd = float(theta[0]), float(theta[1])
        if not (0.15 < om0 < 0.50 and 85.0 < hrd < 115.0):
            return 1e9
        h_val = 0.68
        p = ModelVParams(xi0=0.0, omega_m0=om0, omega_r0=cal["omega_gamma_neff"] / (h_val ** 2), h=h_val)
        bg = solve_model_v_background(p, z_max=3.0, n_future=None, compute_pole=False, rtol=1e-9, atol=1e-11)
        c2, _ = chi2_desi_bao(bg, r_d_mpc=hrd / h_val)
        return c2

    res_desi_lcdm = minimize(
        loss_desi_only_lcdm,
        x0=np.array([0.2975, 101.54]),
        method="Nelder-Mead",
        options={"xatol": 1e-6, "fatol": 1e-6},
    )

    def fast_joint_loss(om0: float, h_val: float, ob_h2: float, xi0: float, include_s8: bool = True) -> float:
        if not (0.20 < om0 < 0.45 and 0.58 < h_val < 0.78 and 0.019 < ob_h2 < 0.025 and 0.0 <= xi0 <= 0.15):
            return 1e9
        or0 = cal["omega_gamma_neff"] / (h_val ** 2)
        p = ModelVParams(xi0=xi0, omega_m0=om0, omega_b0=ob_h2 / (h_val ** 2), omega_r0=or0, h=h_val)
        bg = solve_model_v_background(p, z_max=1150.0, n_future=None, compute_pole=False, rtol=1e-9, atol=1e-11)
        fm_early = bg.at_z(1090.0)["f_m"]
        obc_early = fm_early * (h_val ** 2) - cal["omega_nu"]
        if obc_early <= 0.05:
            return 1e9
        r_d, r_star, z_star = sound_horizons_mpc(ob_h2, obc_early)
        dm_star = bg.distances_mpc(z_star)["D_M"]
        theta_star = r_star / dm_star
        cmb_vec = np.array([theta_star, ob_h2, obc_early]) - CMB_MEAN_PR4
        chi2_cmb = float(cmb_vec @ CMB_INV_COV_PR4 @ cmb_vec)
        chi2_bao, _ = chi2_desi_bao(bg, r_d_mpc=r_d)
        if not include_s8:
            return chi2_bao + chi2_cmb
        s8_lcdm_equiv = PLANCK_LCDM_S8_REF * math.sqrt(fm_early / 0.315) * ((obc_early / 0.14208) ** 0.35)
        s8_approx = s8_lcdm_equiv * (1.0 - 0.996 * xi0)
        chi2_s8 = ((s8_approx - DES_Y6_S8_MEAN) / DES_Y6_S8_ERR) ** 2
        return chi2_bao + chi2_cmb + chi2_s8

    def full_point_report(om0: float, h_val: float, ob_h2: float, xi0: float) -> dict[str, Any]:
        or0 = cal["omega_gamma_neff"] / (h_val ** 2)
        p = ModelVParams(xi0=xi0, omega_m0=om0, omega_b0=ob_h2 / (h_val ** 2), omega_r0=or0, h=h_val)
        bg = solve_model_v_background(p, z_max=1150.0, n_future=1.0)
        fm_early = bg.at_z(1090.0)["f_m"]
        obc_early = fm_early * (h_val ** 2) - cal["omega_nu"]
        r_d, r_star, z_star = sound_horizons_mpc(ob_h2, obc_early)
        dm_star = bg.distances_mpc(z_star)["D_M"]
        theta_star = r_star / dm_star
        cmb_vec = np.array([theta_star, ob_h2, obc_early]) - CMB_MEAN_PR4
        chi2_cmb = float(cmb_vec @ CMB_INV_COV_PR4 @ cmb_vec)
        chi2_bao, bao_rows = chi2_desi_bao(bg, r_d_mpc=r_d)
        if use_camb_exact_s8_at_optima:
            s8_lcdm_equiv = camb_exact_lcdm_s8_baseline(h_val=h_val, ob_h2=ob_h2, obc_early=obc_early)
        else:
            s8_lcdm_equiv = PLANCK_LCDM_S8_REF * math.sqrt(fm_early / 0.315) * ((obc_early / 0.14208) ** 0.35)
        growth = compute_linear_growth_s8(
            xi0=xi0,
            omega_m0=om0,
            omega_b0=ob_h2 / (h_val ** 2),
            s8_lcdm_baseline=s8_lcdm_equiv,
        )
        s8_pred = growth["s8_diluted_tracer"]
        chi2_s8 = ((s8_pred - DES_Y6_S8_MEAN) / DES_Y6_S8_ERR) ** 2
        m_theta_mev = vacuum_mass_scale_ev(h=h_val, omega_theta0=p.omega_theta0) * 1.0e3
        return {
            "omega_m0": om0,
            "f_m_recomb": fm_early,
            "h": h_val,
            "H0": 100.0 * h_val,
            "omega_b": ob_h2,
            "omega_bc_early": obc_early,
            "xi0": xi0,
            "m_theta_vacuum_meV": m_theta_mev,
            "r_d_mpc": r_d,
            "theta_star_100": 100.0 * theta_star,
            "s8_lcdm_equiv": s8_lcdm_equiv,
            "s8_pred": s8_pred,
            "s8_literal_z0": growth["s8_literal_z0"],
            "kids_Sigma8_alpha058": growth["kids_Sigma8_alpha058"],
            "s8_weyl_shear": growth["s8_weyl_shear"],
            "f_peculiar_vel_z0": growth["f_peculiar_vel_z0_model_v"],
            "frac_shift_s8": growth["frac_shift_s8"],
            "chi2_bao": chi2_bao,
            "chi2_cmb": chi2_cmb,
            "chi2_bao_cmb": chi2_bao + chi2_cmb,
            "chi2_s8": chi2_s8,
            "chi2_total": chi2_bao + chi2_cmb + chi2_s8,
            "bao_rows": bao_rows,
        }

    res_j_lcdm_baocmb = minimize(
        lambda x: fast_joint_loss(float(x[0]), float(x[1]), float(x[2]), 0.0, include_s8=False),
        x0=np.array([0.300, 0.685, 0.0224]),
        method="Nelder-Mead",
        options={"xatol": 1e-6, "fatol": 1e-6},
    )
    best_lcdm_baocmb = full_point_report(float(res_j_lcdm_baocmb.x[0]), float(res_j_lcdm_baocmb.x[1]), float(res_j_lcdm_baocmb.x[2]), 0.0)

    res_j_lcdm_all = minimize(
        lambda x: fast_joint_loss(float(x[0]), float(x[1]), float(x[2]), 0.0, include_s8=True),
        x0=np.array([0.299, 0.686, 0.0224]),
        method="Nelder-Mead",
        options={"xatol": 1e-6, "fatol": 1e-6},
    )
    best_lcdm_all = full_point_report(float(res_j_lcdm_all.x[0]), float(res_j_lcdm_all.x[1]), float(res_j_lcdm_all.x[2]), 0.0)

    res_j_mv_fixed = minimize(
        lambda x: fast_joint_loss(float(x[0]), float(x[1]), float(x[2]), 0.045, include_s8=True),
        x0=np.array([0.317, 0.682, 0.0224]),
        method="Nelder-Mead",
        options={"xatol": 1e-6, "fatol": 1e-6},
    )
    best_mv_xi045 = full_point_report(float(res_j_mv_fixed.x[0]), float(res_j_mv_fixed.x[1]), float(res_j_mv_fixed.x[2]), 0.045)

    res_j_mv_deductive = minimize(
        lambda x: fast_joint_loss(float(x[0]), float(x[1]), float(x[2]), xi_deductive, include_s8=True),
        x0=np.array([0.316, 0.683, 0.0223]),
        method="Nelder-Mead",
        options={"xatol": 1e-6, "fatol": 1e-6},
    )
    best_mv_deductive = full_point_report(
        float(res_j_mv_deductive.x[0]),
        float(res_j_mv_deductive.x[1]),
        float(res_j_mv_deductive.x[2]),
        xi_deductive,
    )

    res_j_mv_free = minimize(
        lambda x: fast_joint_loss(float(x[0]), float(x[1]), float(x[2]), float(x[3]), include_s8=True),
        x0=np.array([0.315, 0.682, 0.0224, 0.037]),
        method="Nelder-Mead",
        options={"xatol": 1e-6, "fatol": 1e-6},
    )
    best_mv_free = full_point_report(
        float(res_j_mv_free.x[0]),
        float(res_j_mv_free.x[1]),
        float(res_j_mv_free.x[2]),
        max(float(res_j_mv_free.x[3]), 0.0),
    )

    return {
        "desi_only_lcdm": {
            "omega_m0": float(res_desi_lcdm.x[0]),
            "hrd_mpc": float(res_desi_lcdm.x[1]),
            "chi2_min": float(res_desi_lcdm.fun),
        },
        "joint_desi_cmb_lcdm": best_lcdm_baocmb,
        "joint_all_lcdm": best_lcdm_all,
        "joint_desi_cmb_model_v": best_mv_xi045,
        "joint_deductive_uv_ir_model_v": best_mv_deductive,
        "joint_all_model_v_best": best_mv_free,
    }
