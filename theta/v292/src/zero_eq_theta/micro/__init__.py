"""Microscopic open-quantum 3-partite purification, (ln Ω_E)^(-1) recurrence, and 10-qubit horizon dynamics."""

from zero_eq_theta.micro.open_quantum import (
    SHI2023_QUBIT_T1_US,
    SHI2023_QUBIT_T2_STAR_US,
    evaluate_shi2023_horizon_fidelity,
    evaluate_van_hove_boundary_scaling,
    verify_equipotential_phase_cancellation,
    verify_tripartite_purification,
)

__all__ = [
    "SHI2023_QUBIT_T1_US",
    "SHI2023_QUBIT_T2_STAR_US",
    "evaluate_shi2023_horizon_fidelity",
    "evaluate_van_hove_boundary_scaling",
    "verify_equipotential_phase_cancellation",
    "verify_tripartite_purification",
]
