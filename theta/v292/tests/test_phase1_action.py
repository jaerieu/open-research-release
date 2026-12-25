"""Strict TDD tests for Gate 1: Covariant Master Action, Geodesic Dark Matter, and Bianchi Conservation."""

from __future__ import annotations

import pytest
import sympy as sp

from zero_eq_theta.macro.master_action import (
    verify_dark_sector_identities,
    verify_flrw_ogrepy_bianchi_and_geodesic,
    verify_jordan_frame_baryon_dm_separation,
    verify_unit_timelike_geodesic_symbolic,
)


@pytest.mark.gate1
def test_unit_timelike_four_acceleration_vanishes_identically() -> None:
    res = verify_unit_timelike_geodesic_symbolic()
    assert res["norm_constraint"] == sp.Integer(-1)
    assert res["four_acceleration_residual"] == sp.Integer(0)
    assert res["beta_eff_dm"] == sp.Integer(0)


@pytest.mark.gate1
def test_dark_sector_eos_sound_speed_and_tensor_speed() -> None:
    props = verify_dark_sector_identities()
    assert props["w_intr"] == sp.Integer(-1)
    assert props["cs2_dm"] == sp.Integer(0)
    assert props["alpha_T"] == sp.Integer(0)


@pytest.mark.gate1
def test_curved_flrw_bianchi_conservation_and_reheating_closure() -> None:
    check = verify_flrw_ogrepy_bianchi_and_geodesic()
    assert check["dm_geodesic_spatial_residual"] == sp.Integer(0)
    assert check["bianchi_total_residual"] == sp.Integer(0)
    assert check["bianchi_with_radiation_reheating_residual"] == sp.Integer(0)


@pytest.mark.gate1
def test_jordan_frame_baryon_coupling_isolates_dark_matter() -> None:
    sep = verify_jordan_frame_baryon_dm_separation()
    # Dark matter has zero fifth-force coupling to chi, while baryons couple quadratically ~ chi/M_sym^2
    assert sep["dm_fifth_force_coeff"] == sp.Integer(0)
    assert sep["baryon_linear_at_origin"] == sp.Integer(0)
    assert sep["baryon_portal_leading_order"] == 2
