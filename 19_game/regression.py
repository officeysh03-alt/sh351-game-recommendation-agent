from project import *
import json
async def main():
 rows=[json.loads(t) for t in (ROOT.parent/'16_game/raw.jsonl').read_text().splitlines()]
 rows += [dict(q=r['q'],raw=r['model']['p']['raw']) for r in map(json.loads,(ROOT.parent/'18_audit/audit.jsonl').read_text().splitlines())]
 class Replay:
  def interpret(self,q):return row['raw']
 async with runtime(':memory:',model=Replay()) as (app,call):
  out=[]
  for i,row in enumerate(rows,1):
   cfg=thread()
   a=await app.ainvoke({'q':row['q']},cfg)
   r=dict(i=i,q=row['q'],fields=a['plan']['fields'],ids=[g['id'] for g in a.get('shown',[])],answer=a['answer'],trace=a.get('trace'))
   if a.get('__interrupt__'):await app.ainvoke(Command(resume='거절'),cfg)
   if r['fields']!=row.get('gold') or i in (1,33,41,42):print(i,r['fields'],r['ids'])
   out.append(r)
  for q in ['2인 퍼즐 탐험 추천','2인 퍼즐 농사 추천']:
   row={'raw':dict(intent='search',mood='neutral',topic='none',stance='none')}
   a=await app.ainvoke({'q':q},thread())
   print(q,a['trace'],a['answer'][:50])
   out.append(dict(q=q,trace=a['trace'],answer=a['answer']))
  (ROOT/'regression.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
  assert out[0]['ids']==out[32]['ids']
  assert out[53]['fields']['mood']=='self' and out[55]['ids']==['620'] and out[56]['fields']['topic']=='roles'
  assert out[-2]['trace'][-1]['backed'] and not out[-1]['trace'][-1]['backed']
  assert all('620' not in out[i-1]['ids'] for i in (35,))
asyncio.run(main())
