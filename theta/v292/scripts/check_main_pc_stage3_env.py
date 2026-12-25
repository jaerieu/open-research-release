"""Offline-only Stage-3 Preflight Budget Calculator for 0 = Theta (public release)."""
from __future__ import annotations
import argparse, importlib.util, json, os, platform, sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PHYSLIB_REPO = "https://github.com/leanprover-community/Physlib"
PHYSLIB_TAG = "v4.36.0"
PHYSLIB_EXPECTED_SHA = "7d983883c51c3b2519026b9fff4a1d9d6bc44ad2"
CORE_PACKAGES = ("numpy", "scipy", "sympy", "mpmath", "OGRePy", "z3", "camb", "emcee", "qutip")
OPTIONAL_PACKAGES = ("qiskit", "qiskit_ibm_runtime", "qiskit_aer", "jax", "quimb")


def _detect_cpu_and_ram() -> dict[str, Any]:
    logical_cpus = os.cpu_count() or 1
    physical_cores = max(1, logical_cpus // 2)
    camb_spawn_workers = min(12, max(1, physical_cores - 2)) if physical_cores >= 4 else max(1, physical_cores)
    return {
        "os": platform.system(),
        "physical_cores": physical_cores,
        "logical_cpus": logical_cpus,
        "avx512f": False,
        "recommended_camb_spawn_workers": camb_spawn_workers,
        "mandatory_camb_env": {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "multiprocessing_context": "spawn"},
        "max_concurrent_lake_builds": 1,
    }


def _compute_qutrit_vram_plan(vram_mib: int) -> dict[str, Any]:
    usable_mib = int(vram_mib * 0.75) if vram_mib > 0 else 0
    max_n_c128 = max_n_c64 = 0
    table: list[dict[str, Any]] = []
    for n in range(10, 19):
        dim = 3**n
        vec_c128_mib = (dim * 16) / (1024.0 * 1024.0)
        vec_c64_mib = (dim * 8) / (1024.0 * 1024.0)
        rk4_c128_mib, rk4_c64_mib = 4.0 * vec_c128_mib, 4.0 * vec_c64_mib
        fits_c128 = usable_mib > 0 and rk4_c128_mib <= usable_mib
        fits_c64 = usable_mib > 0 and rk4_c64_mib <= usable_mib
        if fits_c128: max_n_c128 = n
        if fits_c64: max_n_c64 = n
        table.append({
            "n_qutrits": n, "hilbert_dim": dim,
            "vec_c128_mib": round(vec_c128_mib, 2),
            "rk4_4vec_c128_mib": round(rk4_c128_mib, 2),
            "rk4_4vec_c64_mib": round(rk4_c64_mib, 2),
            "mode": "dense_gpu_c128" if fits_c128 else ("dense_gpu_c64_or_lanczos" if fits_c64 else "mps_tebd_quimb"),
        })
    return {
        "vram_total_mib": vram_mib, "vram_safe_budget_mib_75pct": usable_mib,
        "max_dense_qutrits_complex128": max_n_c128, "max_dense_qutrits_complex64": max_n_c64,
        "mps_recommended_from_n": max(max_n_c64 + 1, 13),
        "recommended_xla_env": {"XLA_PYTHON_CLIENT_PREALLOCATE": "false", "XLA_PYTHON_CLIENT_MEM_FRACTION": "0.75"},
        "scaling_table": table,
    }


def _detect_packages() -> dict[str, bool]:
    return {pkg: importlib.util.find_spec(pkg) is not None for pkg in (*CORE_PACKAGES, *OPTIONAL_PACKAGES)}


def collect_preflight_report(*, probe_ibm: bool = False, probe_network: bool = False) -> dict[str, Any]:
    if probe_ibm or probe_network:
        raise ValueError("offline-only public release: probe_ibm and probe_network are disabled")
    packages = _detect_packages()
    return {
        "probe_mode": "disabled",
        "python_version": platform.python_version(),
        "cpu_and_ram": _detect_cpu_and_ram(),
        "gpu": {"nvidia_gpu_detected": False, "name": None, "vram_total_mib": 0, "vram_free_mib": 0, "driver_version": None, "jax_gpu_ready": False, "qutrit_vram_plan": _compute_qutrit_vram_plan(0)},
        "lean_and_physlib": {"probe_mode": "disabled", "physlib_target_tag": PHYSLIB_TAG, "physlib_expected_sha": PHYSLIB_EXPECTED_SHA, "physlib_tag_reachable": None, "physlib_resolved_sha": None},
        "packages": packages,
        "ibm_quantum": {"probe_mode": "disabled", "qiskit_installed": packages["qiskit"], "qiskit_ibm_runtime_installed": packages["qiskit_ibm_runtime"], "qiskit_aer_installed": packages["qiskit_aer"], "credentials_detected": False, "backends_probed": False, "operational_qpus": [], "probe_error": None},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline-only preflight budget calculator.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--probe-ibm", action="store_true")
    parser.add_argument("--probe-network", action="store_true")
    args = parser.parse_args()
    try:
        report = collect_preflight_report(probe_ibm=args.probe_ibm, probe_network=args.probe_network)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
