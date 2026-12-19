import json,csv,statistics,hashlib
from pathlib import Path
base=Path('19_game')
dest=Path('20_review')
load=lambda p:[json.loads(l) for l in (base/p).read_text().splitlines()]
rows=load('trial.jsonl')
assert len(rows)==32
for name,h in json.loads((base/'lock.json').read_text()).items():assert hashlib.sha256((base/name).read_bytes()).hexdigest()==h
assert hashlib.sha256((base/'test.tsv').read_bytes()).hexdigest()==(base/'test.sha256').read_text().strip()
def labels(r,k):return r['hybrid']['plan']['raw'] if k=='raw' else r[k]['plan']['fields']
def correct(r,k):return labels(r,k)==r['gold']
def match(r,k):
 a=r[k]
 if r['group']=='D':return a['shown']==r['allowed'] and not a['pending']
 if r['group']=='E':return a['answer'].startswith('관심목록 ') and not a['pending']
 if r['group']=='F':return a['pending'] and a['shown']==r['allowed']
 if r['group']=='B':return bool(a['shown']) and a['shown'][0] in r['allowed']
 return None
def ids(cond):return [r['i'] for r in rows if cond(r)]
def simple(x):return ' | '.join(x.values()) if x else '-'
with (dest/'evidence.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow(['번호','군','질문','정답','규칙','모델 원출력','결합','규칙 정답','원출력 정답','결합 정답','변경 필드','허용 ID','규칙 표시','결합 표시','규칙 행동 일치(B,D,E,F)','결합 행동 일치(B,D,E,F)','규칙 초','결합 초','승인 대기','결합 응답'])
 for r in rows:
  a,b=r['rule'],r['hybrid']
  w.writerow([r['i'],r['group'],r['q'],simple(r['gold']),*[simple(labels(r,k)) for k in ['rule','raw','hybrid']],*[int(correct(r,k)) for k in ['rule','raw','hybrid']],','.join(b['plan']['changes']),','.join(r['allowed']),','.join(a['shown']),','.join(b['shown']),match(r,'rule'),match(r,'hybrid'),round(a['sec'],4),round(b['sec'],4),b['pending'],b['answer']])
s={}
s['action']={g:[sum(match(r,k) for r in rows if r['group']==g) for k in ('rule','hybrid')] for g in 'BDEF'}
s['better']=ids(lambda r:correct(r,'hybrid') and not correct(r,'rule'))
s['worse']=ids(lambda r:not correct(r,'hybrid') and correct(r,'rule'))
s['changed']=ids(lambda r:labels(r,'rule')!=labels(r,'hybrid'))
s['remaining']=ids(lambda r:not correct(r,'hybrid'))
s['first']=ids(lambda r:r['rule']['shown'] and r['hybrid']['shown'] and r['rule']['shown'][0]!=r['hybrid']['shown'][0])
s['total']=[sum(correct(r,k) for r in rows) for k in ('rule','raw','hybrid')]
s['times']=[statistics.median(r[k]['sec'] for r in rows) for k in ('rule','hybrid')]
s['peak']=max(r['peak'] for r in rows)/2**30
s['fields']={f:ids(lambda r:labels(r,'rule')[f]!=labels(r,'hybrid')[f]) for f in rows[0]['gold']}
s['groups']={g:[sum(correct(r,k) for r in rows if r['group']==g) for k in ('rule','raw','hybrid')] for g in 'ABCDEF'}
print(s)
(dest/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2))
if (base/'session.jsonl').exists():
 for r in load('session.jsonl'):
  print(round(r['sec'],2),r['q'],r['audit'].get('draft'),r['audit'].get('status'),r['before'],r['during'],r['after'],r['shown'])
