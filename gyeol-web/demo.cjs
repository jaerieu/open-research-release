// Run only the reviewed app.js, inside an otherwise offline Node session.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(process.argv[2]);
assert.equal(require("node:crypto").createHash("sha256").update(source).digest("hex"),
  "0be17a7472214e1c474bbb6f711b7c00eb30936c02dc058c75cfb1c48edff9e4");
const ctx = Object.create(null);
vm.runInNewContext(source.toString("utf8"), ctx, {timeout: 2000});
const api = ctx.GyeolBenchVerifierDemo;
const cases = api.SCENARIOS;
assert.equal(cases.length,4);
const facts = cases.map((c, i) => {
  const {num,den} = c.computeOracle().truthCanonical;
  assert.equal(num, [773150000n,36n,385n,773150000n][i]);
  assert.equal(den,1n);
  const good = api.evaluateCandidateAgainstScenario(c,c.validCandidate);
  const bad = api.evaluateCandidateAgainstScenario(c,c.probeCandidate);
  assert.equal(good.ok,true); assert.equal(bad.ok,false);
  return [c.id, Number(num), c.canonicalUnit, good.code, bad.code];
});
const s3 = JSON.parse(cases[2].validCandidate);
const s1 = JSON.parse(cases[0].validCandidate);
const added = {...s1,depends_on:[...s1.depends_on, "unrelated"]};
const long = "9007199254740993";
const viaNumber = api.parseStrictRationalLiteral(JSON.parse(long)).num.toString();
const viaString = api.parseStrictRationalLiteral(long).num.toString();
const got = {facts, sameIdInS3:s3.depends_on.includes(s3.step_id),
    extraPointerAccepted:api.evaluateCandidateAgainstScenario(cases[0], JSON.stringify(added)).ok,
    viaNumber, viaString};
assert.equal(got.sameIdInS3,true);
assert.equal(got.extraPointerAccepted,true);
assert.notEqual(viaNumber,viaString);
console.log(JSON.stringify(got,null,2));
