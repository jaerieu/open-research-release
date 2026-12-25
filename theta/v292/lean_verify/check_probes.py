"""Inspect failure locations instead of treating any nonzero exit as a successful negative test."""
import re,subprocess,tempfile,json
from pathlib import Path
src=Path(__file__).with_name('verify_compiler_rejects_false.sh').read_text()
blocks=re.findall(r"^'(import ThetaV3.*?)(?:'\s*$)",src,re.M|re.S)
assert len(blocks)==16
imp=sorted({line for s in blocks for line in s.splitlines() if line.startswith('import ')})
preamble='\n'.join(imp)+'\nexample : (1 : ℝ) + 1 = 2 := by norm_num\n'
tests=preamble
ids={}
for i,b in enumerate(blocks,1):
    body='\n'.join(line for line in b.splitlines() if not line.startswith('import '))+'\n'
    assert f'false_claim_{i} ' in body or f'false_claim_{i}:' in body
    for v in range(len(tests.splitlines())+1,len(tests.splitlines())+1+len(body.splitlines())): ids[v]=i
    tests+=body
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'Rejection.lean'
    msgs={}
    for text in (preamble,tests):
        path.write_text(text)
        run=subprocess.run(['lake','env','lean','--json',str(path)],capture_output=True,text=True,timeout=240)
        if text==preamble:
            if run.returncode:raise RuntimeError('positive control failed, check imports and environment')
            continue
        assert run.returncode==1
        for line in run.stdout.splitlines():
            j=json.loads(line)
            if j.get('severity')!='error':continue
            key=ids[j['pos']['line']]
            msgs.setdefault(key,[]).append(j['data'].splitlines()[0])
    assert sorted(msgs)==list(range(1,17))
    print(json.dumps(dict(positive_control=True,diagnostics=msgs),indent=2,ensure_ascii=False))
