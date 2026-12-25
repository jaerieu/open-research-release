"""Independent checks for public Gyeol-Bench tables and the 0.8.5 web design. No network."""
import argparse
import hashlib
import json
from fractions import Fraction as F
from math import comb, isclose
from pathlib import Path


def require(condition, label):
    if not condition:
        raise ValueError(label)


def mc(b, c):
    """Two-sided exact conditional McNemar, doubled smaller tail capped at 1."""
    n = b + c
    require(isinstance(b, int) and isinstance(c, int) and min(b, c) >= 0, "bad counts")
    return min(F(1), F(2 * sum(comb(n, i) for i in range(min(b, c) + 1)), 1 << n))


def cp_upper(k, n, alpha):
    """Find Pr_p(X <= k) = alpha by bisection on the binomial CDF."""
    lo, hi = F(0), F(1)
    for _ in range(56):
        p = (lo + hi) / 2
        a, d = p.numerator, p.denominator
        s = sum(comb(n, j) * a**j * (d - a)**(n - j) for j in range(k + 1))
        if s * alpha.denominator > alpha.numerator * d**n:
            lo = p
        else:
            hi = p
    return float((lo+hi)/2)


def design():
    vals = {n: mc((n + 40)//2, (n - 40)//2) for n in range(40, 801, 2)}
    require(all((p < F(1, 20)) == (n <= 396) for n, p in vals.items()), "McNemar boundary")
    require(mc(0, 0) == 1 and mc(0, 29) == mc(29, 0) == F(1, 2**28), "tail")
    u = cp_upper(5, 400, F(1, 40))
    h = cp_upper(0, 150, F(1, 20))
    require(abs(u - .0289283437852868) < 1e-14 and abs(h - .0197734381645085) < 1e-14, "CP upper")
    return {"gain_40_pairs_tested":len(vals), "p396":float(vals[396]), "p398":float(vals[398]),
            "control_5_of_400_two_sided_95_upper":u, "external_0_of_150_one_sided_95_upper":h}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_archive(public_dir, webpage):
    data = webpage.read_bytes()
    require(sha(data) == "5a13f1027418e80c8edbecd5144aeecb7b8b94132a00d19e185e77b94a0a9089", "different site metadata")
    items = json.loads(data)["apartEpistemics2026"]["files"]
    require(len(set(i['path'] for i in items)) == len(items) == 18, "file count")
    for item in items:
        file = public_dir / "benchmarks/apart-epistemics-2026" / item["path"]
        require(sha(file.read_bytes()) == item["sha256"], item["path"])
    return {"matched":len(items), "metadata_sha256":sha(data)}


def audit_pr(folder):
    hashes = {}
    def read(name):
        raw = (folder / "manifests" / (name+".json")).read_bytes()
        hashes[name] = sha(raw)
        parsed = json.loads(raw)
        if "manifest_body_sha256" in parsed:
            expected = parsed.pop("manifest_body_sha256")
            canonical = json.dumps(parsed, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            require(sha(canonical) == expected, name+" body hash")
        return parsed
    table = read("arm3-empirical-k2-results")
    base = read("day60-empirical-results")
    alias = read("p1-frontier-v03-aliasing-results")
    def check_pair(row, ctrl, test, label):
        a, d = row["aBothPass"], row["dBothFail"]
        b, c = row["bArm1Fail"+label+"Pass"], row["cArm1Pass"+label+"Fail"]
        require(a+b+c+d == ctrl["n"] == test["n"] and min(a,b,c,d)>=0, "N")
        require(ctrl["passCount"] == a+c and test["passCount"] == a+b, "margins")
        require(b-c == row["bMinusC"] and b+c == row["bPlusC"], "discordance")
        exact = mc(b,c)
        require(isclose(float(exact),row["twoSidedExactP"],rel_tol=1e-12), "raw exact p")
        return exact
    prompt, hybrid, family = [], [], []
    for m in base["branch2_open_weight_n800_models"]:
        d = m["ittN800"]
        row = d["mcnemar"]
        exact = check_pair(row,d["arm1Baseline"],d["arm2LineageK2"],"Arm2")
        gate = row["bMinusC"] >= 40 and exact < F(1,20)
        require(gate == row["k2GatePassItt800"],"prompt gate")
        prompt.append([m["modelPrefix"],row["bMinusC"],float(exact),gate])
    for m in table["models"]:
        pop = m["ittPrimary"]
        ctrl = pop["arm1Baseline"]
        for arm,v in pop["primaryK2Contenders"].items():
            row, test = v["mcnemar"], v["summary"]
            exact = check_pair(row,ctrl,test,"Contender")
            family.append((exact,row,pop["n"]))
            if arm == "arm3ab_hybrid":
                hybrid.append([m["modelKey"],pop["n"],ctrl["passCount"],test["passCount"],
                               test["condAFailCount"],test["condATotal"]])
    require(len(family) == table["holm_bonferroni_family_size"] == 30,"Holm family")
    adjusted = F(0)
    for i,(p,row,n) in enumerate(sorted(family, key=lambda s:s[0])):
        adjusted = min(F(1),max(adjusted,(len(family)-i)*p))
        require(isclose(float(adjusted),row["holmBonferroniAdjustedP"],rel_tol=1e-12),"Holm p")
        require((row["bMinusC"]*20 >= n and adjusted < F(1,20)) == row["k2HolmGatePass"],"K2")
    aliases = []
    for key,m in alias["models"].items():
        for arm,r in m.items():
            if not arm.startswith("paired_mcnemar"): continue
            b,c = r["b_c1_fail_c2_pass"],r["c_c1_pass_c2_fail"]
            require(r["both_pass"]+r["both_fail"]+b+c == r["n"],"alias counts")
            p = mc(b,c)
            require(round(float(p),8)==r["two_sided_exact_p"],"archived format")
            aliases.append([key,r["n"],b,c,r["two_sided_exact_p"],float(p)])
    return {"sha256":hashes,"prompt_model_delta_p_gate":prompt, "holm_itt_pairs":len(family),
            "hybrid_model_n_baseline_hybrid_controlErrors_controls":hybrid,
            "alias_model_n_b_c_archivedP_exactP":aliases}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pr", type=Path, help="Gyeol-Bench PR 1 checkout at f185df6")
    p.add_argument("--archive", nargs=2, type=Path, metavar=("PUBLIC_DIR", "BENCHMARKS_JSON"))
    args = p.parse_args()
    out = {"design":design()}
    if args.pr: out["tables"] = audit_pr(args.pr)
    if args.archive: out["archive"] = check_archive(*args.archive)
    print(json.dumps(out, indent=2, ensure_ascii=False))
