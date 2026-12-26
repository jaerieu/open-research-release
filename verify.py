"""Read-only integrity check. --quick runs isolated offline examples in a temporary copy."""
import argparse,sys,subprocess,hashlib,json,os,math,shutil,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
def need(value,message):
    if not value: raise ValueError(message)
def check(folder):
    mf=folder/'SHA256SUMS.txt'
    expected={}
    for line in mf.read_text().splitlines():
        h,n=line.split('  ',1)
        need(n not in expected and len(h)==64, n)
        expected[n]=h
    found={}
    for file in folder.rglob('*'):
        n=file.relative_to(folder)
        if folder==root and n.parts[0]=='.git':continue
        need(not file.is_symlink(),str(n))
        if file.is_file() and file!=mf:
            found[n.as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    need(expected==found,'manifest mismatch '+str(folder.name)+' '+str([k for k in found.keys() | expected.keys() if expected.get(k)!=found.get(k)][:5]))
    return found
def compare(a,b):
    if isinstance(a,float) and isinstance(b,(float,int)):
        return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12)
    if type(a)!=type(b):return False
    if isinstance(a,list):return len(a)==len(b) and all(compare(x,y) for x,y in zip(a,b))
    if isinstance(a,dict):return a.keys()==b.keys() and all(compare(a[k],b[k]) for k in a)
    return a==b
def run(base,p,cmd,reference=None):
    env=dict(PATH=os.environ.get('PATH',os.defpath),HOME=str(base.parent),LANG='C.UTF-8',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONOPTIMIZE='')
    r=subprocess.run([sys.executable,'-B',*cmd.split()],cwd=base/p,env=env,stdout=subprocess.PIPE,check=True,timeout=180)
    if reference:need(compare(json.loads(r.stdout),json.loads((base/p/reference).read_bytes())),p+' numerical mismatch')
    print('PASS',p,cmd)
def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'duplicate JSON key '+k)
        d[k]=v
    return d
def finite(v):
    x=float(v)
    need(math.isfinite(x),'nonfinite JSON')
    return x
def read(name):
    return json.loads((root/name).read_bytes(),object_pairs_hook=no_duplicates,
                      parse_constant=finite,parse_float=finite)
def text(v):
    return isinstance(v,str) and bool(v.strip())
def enforce(files,idx,ledger):
    expected={'AVS-01': ('avs', 'VERIFIED'),
              'AVS-02': ('avs', 'REPRODUCED'),
              'AVS-03': ('avs', 'VERIFIED'),
              'AVS-04': ('avs', 'REPRODUCED'),
              'AVS-05': ('avs', 'UNVERIFIED'),
              'AVS-06': ('avs', 'VERIFIED'),
              'AVS-07': ('avs', 'VERIFIED'),
              'AVS-08': ('avs', 'UNVERIFIED'),
              'AVS-09': ('avs', 'VERIFIED'),
              'AVS-10': ('avs', 'VERIFIED'),
              'CCZ-01': ('ccz', 'REPRODUCED'),
              'CCZ-02': ('ccz', 'REFUTED'),
              'CCZ-03': ('ccz', 'UNVERIFIED'),
              'COL-01': ('colab', 'VERIFIED'),
              'COL-02': ('colab', 'REPRODUCED'),
              'COL-03': ('colab', 'VERIFIED'),
              'COL-04': ('colab', 'PARTIALLY_VERIFIED'),
              'COL-05': ('colab', 'VERIFIED'),
              'COL-06': ('colab', 'REPRODUCED'),
              'COL-07': ('colab', 'VERIFIED'),
              'COL-08': ('colab', 'REFUTED'),
              'CPU-01': ('zq-cpu', 'REFUTED'),
              'CPU-02': ('zq-cpu', 'VERIFIED'),
              'CPU-03': ('zq-cpu', 'VERIFIED'),
              'CPU-04': ('zq-cpu', 'REFUTED'),
              'CPU-05': ('zq-cpu', 'UNVERIFIED'),
              'CWC-01': ('codes', 'REPRODUCED'),
              'CWC-02': ('codes', 'VERIFIED'),
              'CWC-03': ('codes', 'VERIFIED'),
              'CWC-04': ('codes', 'VERIFIED'),
              'CWC-05': ('codes', 'VERIFIED'),
              'CWC-06': ('codes', 'UNVERIFIED'),
              'CWC-07': ('codes', 'REPRODUCED'),
              'CWC-08': ('codes', 'VERIFIED'),
              'CWC-09': ('codes', 'REPRODUCED'),
              'CWC-10': ('codes', 'UNVERIFIED'),
              'CWC-11': ('codes', 'UNVERIFIED'),
              'CWC-12': ('codes', 'REFUTED'),
              'DEF-01': ('defensive', 'VERIFIED'),
              'DEF-02': ('defensive', 'PARTIALLY_VERIFIED'),
              'DEF-03': ('defensive', 'VERIFIED'),
              'DEF-04': ('defensive', 'VERIFIED'),
              'DEF-05': ('defensive', 'UNVERIFIED'),
              'EPI-01': ('epistemics', 'VERIFIED'),
              'EPI-02': ('epistemics', 'UNVERIFIED'),
              'GYC-01': ('gyeol-web', 'VERIFIED'),
              'GYC-02': ('gyeol-web', 'VERIFIED'),
              'GYC-03': ('gyeol-web', 'PARTIALLY_VERIFIED'),
              'GYC-04': ('gyeol-web', 'UNVERIFIED'),
              'GYW-01': ('gyeol-web', 'VERIFIED'),
              'GYW-02': ('gyeol-web', 'REFUTED'),
              'GYW-03': ('gyeol-web', 'VERIFIED'),
              'GYW-04': ('gyeol-web', 'PARTIALLY_VERIFIED'),
              'GYW-05': ('gyeol-web', 'VERIFIED'),
              'GYW-06': ('gyeol-web', 'VERIFIED'),
              'HERI-01': ('heri', 'VERIFIED'),
              'HERI-02': ('heri', 'PARTIALLY_VERIFIED'),
              'HERI-03': ('heri', 'REFUTED'),
              'HERI-04': ('heri', 'VERIFIED'),
              'HERI-05': ('heri', 'UNVERIFIED'),
              'HERI-06': ('heri', 'PARTIALLY_VERIFIED'),
              'MAG-01': ('maglev', 'REPRODUCED'),
              'MAG-02': ('maglev', 'VERIFIED'),
              'MAG-03': ('maglev', 'UNVERIFIED'),
              'MAG-04': ('maglev', 'REFUTED'),
              'MAG-05': ('maglev', 'VERIFIED'),
              'MAG-06': ('maglev', 'VERIFIED'),
              'MAG-07': ('maglev', 'REFUTED'),
              'MAG-08': ('maglev', 'REFUTED'),
              'PIX-01': ('pixel', 'VERIFIED'),
              'PIX-02': ('pixel', 'REFUTED'),
              'PIX-03': ('pixel', 'VERIFIED'),
              'PIX-04': ('pixel', 'UNVERIFIED'),
              'PIX-05': ('pixel', 'VERIFIED'),
              'QVM-01': ('qvm', 'PARTIALLY_VERIFIED'),
              'QVM-02': ('qvm', 'REFUTED'),
              'QVM-03': ('qvm', 'REFUTED'),
              'TAI-01': ('theta-ai', 'VERIFIED'),
              'TAI-02': ('theta-ai', 'REFUTED'),
              'TAI-03': ('theta-ai', 'UNVERIFIED'),
              'TH-01': ('theta', 'VERIFIED'),
              'TH-02': ('theta', 'FORMALLY_PROVEN'),
              'TH-03': ('theta', 'UNVERIFIED'),
              'TH-04': ('theta', 'VERIFIED'),
              'TH-05': ('theta', 'REPRODUCED'),
              'TH-06': ('theta', 'REFUTED'),
              'TH-07': ('theta', 'HYPOTHESIS'),
              'TH-08': ('theta', 'DEPRECATED'),
              'TH-09': ('theta', 'REFUTED'),
              'TH-10': ('theta', 'FORMALLY_PROVEN'),
              'TH-11': ('theta', 'VERIFIED'),
              'TH-12': ('theta', 'VERIFIED'),
              'ZQ-01': ('zq-engine', 'VERIFIED'),
              'ZQ-02': ('zq-engine', 'REFUTED'),
              'ZQ-03': ('zq-engine', 'VERIFIED'),
              'ZQ-04': ('zq-engine', 'UNVERIFIED'),
              'ZQ-05': ('zq-engine', 'PARTIALLY_VERIFIED'),
              'ZQ-06': ('zq-engine', 'VERIFIED')}
    from collections import Counter
    from urllib.parse import urlsplit
    from unicodedata import normalize
    bundles={v[0] for v in expected.values()}
    need(len(idx)==15 and {p['id'] for p in idx}==bundles,'projects')
    need(len(ledger)==98 and {c['id']:(c['project'],c['status']) for c in ledger}==expected,'claim identity or status')
    need({p.name for p in root.iterdir() if p.is_dir() and p.name!='.git'}==bundles|{'.github','LICENSES','web'},'root directories')
    need(len({normalize('NFC',k).casefold() for k in files})==len(files),'path aliases')
    for n in files:
        need(not set(Path(n).parts)&{'.git','..'} and not any(c in n for c in '\r\n\\'),'path syntax')
        if n.endswith('.json'): read(n)
    licenses=read('LICENSES/map.json')['files']
    required={n for n in files if n!='LICENSES/map.json' and Path(n).name!='SHA256SUMS.txt'}
    need(set(licenses)==required,'rights coverage')
    for n,r in licenses.items():
        need(all(text(r[k]) for k in ('license','attribution','origin','changes')),n+' rights')
        need(r['license'] not in {'NOASSERTION','NONE','pending'},n+' unresolved')
    def ref(e):
        n=e['path']
        need(n in files and files[n]==e['sha256'],n+' digest')
        need(Path(n).name!='SHA256SUMS.txt','recursive digest')
    for p in idx:
        key=p['id']
        for field,suffix in [('handover','HANDOVER.json'),('readme','README.md')]:
            n=key+'/'+suffix
            need(n in files and p[field]==n,n)
        h=read(p['handover'])
        need(h['project']==key and h['claims']==p['claims'],key+' handover')
        need(dict(Counter(expected[i][1] for i in p['claims']))==p['status_counts'],key+' counts')
        need(p['links'] and all(urlsplit(u).scheme=='https' and urlsplit(u).hostname and
             urlsplit(u).username is None for u in p['links']),key+' links')
    for c in ledger:
        need(all(text(c[k]) for k in ('statement_ko','statement_en','scope_ko','scope_en','method','limitations','evidence_scope')),c['id'])
        need(c['evidence'] and set(c['related'])<=expected.keys(),c['id']+' evidence/links')
        for e in c['evidence']:ref(e)
    data=read('DATA_MANIFEST.json')['files']
    runs=read('VALIDATION_MANIFEST.json')['runs']
    need(data and runs and len({x['path'] for x in data})==len(data),'manifest coverage')
    for e in data:
        ref(e)
        need((root/e['path']).stat().st_size==e['bytes'],e['path']+' length')
    need({r['project'] for r in runs}==bundles,'run coverage')
    for r in runs:
        need(r['inputs'] and r['outputs'] and text(r['gate_id']),r['project']+' run')
        for e in r['inputs']+r['outputs']:ref(e)
    print('PASS public projection, references, licenses and run coverage')


def main():
    need(__debug__,"optimized interpreter")
    ap=argparse.ArgumentParser()
    ap.add_argument('--quick',action='store_true')
    ap.add_argument('--science',action='store_true')
    opt=ap.parse_args()
    files=check(root)
    idx=json.loads((root/'RESEARCH_INDEX.json').read_bytes())['projects']
    ledger=json.loads((root/'CLAIM_LEDGER.json').read_bytes())['claims']
    enforce(files,idx,ledger)
    ids=set()
    for proj in idx:
        p=proj['id']
        check(root/p)
        need(all(x in [q['id'] for q in idx] for x in proj['related']),p)
        need(proj['claims']==[x['id'] for x in ledger if x['project']==p],p)
    for claim in ledger:
        need(claim['id'] not in ids and claim['project'] in [q['id'] for q in idx],claim['id'])
        ids.add(claim['id'])
        for e in claim['evidence']:need(files.get(e['path'])==e['sha256'],e['path'])
    for n in files:
        if n.endswith('.json'):json.loads((root/n).read_bytes())
    print('PASS',len(files),'hashes',len(idx),'projects',len(ids),'claims',flush=True)
    if not (opt.quick or opt.science):return
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)/'kit'
        shutil.copytree(root,base,ignore=shutil.ignore_patterns('.git'))
        if opt.quick:
            for p in ['epistemics','qvm','theta-ai','zq-engine','maglev']:run(base,p,'check.py','results.json')
            run(base,'heri','metrics.py','summary.json')
            run(base,'gyeol-web','selection.py','selection.json')
            run(base,'codes','-m unittest test_codes test_full')
            run(base,'heri','-m unittest test_metrics')
            run(base,'avs','-m unittest discover -s tests -t .')
            run(base,'maglev','-m unittest test_maglev')
        if opt.science:
            for p in ('ccz','colab','pixel'):
                run(base,p,'crosscheck.py' if p=='ccz' else 'check.py','results.json')
            run(base,'colab','-m unittest test_checks')
            run(base,'ccz','verify_ccz3_scipy.py')
            run(base,'defensive','roundtrip.py','roundtrip.json')
if __name__=='__main__':main()
