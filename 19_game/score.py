import json,statistics
from pathlib import Path
from evaluate import cases,verify
verify()
rows=list(map(json.loads,Path('trial.jsonl').read_text().splitlines()))
assert len(rows)==len(list(cases()))
for r,gold in zip(rows,cases()):
 assert all(r[k]==v for k,v in gold.items())
def field(r,k):return r['hybrid']['plan']['raw'] if k=='raw' else r[k]['plan']['fields']
def score(rows):
 return [sum(field(r,k)==r['gold'] for r in rows) for k in ('rule','raw','hybrid')]
print('total',score(rows))
for g in sorted(set(r['group'] for r in rows)):
 print(g,score([r for r in rows if r['group']==g]))
for f in rows[0]['gold']:
 print(f,[sum((field(r,k) or {}).get(f)==r['gold'][f] for r in rows) for k in ('rule','raw','hybrid')])
for k in ('rule','hybrid'):
 s=[r for r in rows if r['group']=='B']
 print(k,'top',sum(bool(r[k]['shown']) and r[k]['shown'][0] in r['allowed'] for r in s),'all',sum(i in r['allowed'] for r in s for i in r[k]['shown']),sum(len(r[k]['shown']) for r in s))
 print('median',statistics.median(r[k]['sec'] for r in rows),'warm',statistics.median(r[k]['sec'] for r in rows[1:]))
for r in rows:
 a,b=r['rule'],r['hybrid']
 print(r['i'],a['shown'],b['shown'],b['plan']['changes'],{k:v for k,v in field(r,'hybrid').items() if r['gold'][k]!=v},b['pending'])
