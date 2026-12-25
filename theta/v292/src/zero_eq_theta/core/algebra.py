"""Distributive deformed commutative semiring (⊕_κ, ⊗_κ) via formal-group logarithm φ_κ (v2.8.1).

Implements exact closed-form operations and verifies the corrected Taylor expansion:
    x ⊗_κ y = φ_κ⁻¹(φ_κ(x) · φ_κ(y)) = xy + (κ/2)(x²y² - x²y - xy²) + O(κ²).
"""

from __future__ import annotations

import math

import sympy as sp


def phi_k(x: float, kappa: float = 1.0) -> float:
    """Formal-group logarithm φ_κ(x) = κ⁻¹ ln(1 + κx)."""
    if kappa <= 0.0:
        raise ValueError("Deformation parameter κ must be > 0.")
    if 1.0 + kappa * x <= 0.0:
        raise ValueError("Domain violation: 1 + κx must be > 0.")
    return math.log1p(kappa * x) / kappa


def phi_k_inv(u: float, kappa: float = 1.0) -> float:
    """Inverse formal-group exponential φ_κ⁻¹(u) = (exp(κu) - 1) / κ."""
    if kappa <= 0.0:
        raise ValueError("Deformation parameter κ must be > 0.")
    return math.expm1(kappa * u) / kappa


def oplus_k(x: float, y: float, kappa: float = 1.0) -> float:
    """Co-level deformed addition (Δn = 0): x ⊕_κ y = x + y + κxy."""
    if kappa <= 0.0:
        raise ValueError("Deformation parameter κ must be > 0.")
    return x + y + kappa * x * y


def scalar_mul_k(x: float, m: int, kappa: float = 1.0) -> float:
    """Iterated m-fold co-level addition [m]_κ(x) = ((1 + κx)^m - 1) / κ."""
    if kappa <= 0.0:
        raise ValueError("Deformation parameter κ must be > 0.")
    return (math.pow(1.0 + kappa * x, m) - 1.0) / kappa


def otimes_k(x: float, y: float, kappa: float = 1.0) -> float:
    """Cross-level deformed multiplication: x ⊗_κ y = φ_κ⁻¹(φ_κ(x) · φ_κ(y)).

    Closed form: (exp(ln(1 + κx) * ln(1 + κy) / κ) - 1) / κ.
    Uses expm1 and log1p for machine-precision stability down to 1e-16.
    """
    if kappa <= 0.0:
        raise ValueError("Deformation parameter κ must be > 0.")
    u_prod = (math.log1p(kappa * x) * math.log1p(kappa * y)) / kappa
    return math.expm1(u_prod) / kappa


def conjugate_portal_square(x: float, kappa: float = 1.0) -> float:
    """Two-leg orthogonal stratum portal x ⊗_κ x = x² - κ x³ + κ(11κ + 6)/12 x⁴ + O(x⁵).

    Across orthogonal strata (Δn = 1), linear O(x¹) couplings vanish identically without ad hoc Z₂
    symmetries. Note that x ⊗_κ x still contains an odd cubic term -κ x³ at O(κ), so strict Z₂
    parity requires passing an even norm-squared invariant (|χ|² or χ²) or using symmetrized_even_portal().
    """
    return otimes_k(x, x, kappa=kappa)


def symmetrized_even_portal(x: float, kappa: float = 1.0) -> float:
    """Strictly Z₂-even two-leg portal 0.5 * ((x ⊗_κ x) + ((-x) ⊗_κ (-x))), requiring |κ x| < 1.

    Cancels all odd powers (-κ x³, O(x⁵), ...) identically while preserving leading x² + O(x⁴).
    """
    if kappa <= 0.0:
        raise ValueError("Deformation parameter κ must be > 0.")
    if abs(kappa * x) >= 1.0:
        raise ValueError("Domain violation for symmetrized portal: |κ x| must be < 1.")
    return 0.5 * (otimes_k(x, x, kappa=kappa) + otimes_k(-x, -x, kappa=kappa))


def symbolic_otimes_taylor_residual() -> sp.Expr:
    """Verify symbolically in SymPy that φ_κ⁻¹(φ_κ(x)φ_κ(y)) expands to xy + (κ/2)(x²y² - x²y - xy²) + O(κ²)."""
    x, y, k = sp.symbols("x y k", positive=True)
    closed = (sp.exp(sp.log(1 + k * x) * sp.log(1 + k * y) / k) - 1) / k
    truncated = sp.series(closed, k, 0, 2).removeO()
    target = x * y + (k / 2) * (x**2 * y**2 - x**2 * y - x * y**2)
    return sp.simplify(sp.expand(truncated - target))


def symbolic_ring_isomorphism_and_portal_audit() -> dict[str, object]:
    """Prove exact commutative ring isomorphism axioms via φ_κ and audit O(x^1..x^3) portal terms."""
    x, y, z, k = sp.symbols("x y z kappa", positive=True)
    a, b, c = sp.symbols("a b c", real=True)
    xp = (sp.exp(k * a) - 1) / k
    yp = (sp.exp(k * b) - 1) / k
    zp = (sp.exp(k * c) - 1) / k

    def _op(u: sp.Expr, v: sp.Expr) -> sp.Expr:
        return u + v + k * u * v

    def _ot(u: sp.Expr, v: sp.Expr) -> sp.Expr:
        return (sp.exp(sp.log(1 + k * u) * sp.log(1 + k * v) / k) - 1) / k

    def _is_zero_param(expr: sp.Expr) -> bool:
        sub = sp.simplify(sp.expand_log(expr.subs({x: xp, y: yp, z: zp}), force=True))
        return bool(sp.simplify(sub) == 0)

    one_k = (sp.exp(k) - 1) / k
    xr = sp.Symbol("xr", real=True)
    portal_series = sp.series((sp.exp((sp.log(1 + k * xr) ** 2) / k) - 1) / k, xr, 0, 5).removeO()
    sym_series = sp.simplify((portal_series + portal_series.subs(xr, -xr)) / 2)

    return {
        "oplus_associative_zero": bool(sp.simplify(_op(_op(x, y), z) - _op(x, _op(y, z))) == 0),
        "otimes_associative_zero": _is_zero_param(_ot(_ot(x, y), z) - _ot(x, _ot(y, z))),
        "otimes_identity_1k": str(one_k),
        "otimes_identity_zero": _is_zero_param(_ot(x, one_k) - x),
        "distributivity_zero": _is_zero_param(_ot(x, _op(y, z)) - _op(_ot(x, y), _ot(x, z))),
        "portal_x1_coeff": str(sp.simplify(portal_series.coeff(xr, 1))),
        "portal_x2_coeff": str(sp.simplify(portal_series.coeff(xr, 2))),
        "portal_x3_coeff": str(sp.simplify(portal_series.coeff(xr, 3))),
        "symmetrized_portal_x3_coeff": str(sp.simplify(sym_series.coeff(xr, 3))),
    }
