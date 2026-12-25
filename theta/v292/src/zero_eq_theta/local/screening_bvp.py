"""Gate 3: Parameter-Free p=7 Evanescent Screening BVP and Orbital Metrology Profiles (v2.8.1).

Implements the spherical nonlinear symmetron boundary-value problem with:
  1) Exact SSB vacuum mass m_vac = √2 μ_7 => λ_vac ≈ 2,102.9 km,
  2) Corrected natural-unit critical density ρ_crit = μ_7² M_sym² in g/cm³,
  3) Asymptotic Yukawa Robin outer boundary condition avoiding float64 underflow at large radii,
  4) Solid-Earth crust Robin matching + optional atmospheric density blanket profile.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import mpmath as mp
import numpy as np
from scipy.integrate import solve_bvp

from zero_eq_theta.core.units import (
    AU_KM,
    HBAR_C_EV_KM,
    LAMBDA_VAC_KM,
    M_VAC_7_EV,
    MU_7_EV,
    R_EARTH_KM,
    X0_EARTH_MU7,
    symmetron_critical_density_gcm3,
)

H_LEO_KM: float = 400.0
H_MICROSCOPE_KM: float = 710.0
H_MEO_KM: float = 20200.0
H_GEO_KM: float = 35786.0


@dataclass
class SymmetronProfile:
    """Solved spherical BVP profile χ̃(x) = χ(r) / v_χ parameterized smoothly via s = ln(1 + h / H_atm)."""

    m_sym_over_mpl: float
    rho_crit_gcm3: float
    include_atmosphere: bool
    converged: bool
    x_max: float
    s_max: float
    max_rms_residual: float
    surface_chi: float
    surface_slope: float
    unscreen_altitude_km: float
    sol: object

    def chi_at_altitude_km(self, h_km: float) -> float:
        x = 1.0 + h_km / R_EARTH_KM
        if x > self.x_max:
            c_end = float(self.sol(self.s_max)[0])
            return 1.0 - (1.0 - c_end) * (self.x_max / x) * math.exp(
                -math.sqrt(2.0) * X0_EARTH_MU7 * (x - self.x_max)
            )
        s = math.log1p(max(h_km, -7.999) / 8.0)
        return float(self.sol(s)[0])

    def grad_chi_at_altitude_km(self, h_km: float) -> float:
        """Return dimensionless radial derivative dχ̃/dx at altitude h_km."""
        x = 1.0 + h_km / R_EARTH_KM
        if x > self.x_max:
            c_end = float(self.sol(self.s_max)[0])
            k_eff = math.sqrt(2.0) * X0_EARTH_MU7
            tail = (1.0 - c_end) * (self.x_max / x) * math.exp(-k_eff * (x - self.x_max))
            return tail * (k_eff + 1.0 / x)
        s = math.log1p(max(h_km, -7.999) / 8.0)
        return float(self.sol(s)[1])


def interior_equilibrium_chi(rho_gcm3: float, m_sym_over_mpl: float) -> float:
    """Homogeneous interior minimum of V_eff(χ):
    When ρ_m >= ρ_crit, Z₂ symmetry is restored identically (χ̃_eq = 0).
    """
    rho_crit = symmetron_critical_density_gcm3(m_sym_over_mpl)
    if rho_gcm3 >= rho_crit:
        return 0.0
    return math.sqrt(1.0 - rho_gcm3 / rho_crit)


def atmospheric_density_gcm3(h_km: np.ndarray | float) -> np.ndarray | float:
    """Smooth terrestrial barometric + thermospheric density profile in g/cm³ (no C⁰ clipping kinks)."""
    h = np.asarray(h_km, dtype=np.float64)
    rho = 1.225e-3 * np.exp(-h / 8.0) + 3.0e-15 * np.exp(-h / 65.0)
    if np.ndim(h_km) == 0:
        return float(rho)
    return rho


def solve_earth_symmetron_bvp(
    m_sym_over_mpl: float = 1.12e-9,
    include_atmosphere: bool = True,
    rho_earth_gcm3: float = 5.515,
    x_max: float = 7.0,
    tol: float = 1e-11,
) -> SymmetronProfile:
    """Solve the exact uncapped dimensionless p=7 spherical symmetron BVP outside Earth:
        d²χ̃/dx² + (2/x) dχ̃/dx = x₀² [ (ρ(x)/ρ_crit - 1) χ̃ + χ̃³ ]
    using the smooth log-altitude coordinate s = ln(1 + h / 8 km) (x = 1 + u₀(eˢ - 1)),
    keeping state variables z₀ = χ̃ and z₁ = dχ̃/dx so both inner solid-Earth Robin BC
    (m_in R_⊕ ∈ [129, 6.46×10⁴]) and outer asymptotic spherical Yukawa Robin BC hold directly.
    """
    rho_crit = symmetron_critical_density_gcm3(m_sym_over_mpl)
    x0 = X0_EARTH_MU7
    k_vac = math.sqrt(2.0) * x0
    u0 = 8.0 / R_EARTH_KM
    u_max = x_max - 1.0
    s_max = math.log1p(u_max / u0)

    m_in_r = x0 * math.sqrt(max(rho_earth_gcm3 / rho_crit - 1.0, 1.0))

    h_unscreen = 0.0
    if include_atmosphere and atmospheric_density_gcm3(0.0) > rho_crit:
        h_scan = np.linspace(0.0, 350.0, 3501)
        rho_scan = atmospheric_density_gcm3(h_scan)
        idx = int(np.searchsorted(-rho_scan, -rho_crit))
        h_unscreen = float(h_scan[min(idx, len(h_scan) - 1)])

    s_mesh = np.linspace(0.0, s_max, 520)

    def ode_rhs(s: np.ndarray, z: np.ndarray) -> np.ndarray:
        dx_ds = u0 * np.exp(s)
        u = u0 * np.expm1(s)
        x = 1.0 + u
        if include_atmosphere:
            mass_ratio = atmospheric_density_gcm3(u * R_EARTH_KM) / rho_crit
        else:
            mass_ratio = 0.0
        dz0 = dx_ds * z[1]
        dz1 = dx_ds * (-(2.0 / x) * z[1] + (x0 ** 2) * ((mass_ratio - 1.0) * z[0] + (z[0] ** 3)))
        return np.vstack([dz0, dz1])

    def ode_jac(s: np.ndarray, z: np.ndarray) -> np.ndarray:
        dx_ds = u0 * np.exp(s)
        u = u0 * np.expm1(s)
        x = 1.0 + u
        if include_atmosphere:
            mass_ratio = atmospheric_density_gcm3(u * R_EARTH_KM) / rho_crit
        else:
            mass_ratio = 0.0
        jac = np.zeros((2, 2, s.size), dtype=np.float64)
        jac[0, 1, :] = dx_ds
        jac[1, 0, :] = dx_ds * (x0 ** 2) * (mass_ratio - 1.0 + 3.0 * (z[0] ** 2))
        jac[1, 1, :] = -dx_ds * (2.0 / x)
        return jac

    robin_in = m_in_r - 1.0

    def bc_fn(za: np.ndarray, zb: np.ndarray) -> np.ndarray:
        bc_inner = za[1] - robin_in * za[0]
        bc_outer = zb[1] - (k_vac + 1.0 / x_max) * (1.0 - zb[0])
        return np.array([bc_inner, bc_outer])

    u_init = u0 * np.expm1(s_mesh)
    x_init = 1.0 + u_init
    chi_guess = 1.0 - (1.0 / x_init) * np.exp(-k_vac * u_init)
    dchi_guess = (1.0 / x_init) * np.exp(-k_vac * u_init) * (k_vac + 1.0 / x_init)
    y_init = np.vstack([chi_guess, dchi_guess])

    res = solve_bvp(ode_rhs, bc_fn, s_mesh, y_init, fun_jac=ode_jac, tol=tol, max_nodes=25000)

    return SymmetronProfile(
        m_sym_over_mpl=m_sym_over_mpl,
        rho_crit_gcm3=rho_crit,
        include_atmosphere=include_atmosphere,
        converged=bool(res.success),
        x_max=x_max,
        s_max=s_max,
        max_rms_residual=float(np.max(res.rms_residuals)),
        surface_chi=float(res.sol(0.0)[0]),
        surface_slope=float(res.sol(0.0)[1]),
        unscreen_altitude_km=h_unscreen,
        sol=res.sol,
    )


def solar_1au_yukawa_factor_mp() -> mp.mpf:
    """Compute arbitrary-precision Yukawa suppression exp(-m_vac * 1 AU / ħc) at Earth's orbit."""
    mp.mp.dps = 60
    exponent = mp.mpf(M_VAC_7_EV) * mp.mpf(AU_KM) / mp.mpf(HBAR_C_EV_KM)
    return mp.exp(-exponent)


def gr_redshift_ratio_meo_leo(h_leo_km: float = H_LEO_KM, h_meo_km: float = H_MEO_KM) -> float:
    """Standard General Relativity gravitational potential step ratio ΔU(MEO) / ΔU(LEO) relative to r = R_⊕."""
    x_leo = 1.0 + h_leo_km / R_EARTH_KM
    x_meo = 1.0 + h_meo_km / R_EARTH_KM
    du_leo = 1.0 - 1.0 / x_leo
    du_meo = 1.0 - 1.0 / x_meo
    return du_meo / du_leo


def _unused_constants_anchor() -> tuple[float, float]:
    return MU_7_EV, LAMBDA_VAC_KM
