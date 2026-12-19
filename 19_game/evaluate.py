from project import *
from interpreter import Interpreter,perf_counter
from pathlib import Path
import hashlib,json,psutil
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot():
 return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted([*ROOT.glob('*.py'),*ROOT.glob('data/*.json'),ROOT/'requirements.txt',ROOT/'run.cmd'])}
def dump(o):return json.dumps(o,ensure_ascii=False)
def verify():
 assert snapshot()==json.loads((ROOT/'lock.json').read_text())
 assert digest(ROOT/'test.tsv')==(ROOT/'test.sha256').read_text().strip()
def cases():
 for i,l in enumerate((ROOT/'test.tsv').read_text().splitlines(),1):
  group,intent,mood,topic,stance,allowed,q=l.split('|')
  yield dict(i=i,group=group,gold=dict(intent=intent,mood=mood,topic=topic,stance=stance),allowed=allowed.split(','),q=q)
async def invoke(app,q):
 cfg=thread()
 start=perf_counter()
 r=await app.ainvoke({'q':q},cfg)
 seconds=perf_counter()-start
 p=r['plan']
 out=dict(sec=seconds,plan=p,trace=r.get('trace',[]),ids=[g['id'] for g in r.get('games',[])],
  shown=[x['id'] for x in r.get('shown',[])],answer=r['answer'],audit=r.get('audit',{}),pending=bool(r.get('__interrupt__')))
 return cfg,out
async def compare(m,load):
 with open('trial.jsonl','x',encoding='utf8') as f:
  async with runtime(':memory:') as (a,ca),runtime(':memory:',model=m) as (b,cb):
   for row in cases():
    for k,app,call in [('rule',a,ca),('hybrid',b,cb)]:
     cfg,x=await invoke(app,row['q'])
     if x['pending']:await app.ainvoke(Command(resume='거절'),cfg)
     assert not await call('wishlist')
     row[k]=x
    row['load']=load
    row['peak']=psutil.Process().memory_info().peak_wset
    print(dump(row),file=f,flush=True)
    print(row['i'],round(x['sec'],1),x['shown'],flush=True)
async def demo(m):
 with open('session.jsonl','x',encoding='utf8') as f:
  async with runtime(':memory:',model=m,explain=True) as (app,call):
   q='아직 안 담은 2인 퍼즐 게임 추천'
   save='포탈 2 관심목록에 저장해 줘'
   for question,decision in [(q,None),(save,'거절'),(save,'승인'),(save,'승인'),(q,None),('2인 퍼즐 탐험 추천',None),('지금은 말할 수가 없어. 둘이 할 퍼즐 게임 찾아줘',None)]:
    before=await call('wishlist')
    cfg,x=await invoke(app,question)
    during=await call('wishlist')
    result=''
    if x['pending']:result=(await app.ainvoke(Command(resume=decision or '거절'),cfg))['result']
    after=await call('wishlist')
    record=dict(q=question,decision=decision,before=before,during=during,after=after,result=result,**x)
    print(dump(record),file=f,flush=True)
    print(question,x['audit'],after,flush=True)
if __name__=='__main__':
 if '--lock' in sys.argv:
  with open('lock.json','x',encoding='utf8') as out:print(dump(snapshot()),file=out)
 else:
  verify()
  start=perf_counter()
  m=Interpreter()
  elapsed=perf_counter()-start
  if '--demo' not in sys.argv:asyncio.run(compare(m,elapsed))
  if '--trial' not in sys.argv:asyncio.run(demo(m))
