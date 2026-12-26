#!/usr/bin/env python3
"""
Parametric 3D STL Geometry Generator & OpenFOAM Steady MRF Case Template Builder (CFD Prep)
Status: [미실행 — 로컬 CFD 솔버 미설치]
Generates clean parametric binary STL meshes for:
  - fan_B_LD025.stl
  - fan_C_LD100_p10_10.stl
  - fan_C_LD100_p12_08.stl
  - fan_D_stage1.stl
  - fan_D_stage2.stl
Outputs cfd_prep/geometry_summary.csv and minimal valid OpenFOAM MRF template dictionaries.
"""
from __future__ import annotations

import csv
import math
import pathlib
import struct
import numpy as np

CFD = pathlib.Path("./local_workspace")


def write_binary_stl(path: pathlib.Path, triangles: list[tuple[np.ndarray, np.ndarray, np.ndarray]], header_text: str) -> None:
    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    with path.open("wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", len(triangles)))
        for a, b, c in triangles:
            n = np.cross(b - a, c - a)
            ln = float(np.linalg.norm(n))
            if ln > 1e-12:
                n = n / ln
            else:
                n = np.array([0.0, 0.0, 0.0])
            f.write(struct.pack("<12fH", n[0], n[1], n[2], a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0))


def build_helical_blade_tris(
    r_in: float,
    r_out: float,
    L: float,
    pitch_in: float,
    pitch_out: float,
    n_blades: int,
    direction: float = 1.0,
    thickness: float = 0.003,
    n_r: int = 12,
    n_z: int = 18,
) -> tuple[list, float]:
    tris = []
    area_tot = 0.0
    rs = np.linspace(r_in, r_out, n_r + 1)
    zs = np.linspace(0.0, L, n_z + 1)

    for b in range(n_blades):
        th0 = 2.0 * math.pi * b / n_blades
        # Cumulative helical twist angle along z
        th_z = np.zeros(n_z + 1)
        for j in range(1, n_z + 1):
            z_mid = 0.5 * (zs[j - 1] + zs[j]) / L
            p_loc = pitch_in + (pitch_out - pitch_in) * z_mid
            dz = zs[j] - zs[j - 1]
            th_z[j] = th_z[j - 1] + direction * (2.0 * math.pi * dz / p_loc)

        for i in range(n_r):
            r0, r1 = rs[i], rs[i + 1]
            for j in range(n_z):
                z0, z1 = zs[j], zs[j + 1]
                t0, t1 = th0 + th_z[j], th0 + th_z[j + 1]
                p00 = np.array([r0 * math.cos(t0), r0 * math.sin(t0), z0])
                p10 = np.array([r1 * math.cos(t0), r1 * math.sin(t0), z0])
                p01 = np.array([r0 * math.cos(t1), r0 * math.sin(t1), z1])
                p11 = np.array([r1 * math.cos(t1), r1 * math.sin(t1), z1])
                off = np.array([0.0, 0.0, thickness * 0.5])
                # Upper & lower surfaces
                tris.append((p00 + off, p10 + off, p11 + off))
                tris.append((p00 + off, p11 + off, p01 + off))
                tris.append((p00 - off, p11 - off, p10 - off))
                tris.append((p00 - off, p01 - off, p11 - off))
                area_tot += float(np.linalg.norm(np.cross(p10 - p00, p11 - p00)) + np.linalg.norm(np.cross(p11 - p00, p01 - p00)))
    return tris, area_tot


def build_outer_ring_tris(r_inner: float, r_outer: float, L: float, n_th: int = 36) -> list:
    tris = []
    ths = np.linspace(0.0, 2.0 * math.pi, n_th + 1)
    for k in range(n_th):
        t0, t1 = ths[k], ths[k + 1]
        c0, s0, c1, s1 = math.cos(t0), math.sin(t0), math.cos(t1), math.sin(t1)
        # Inner wall
        i00 = np.array([r_inner * c0, r_inner * s0, 0.0])
        i10 = np.array([r_inner * c1, r_inner * s1, 0.0])
        i01 = np.array([r_inner * c0, r_inner * s0, L])
        i11 = np.array([r_inner * c1, r_inner * s1, L])
        tris.append((i00, i11, i10))
        tris.append((i00, i01, i11))
        # Outer wall
        o00 = np.array([r_outer * c0, r_outer * s0, 0.0])
        o10 = np.array([r_outer * c1, r_outer * s1, 0.0])
        o01 = np.array([r_outer * c0, r_outer * s0, L])
        o11 = np.array([r_outer * c1, r_outer * s1, L])
        tris.append((o00, o10, o11))
        tris.append((o00, o11, o01))
    return tris


def write_openfoam_templates() -> None:
    tpl = CFD / "openfoam_mrf_template"
    for case_name, L_m, omega_rad_s in [("case_B_LD025", 0.075, 314.159), ("case_C_LD100", 0.300, 314.159)]:
        cdir = tpl / case_name
        for sub in ("0", "constant", "system"):
            (cdir / sub).mkdir(parents=True, exist_ok=True)
        (cdir / "constant" / "MRFProperties").write_text(f"""FoamFile
{{
    format      ascii;
    class       dictionary;
    object      MRFProperties;
}}
MRF1
{{
    cellZone    rotorZone;
    active      yes;
    nonRotatingPatches ();
    origin      (0 0 0);
    axis        (0 0 1);
    omega       constant {omega_rad_s:.3f};
}}
""", encoding="utf-8")
        (cdir / "constant" / "turbulenceProperties").write_text("""FoamFile
{
    format      ascii;
    class       dictionary;
    object      turbulenceProperties;
}
simulationType  RAS;
RAS
{
    RASModel        kOmegaSST;
    turbulence      on;
    printCoeffs     on;
}
""", encoding="utf-8")
        (cdir / "constant" / "transportProperties").write_text("""FoamFile
{
    format      ascii;
    class       dictionary;
    object      transportProperties;
}
transportModel  Newtonian;
nu              [0 2 -1 0 0 0 0] 1.5e-05;
""", encoding="utf-8")
        (cdir / "system" / "controlDict").write_text(f"""FoamFile
{{
    format      ascii;
    class       dictionary;
    object      controlDict;
}}
application     simpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         1500;
deltaT          1;
writeControl    timeStep;
writeInterval   300;
functions
{{
    massIn {{ type surfaceFieldValue; libs (fieldFunctionObjects); operation sum; fields (phi); regionType patch; name inlet; }}
    massOut {{ type surfaceFieldValue; libs (fieldFunctionObjects); operation sum; fields (phi); regionType patch; name outlet; }}
    forcesRotor {{ type forces; libs (forces); patches (rotor); rho rhoInf; rhoInf 1.225; CofR (0 0 {L_m/2:.3f}); }}
}}
""", encoding="utf-8")
        (cdir / "README_STATUS.txt").write_text(
            "STATUS: NOT_EXECUTED (no local OpenFOAM/SU2/Elmer CFD solver installed).\n"
            "Verify mass-flux imbalance < 0.5%, torque balance, residuals < 1e-4, and 3-grid GCI before citing CFD.\n",
            encoding="utf-8",
        )


def main() -> None:
    CFD.mkdir(parents=True, exist_ok=True)
    specs = [
        ("fan_B_LD025.stl",        0.025, 0.142, 0.150, 0.075, 0.38, 0.38, 5, +1.0),
        ("fan_C_LD100_p10_10.stl", 0.025, 0.142, 0.150, 0.300, 0.38, 0.38, 5, +1.0),
        ("fan_C_LD100_p12_08.stl", 0.025, 0.142, 0.150, 0.300, 0.456, 0.304, 5, +1.0),
        ("fan_D_stage1.stl",       0.025, 0.142, 0.150, 0.075, 0.38, 0.38, 5, +1.0),
        ("fan_D_stage2.stl",       0.025, 0.142, 0.150, 0.075, 0.38, 0.38, 5, -1.0),
    ]
    rows = []
    for fname, r_in, r_out, r_ext, L, pin, pout, nb, dr in specs:
        btris, barea = build_helical_blade_tris(r_in, r_out, L, pin, pout, nb, dr)
        rtris = build_outer_ring_tris(r_out, r_ext, L)
        all_tris = btris + rtris
        out_path = CFD / fname
        write_binary_stl(out_path, all_tris, f"MaglevLab {fname}")
        ring_area = 2.0 * math.pi * r_out * L
        rows.append({
            "file": fname,
            "L_m": L,
            "r_in_m": r_in,
            "r_out_m": r_out,
            "r_ext_m": r_ext,
            "pitch_in_m": pin,
            "pitch_out_m": pout,
            "n_blades": nb,
            "direction": int(dr),
            "triangles": len(all_tris),
            "blade_wetted_area_m2": round(barea, 4),
            "ring_inner_area_m2": round(ring_area, 4),
            "stl_bytes": out_path.stat().st_size,
            "cfd_status": "미실행(로컬CFD미설치)",
        })
    with (CFD / "geometry_summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    write_openfoam_templates()
    print(f"CFD prep OK: {len(rows)} STL files + OpenFOAM steady MRF templates generated.")


if __name__ == "__main__":
    main()
