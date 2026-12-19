from project import *
from rag_tools import retrieve
import json
async def test():
 rows=[]
 assert len(set(g['id'] for g in GAMES))==20 and all(retrieve(g) for g in GAMES)
 async with runtime(':memory:') as (app,call):
  for action in ['거절','네','승인','승인']:
   cfg=thread()
   before=await call('wishlist')
   a=await app.ainvoke({'q':'피곤해. 포탈 2 저장해'},cfg)
   during=await call('wishlist')
   item=a['__interrupt__'][0].value
   assert item['id']=='620' and before==during
   b=await app.ainvoke(Command(resume=action),cfg)
   after=await call('wishlist')
   assert after==(['620'] if action=='승인' else before)
   rows.append(dict(action=action,before=before,during=during,after=after,result=b['result'],item=item))
  for q in ['아직 안 담은 2인 퍼즐 추천','포탈 2는 말고 다른 2인 퍼즐 추천','포탈 2랑 포탈 중 하나 담아줘','포탈 2 저장하지 마','음성 채팅은 꼭 필요한 2인 퍼즐 추천','2인 퍼즐 추천','피곤해. 2인 퍼즐 추천','2인 퍼즐 4인 추천','2인 퍼즐 농사 추천']:
   a=await app.ainvoke({'q':q},thread())
   assert not a.get('__interrupt__')
   ids=[g['id'] for g in a.get('games',[])]
   if '말고' in q or '안 담은' in q:assert '620' not in ids and ids
   if '하나' in q or '4인' in q:assert a['answer'].count('?')==1 and not ids
   if '음성' in q:assert ids and all('무전' in g['activities'] for g in a['games'])
   rows.append(dict(q=q,ids=ids,answer=a['answer'],retry=a.get('retry')))
 assert rows[9]['ids']==rows[10]['ids']
 print([(r.get('q'),r.get('ids'),r.get('retry')) for r in rows])
 open('checks.json','w',encoding='utf8').write(json.dumps(rows,ensure_ascii=False,indent=2))
asyncio.run(test())
