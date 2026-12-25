"""Recheck the scope of the pinned proof audit locally. Run after lake build."""
from pathlib import Path
import json
import re
import subprocess
import hashlib
import sys

audit = Path(__file__).resolve().parent
pkg = audit.parent / "lean_verify"


def ensure(condition, message):
    if not condition:
        raise SystemExit(message)


def run(*args):
    return subprocess.run(args, cwd=pkg, text=True, capture_output=True, check=True).stdout


def diagnostics(s):
    rows = re.findall(r"'([\w.]+)' depends on axioms: \[([^\]]+)\]", s)
    ensure(len(rows) == len(dict(rows)), "Duplicate declaration names")
    return {k: sorted(v.split(", ")) for k, v in rows}


# The shell file is only read as text; no code in it is evaluated.
source = (pkg / "verify_compiler_rejects_false.sh").read_text(encoding="utf-8")
neg = (audit / "ProbeNegations.lean").read_text(encoding="utf-8")
original = re.findall(r"^theorem false_claim_(\d+)\s*:\s*(.*?)\s*:= by", source, re.M | re.S)
negated = re.findall(r"^theorem neg_(\d+) : ¬ \((.*?)\) := by", neg, re.M | re.S)
ensure([int(n) for n, _ in original] == list(range(1, 17)), "Missing or repeated probe")
ensure(original == negated, "Negated statements differ from original probes")

manifest = json.loads((audit / "theta.json").read_text())
for filename, digest in manifest["sha256"].items():
    ensure(hashlib.sha256((audit.parent / filename).read_bytes()).hexdigest() == digest,
           f"Source mismatch in {filename}")
ensure(manifest["lean_commit"] in run("lean", "--version"), "Lean commit mismatch")
build = run("lake", "build")
expected = diagnostics((audit / "theta-build.txt").read_text())
ensure(len(expected) == 66 and diagnostics(build) == expected, "Theta axiom reports differ")
reported = json.loads(run(sys.executable, "check_probes.py"))
ensure(reported == json.loads((pkg / "probes.json").read_text()), "Compiler diagnostics differ")
checked = run("lake", "env", "lean", str(audit / "ProbeNegations.lean"))
extra = diagnostics(checked)
ensure(len(extra) == 16 and extra == diagnostics((audit / "probe-negations.txt").read_text()),
       "Supplement axiom reports differ")
allowed = {"Classical.choice", "Quot.sound", "propext"}
ensure(all(set(xs) <= allowed for xs in [*expected.values(), *extra.values()]), "Unexpected axiom")
print("PASS | Theta 66 | positive control 1 | rejections 16 | certified negations 16")
