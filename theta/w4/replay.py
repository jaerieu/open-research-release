"""Verify checksums, run in a fresh directory and compare all four JSON trees. No network."""
import json, math, shutil, tempfile, sys, hashlib, subprocess,os
from pathlib import Path
def compare(a,b):
    if type(a)!=type(b): raise TypeError((type(a),type(b)))
    if isinstance(a,list):
        assert len(a)==len(b)
        return max((compare(x,y) for x,y in zip(a,b)),default=0)
    if isinstance(a,dict):
        assert set(a)==set(b)
        return max((compare(x,b[k]) for k,x in a.items()),default=0)
    if isinstance(a,float):
        assert math.isclose(a,b,abs_tol=1e-7,rel_tol=1e-8), (a,b)
        return abs(a-b)
    assert a==b
    return 0
here=Path(__file__).resolve().parent
source=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    for name,sha in {'mean.txt':'9ac154ab583ce759c0f7eef3c978c7c70a6ead2d18774caceadf1a350a640585','cov.txt':'252a143274c8a07c78694c119617d36594f6d7965d00319ca611c6ffb886e509'}.items():
        path=source/name
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha, name
        shutil.copy(path,tmp)
    for p in [*here.glob('*.py'),*here.glob('CERT*.json')]: shutil.copy(p,tmp)
    errors={}
    for script,result in [('closure','closure'),('profile_bao','profile'),('control','control'),('sound','sound')]:
        s=subprocess.check_output([sys.executable,'-B',script+'.py'],cwd=tmp,env=dict(os.environ,OPENBLAS_NUM_THREADS='1'))
        if script=='closure': (tmp/'closure.json').write_bytes(s)
        errors[result]=compare(json.loads((tmp/(result+'.json')).read_text()),json.loads((here/(result+'.json')).read_text()))
    print(json.dumps({'max_absolute_difference':errors},indent=2))
