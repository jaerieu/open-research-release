from pathlib import Path
import json,math
rows=json.loads(Path(__file__).with_name('cells.json').read_text())
assert len(rows)==len(set((r['model'],r['format']) for r in rows))==24
assert all(r['settled']==10 for r in rows)
assert all(0<=r['L']<=1 for r in rows)
print(json.dumps({'cells':len(rows),'settled':sum(r['settled'] for r in rows),
 'completed':sum(r['complete'] for r in rows),'lon':{r['model']:r['L'] for r in rows if r['format']=='lon'}},indent=2))
