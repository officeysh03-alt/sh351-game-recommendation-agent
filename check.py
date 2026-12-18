import asyncio
from project import runtime,thread,Command,GAMES
from config import analyze

async def check():
    async with runtime(':memory:') as (app,call):
        for g in GAMES:
            for name in [g['title'],*g['aliases']]:
                assert analyze(name)['ids']==[g['id']], name
            out=await app.ainvoke({'q':g['title']+'에서 뭐 해?'},thread())
            assert g['url'] in out['answer'],g['title']
        print('20 titles plus alias identification OK')
        for decision in ['네','거절','approve','']:
            cfg=thread()
            r=await app.ainvoke({'q':'오늘은 피곤해. 포탈2 담아줘'},cfg)
            assert r['__interrupt__'][0].value['id']=='620'
            assert await call('wishlist')==[]
            await app.ainvoke(Command(resume=decision),cfg)
            assert await call('wishlist')==[]
        print('4 non-approval inputs unchanged')
        for q in ['친구와 둘이 할 퍼즐 게임','오늘은 피곤해. 2인 퍼즐 추천','아직 안 담은 게임','포탈2 담지 마']:
            r=await app.ainvoke({'q':q},thread())
            assert r['games'] and not r.get('__interrupt__')
        print('4 read-only paths OK')
asyncio.run(check())
