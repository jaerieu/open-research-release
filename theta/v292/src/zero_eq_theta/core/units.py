"""Standardized physical constants, exact SI/CODATA/IAU/PDG derivations, and 1σ uncertainties (v2.8.2).

Eliminates intermediate 2–4 digit hand-rounded literals by deriving secondary scales directly
from primary 2019 SI exact definitions, CODATA 2022, IAU 2015, and PDG 2025 constants.
"""

from __future__ import annotations

import math

# Strict TDD numerical tolerances
ATOL_STRICT: float = 1e-15
RTOL_STRICT: float = 1e-14
ATOL_ODE_BVP: float = 1e-10

# 1. Exact 2019 SI defining constants (zero experimental uncertainty)
C_LIGHT_M_S: float = 299_792_458.0
C_LIGHT_KMS: float = C_LIGHT_M_S * 1.0e-3
H_PLANCK_J_S: float = 6.62607015e-34
E_CHARGE_C: float = 1.602176634e-19
K_BOLTZMANN_J_K: float = 1.380649e-23

HBAR_J_S: float = H_PLANCK_J_S / (2.0 * math.pi)
HBAR_EV_S: float = HBAR_J_S / E_CHARGE_C
K_BOLTZMANN_EV_K: float = K_BOLTZMANN_J_K / E_CHARGE_C

HBAR_C_EV_M: float = HBAR_EV_S * C_LIGHT_M_S            # 1.973269804593025e-7 eV*m (exact SI)
HBAR_C_EV_CM: float = HBAR_C_EV_M * 1.0e2
HBAR_C_EV_KM: float = HBAR_C_EV_M * 1.0e-3
GRAM_IN_EV: float = (1.0e-3 * (C_LIGHT_M_S ** 2)) / E_CHARGE_C  # 1 g * c^2 in eV (exact SI)

# Exact energy density conversion: 1 g/cm^3 in natural units (ħ = c = 1, eV^4)
EV4_PER_GCM3: float = GRAM_IN_EV * (HBAR_C_EV_CM ** 3)

# 2. Gravitational & Planetary constants (CODATA 2022 & IAU 2015 / IUGG)
G_NEWTON_SI: float = 6.67430e-11
G_NEWTON_SI_ERR: float = 0.00015e-11

M_PL_REDUCED_EV: float = math.sqrt(HBAR_J_S * (C_LIGHT_M_S ** 5) / (8.0 * math.pi * G_NEWTON_SI)) / E_CHARGE_C
M_PL_REDUCED_GEV: float = M_PL_REDUCED_EV * 1.0e-9
M_PL_REL_1SIGMA: float = 0.5 * (G_NEWTON_SI_ERR / G_NEWTON_SI)  # 1.1237e-5 (5-digit human limit of G)

GM_EARTH_M3_S2: float = 3.986004418e14      # IAU 2015 nominal geocentric gravitational constant
R_EARTH_M: float = 6_371_008.8              # IUGG mean volumetric Earth radius in m
R_EARTH_KM: float = R_EARTH_M * 1.0e-3
PHI_NEWTON_EARTH: float = GM_EARTH_M3_S2 / (R_EARTH_M * (C_LIGHT_M_S ** 2))  # 6.9612649713e-10
AU_KM: float = 149_597_870.700              # Exact IAU 2012 Astronomical Unit in km
MPC_IN_M: float = 3.0856775814913673e22     # Exact IAU parsec * 10^6 in m

# 3. Electroweak & Top-quark PDG 2025 reference scales and 1σ uncertainties
G_FERMI_GEV2: float = 1.1663788e-5
G_FERMI_GEV2_ERR: float = 0.0000006e-5
V_EW_PDG_GEV: float = 1.0 / math.sqrt(math.sqrt(2.0) * G_FERMI_GEV2)  # 246.219640239 GeV
M_Z_GEV: float = 91.1880
M_Z_GEV_ERR: float = 0.0020
M_TOP_GEV: float = 172.57
M_TOP_GEV_ERR: float = 0.29
M_HIGGS_GEV: float = 125.20
M_HIGGS_GEV_ERR: float = 0.11

UNCERTAINTIES_1SIGMA: dict[str, float] = {
    "G_NEWTON_SI_rel": G_NEWTON_SI_ERR / G_NEWTON_SI,
    "M_PL_REDUCED_rel": M_PL_REL_1SIGMA,
    "V_EW_PDG_GEV": 0.5 * V_EW_PDG_GEV * (G_FERMI_GEV2_ERR / G_FERMI_GEV2),
    "M_Z_GEV": M_Z_GEV_ERR,
    "M_TOP_GEV": M_TOP_GEV_ERR,
    "M_HIGGS_GEV": M_HIGGS_GEV_ERR,
}

# 4. p = 7 trans-cutoff evanescent scalar scales (v2.8 Patch #2: m_vac = sqrt(2) * mu_7)
MU_7_EV: float = M_PL_REDUCED_EV * (7.0 ** (-48))
M_VAC_7_EV: float = math.sqrt(2.0) * MU_7_EV
LAMBDA_BARE_KM: float = HBAR_C_EV_KM / MU_7_EV
LAMBDA_VAC_KM: float = HBAR_C_EV_KM / M_VAC_7_EV
X0_EARTH_MU7: float = MU_7_EV * R_EARTH_KM / HBAR_C_EV_KM


def density_gcm3_to_ev4(rho_gcm3: float) -> float:
    """Convert mass density from g/cm^3 to natural-unit energy density in eV^4."""
    return float(rho_gcm3 * EV4_PER_GCM3)


def density_ev4_to_gcm3(rho_ev4: float) -> float:
    """Convert natural-unit energy density in eV^4 to mass density in g/cm^3."""
    return float(rho_ev4 / EV4_PER_GCM3)


def symmetron_critical_density_gcm3(m_sym_over_mpl: float) -> float:
    """Compute critical screening density ρ_crit = μ_7^2 M_sym^2 in g/cm^3."""
    if m_sym_over_mpl <= 0.0:
        raise ValueError("m_sym_over_mpl must be strictly positive.")
    m_sym_ev = m_sym_over_mpl * M_PL_REDUCED_EV
    rho_crit_ev4 = (MU_7_EV * m_sym_ev) ** 2
    return density_ev4_to_gcm3(rho_crit_ev4)


def convert_energy_density_planck(value: float, from_units: str, to_units: str) -> float:
    """Convert dimensionless energy density between geometric (G=1) and reduced (8πG=1) Planck units."""
    valid = {"geometric_planck", "reduced_planck"}
    if from_units not in valid or to_units not in valid:
        raise ValueError(f"Units must be one of {valid}.")
    if from_units == to_units:
        return float(value)
    factor = (8.0 * math.pi) ** 2
    if from_units == "geometric_planck" and to_units == "reduced_planck":
        return float(value * factor)
    return float(value / factor)


def hubble_h_to_ev(h: float) -> float:
    """Convert dimensionless Hubble parameter h (H_0 = 100 h km/s/Mpc) into natural units (eV)."""
    h0_s_inv = (100.0e3 * h) / MPC_IN_M
    return float(h0_s_inv * HBAR_EV_S)


def vacuum_mass_scale_ev(h: float = 0.68403503, omega_theta0: float = 0.68346630) -> float:
    """Exact fourth root of present dark-energy density m_Θ = (3 Ω_Θ0 H_0^2 M̄_Pl^2)^(1/4) in eV."""
    h0_ev = hubble_h_to_ev(h)
    rho_theta0_ev4 = 3.0 * omega_theta0 * (h0_ev ** 2) * (M_PL_REDUCED_EV ** 2)
    return float(rho_theta0_ev4 ** 0.25)


def radiation_omega_r0_h2(t_cmb_k: float = 2.7255, n_eff: float = 3.044) -> dict[str, float]:
    """Exact Stefan-Boltzmann + Fermi-Dirac radiation density ω_γ = Ω_γ h^2 and ω_r = Ω_r h^2."""
    # ρ_γ = (π^2 / 15) * (k_B T_CMB)^4 in eV^4; ρ_c0 / h^2 = 3 * (H_100)^2 * M̄_Pl^2 in eV^4
    kt_ev = K_BOLTZMANN_EV_K * t_cmb_k
    rho_gamma_ev4 = (math.pi ** 2 / 15.0) * (kt_ev ** 4)
    h100_ev = hubble_h_to_ev(1.0)
    rho_crit_h100_ev4 = 3.0 * (h100_ev ** 2) * (M_PL_REDUCED_EV ** 2)
    omega_gamma_h2 = rho_gamma_ev4 / rho_crit_h100_ev4
    fermi_factor = (7.0 / 8.0) * ((4.0 / 11.0) ** (4.0 / 3.0))  # 0.22710731766023898
    omega_r_h2 = omega_gamma_h2 * (1.0 + fermi_factor * n_eff)
    return {
        "omega_gamma_h2": float(omega_gamma_h2),
        "fermi_dirac_factor": float(fermi_factor),
        "omega_r_h2": float(omega_r_h2),
    }
