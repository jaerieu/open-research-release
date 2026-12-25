"""Provider smoke test. All keys and secrets remain in child pipes or process memory."""
from subprocess import run,PIPE
from tempfile import TemporaryDirectory
from pathlib import Path
import json, secrets

def call(*args, data=None):
    p=run(['openssl', *args],input=data, stdout=PIPE,stderr=PIPE,timeout=20)
    if p.returncode: raise RuntimeError('OpenSSL did not complete '+args[0])
    return p.stdout

def test():
    out={'provider':call('version').decode().strip(),'cases':[]}
    with TemporaryDirectory() as d:
        for size in (512,768,1024):
            name='ML-KEM-'+str(size)
            key=call('genpkey','-algorithm',name)
            pub=call('pkey','-pubout',data=key)
            # Only a public encapsulation key and a ciphertext use temporary files.
            pk=Path(d)/'public.pem'
            pk.write_bytes(pub)
            ct=Path(d)/'ciphertext.bin'
            ss1=call('pkeyutl','-encap','-pubin','-inkey',str(pk),'-out',str(ct),'-secret','/dev/stdout')
            ss2=call('pkeyutl','-decap','-inkey','/dev/stdin','-in',str(ct),data=key)
            if not ss1 or len(ss1)!=32 or not secrets.compare_digest(ss1,ss2):
                raise ValueError('failed shared-secret agreement')
            out['cases'].append({'algorithm':name,'roundtrip':'PASS','secret_bytes':len(ss1),'ciphertext_bytes':ct.stat().st_size})
            del key, ss1,ss2
    return out
if __name__=='__main__':print(json.dumps(test(),indent=2))
