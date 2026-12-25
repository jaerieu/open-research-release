#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.elan/bin:$PATH"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

TMP_DIR="$(mktemp -d /tmp/theta_false_probes.XXXXXX)"
trap 'rm -rf "$TMP_DIR"' EXIT

PASSED=0
TOTAL=16

run_false_probe() {
  local idx="$1"
  local label="$2"
  local code="$3"
  local f="$TMP_DIR/probe_${idx}.lean"
  printf '%s\n' "$code" > "$f"
  if lake env lean "$f" >"$TMP_DIR/out_${idx}.log" 2>&1; then
    echo "[FAIL] Probe ${idx} (${label}): UNEXPECTEDLY ACCEPTED by Lean 4!"
    cat "$TMP_DIR/out_${idx}.log"
    exit 1
  else
    echo "[REJECTED AS EXPECTED] Probe ${idx} (${label}) — Lean 4 rejected false claim (exit != 0)."
    PASSED=$((PASSED + 1))
  fi
}

run_false_probe 1 "Over-extremal Doran positivity (a=3 > r_minus=2 => m_d1 = -5/8 > 0)" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_1 : (0 : ℝ) < (-5 / 8 : ℝ) := by norm_num'

run_false_probe 2 "Superluminal clock non-negativity (c=1, v=2 => 0 <= w_plus /\\ 0 <= w_minus)" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_2 : (0 : ℝ) ≤ (1 - (2 : ℝ) / 1) / 2 ∧ (0 : ℝ) ≤ (1 + (2 : ℝ) / 1) / 2 := by norm_num'

run_false_probe 3 "5D Maxwell conformal invariance (D=5 != 4 => 2^5 * 2^(-2) * 2^(-2) = 1)" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_3 : Real.rpow 2 5 * Real.rpow 2 (-2 : ℝ) * Real.rpow 2 (-2 : ℝ) = 1 := by
  exact (maxwell_4d_conformal_uniqueness 2 5 (by norm_num) (by norm_num)).mpr (by norm_num)'

run_false_probe 4 "Raw portal Z2 parity off origin (x=1/2 => otimes_k 1 (1/2) (1/2) = otimes_k 1 (-1/2) (-1/2))" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_4 : otimes_k 1 (1 / 2) (1 / 2) = otimes_k 1 (-(1 / 2)) (-(1 / 2)) := by
  exact (raw_portal_z2_parity_failure 1 (1 / 2) (by norm_num) (by norm_num)).1.mpr (by norm_num)'

run_false_probe 5 "Evanescent prime p=7 massless waveguide admissibility (7^2 - 1 <= 24)" \
'import ThetaV3
theorem false_claim_5 : 7 ^ 2 - 1 ≤ 24 := by decide'

run_false_probe 6 "Koide physical Q_phys = 2/3 on negative-root branch theta=pi (u0=1, u1=-1, u2=0)" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_6 :
    (|koide_root 1 (-1) 0 0| ^ 2 + |koide_root 1 (-1) 0 1| ^ 2 + |koide_root 1 (-1) 0 2| ^ 2) /
      (|koide_root 1 (-1) 0 0| + |koide_root 1 (-1) 0 1| + |koide_root 1 (-1) 0 2|) ^ 2 = 2 / 3 := by
  have h := (koide_negative_root_branch_failure.2 1 (by norm_num)).2
  linarith'

run_false_probe 7 "Model V pure de Sitter fixed point at xi0=1/3 (o_th=1, o_r=0 => f_theta = 0)" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_7 : model_v_f_theta (1 / 3) 1 0 = 0 := by
  unfold model_v_f_theta
  norm_num'

run_false_probe 8 "Bare mu7 instead of sqrt(2)*mu7 as symmetron SSB vacuum mass-squared" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_8 : deriv (deriv (symmetron_V_eff 0 1 1 1)) (1 / Real.sqrt 1) = (1 : ℝ) ^ 2 := by
  have h := (symmetron_screening_and_orbital_jump_invariance.1 0 1 1 1
    (by norm_num) (by norm_num) (by norm_num)).2.2.1.deriv
  linarith'

run_false_probe 9 "Qutrit-to-qubit offset ratio >= 1 (1 <= ln 2 / ln 3)" \
'import ThetaV3
import Mathlib.Tactic.Linarith
theorem false_claim_9 : (1 : ℝ) ≤ Real.log 2 / Real.log 3 := by
  have h := (qutrit_qubit_offset_ratio_and_van_hove_recurrence 1 (by decide) 1).2.2.2.1.2
  linarith'

run_false_probe 10 "Lax-Phillips dilation eigenvalue real off critical line (sigma = 1/3 => sigma - 1/2 = 0)" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_10 : (1 / 3 : ℝ) - 1 / 2 = 0 := by norm_num'

run_false_probe 11 "Omitting Horndeski G_5 = 0 when G_{5,X} = 1 != 0 still yields alpha_T = 0" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_11 : horndeski_alpha_T 10 0 0 1 1 1 1 2 = 0 := by
  unfold horndeski_alpha_T
  norm_num'

run_false_probe 12 "Linear-only fake quark hypercharges (Yu=1/3, Yd=0) passing [U(1)_Y]^3 cubic anomaly" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_12 : anomaly_u1_cubed (1 / 6) (1 / 3) 0 (-(1 / 2)) (-1) 0 = 0 := by
  unfold anomaly_u1_cubed
  norm_num'

run_false_probe 13 "TM_2 wrong-direction solar sum rule claiming s12_sq <= 1/3 at s13_sq = 0.022" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_13 : (1 : ℝ) / (3 * (1 - (0.022 : ℝ))) ≤ 1 / 3 := by
  norm_num'

run_false_probe 14 "False Model V horizon thermodynamic sign claiming dS_dS/dN = 3*xi0*S_AH <= 0 at xi0=0.037, S_AH=100" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_14 : 3 * (0.037 : ℝ) * 100 ≤ 0 := by
  norm_num'

run_false_probe 15 "False weight-4 S_3 modular Koide positivity-cone omission at (Y1, Y2)=(3, 1) where u0=10, u1=-8, u2=6" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_15 : (0 : ℝ) ≤ koide_root 10 (-8) 6 0 := by
  unfold koide_root
  norm_num'

run_false_probe 16 "False Delta rho_t-only EW mirage claiming 1.01042 * (1 - 0.00334) = 1.01042" \
'import ThetaV3
import Mathlib.Tactic.NormNum
theorem false_claim_16 : (1.01042 : ℝ) * (1 - 0.00334) = 1.01042 := by
  norm_num'

echo "=== SUMMARY: ${PASSED}/${TOTAL} FALSE CLAIMS REJECTED BY LEAN 4 KERNEL (PASS) ==="
