"""Strict TDD unit tests for zero_eq_theta.core (units, axioms, deformed semiring algebra)."""

from __future__ import annotations

import math

import pytest
import sympy as sp

from zero_eq_theta.core.algebra import (
    conjugate_portal_square,
    oplus_k,
    otimes_k,
    scalar_mul_k,
    symbolic_otimes_taylor_residual,
)
from zero_eq_theta.core.axioms import (
    coarse_graining_surplus,
    theta_offset,
    theta_re,
    verify_telescoping_cancellation,
)
from zero_eq_theta.core.units import (
    ATOL_STRICT,
    EV4_PER_GCM3,
    LAMBDA_VAC_KM,
    M_PL_REDUCED_EV,
    MU_7_EV,
    RTOL_STRICT,
    convert_energy_density_planck,
    density_ev4_to_gcm3,
    density_gcm3_to_ev4,
    symmetron_critical_density_gcm3,
)


@pytest.mark.core
def test_truncation_offset_bounds_and_limits() -> None:
    # Domain guard: Omega must be an integer >= 2
    with pytest.raises(ValueError):
        theta_re(1)
    with pytest.raises(ValueError):
        theta_re(0)
    with pytest.raises(ValueError):
        theta_re(2.5)  # type: ignore[arg-type]

    # Minimum window Omega=2 saturation bound 1 / ln(2)
    assert math.isclose(theta_re(2), 1.0 / math.log(2), rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)

    # Complex offset structure Theta = Theta_Re - i*gamma
    z = theta_offset(128, gamma=0.25)
    assert math.isclose(z.real, 1.0 / math.log(128), rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)
    assert math.isclose(z.imag, -0.25, rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)


@pytest.mark.core
def test_coarse_graining_telescoping_cancellation() -> None:
    # Strictly positive merge surplus for independent and correlated windows
    surplus_indep = coarse_graining_surplus(omega_a=4, omega_b=8, mutual_info=0.0)
    assert surplus_indep > 0.0

    # Multi-step telescoping cancellation up to large horizon capacity
    capacities = [2, 8, 64, 1024, 1048576]
    residual = verify_telescoping_cancellation(capacities)
    assert abs(residual) < ATOL_STRICT


@pytest.mark.core
def test_deformed_semiring_exact_laws_and_v281_taylor() -> None:
    # 1. Exact distributivity: x ⊗_k (y ⊕_k z) == (x ⊗_k y) ⊕_k (x ⊗_k z)
    for k in [0.1, 1.0, 2.5]:
        for x, y, z in [(0.3, 0.7, 1.2), (2.07944, 8.78890, 0.5), (1e-4, 2e-4, 3e-4)]:
            lhs = otimes_k(x, oplus_k(y, z, kappa=k), kappa=k)
            rhs = oplus_k(otimes_k(x, y, kappa=k), otimes_k(x, z, kappa=k), kappa=k)
            assert math.isclose(lhs, rhs, rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)

    # 2. Iterated co-level composition [2]_k([2]_k(x)) == [4]_k(x)
    s1 = 3.0 * math.log(2.0)
    assert math.isclose(
        scalar_mul_k(scalar_mul_k(s1, 2, kappa=1.0), 2, kappa=1.0),
        scalar_mul_k(s1, 4, kappa=1.0),
        rel_tol=RTOL_STRICT,
        abs_tol=ATOL_STRICT,
    )

    # 3. Exact SymPy verification of v2.8.1 Taylor series:
    #    xy + (k/2)*(x^2*y^2 - x^2*y - x*y^2) + O(k^2)
    assert symbolic_otimes_taylor_residual() == sp.Integer(0)

    # 4. Conjugate 2-leg orthogonal portal x ⊗_k x = x^2 + O(k) (no linear term)
    val_small = conjugate_portal_square(1e-6, kappa=1.0)
    assert math.isclose(val_small, 1e-12, rel_tol=1e-5, abs_tol=1e-20)


@pytest.mark.core
def test_v281_physical_units_and_critical_density_fix() -> None:
    # Verify round-trip g/cm^3 <-> eV^4 conversion
    assert 4.30e18 < EV4_PER_GCM3 < 4.32e18
    assert math.isclose(density_ev4_to_gcm3(density_gcm3_to_ev4(5.515)), 5.515, rel_tol=RTOL_STRICT)

    # Verify p=7 bare mass and SSB vacuum Yukawa range (Patch 2: m_vac = sqrt(2)*mu_7)
    assert math.isclose(MU_7_EV, M_PL_REDUCED_EV * (7.0 ** (-48)), rel_tol=RTOL_STRICT)
    assert 2102.0 <= LAMBDA_VAC_KM <= 2104.0

    # Verify critical density rho_crit for M_sym in [1e-9, 5e-7] M_Pl (~6.06e-9 to 1.51e-3 g/cm^3)
    rho_min = symmetron_critical_density_gcm3(1e-9)
    rho_max = symmetron_critical_density_gcm3(5e-7)
    assert math.isclose(rho_min, 6.06e-9, rel_tol=1e-2)
    assert math.isclose(rho_max, 1.515e-3, rel_tol=1e-2)
    # Still strictly below solar core/mean (~0.2-150 g/cm^3) and Earth crust (~2.7 g/cm^3),
    # and strictly above LEO 400 km thermosphere (~1e-15 g/cm^3)
    assert 1e-15 < rho_min < rho_max < 0.2

    # Geometric vs reduced Planck conversion factor (8*pi)^2
    val_red = convert_energy_density_planck(1.0, "geometric_planck", "reduced_planck")
    assert math.isclose(val_red, (8.0 * math.pi) ** 2, rel_tol=RTOL_STRICT, abs_tol=ATOL_STRICT)
