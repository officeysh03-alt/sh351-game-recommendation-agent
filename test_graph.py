import asyncio,sys
from project import runtime,thread,Command,GAMES
from rag_tools import retrieve

async def test():
    assert len({g['id'] for g in GAMES})==20
    for g in GAMES: retrieve(g)
    if '--model' in sys.argv: print('실제 LangGraph + MCP + RAG + Qwen2.5 0.5B Instruct Q4_K_M')
    else: print('실제 MCP stdio · LangGraph · 문서 검색 · 규칙 응답 · LLM 미사용')
    async with runtime(':memory:',True) as (graph,call):
        async def query(q):
            print('입력',q)
            cfg=thread()
            r=await graph.ainvoke({'q':q},cfg)
            print(r['answer'])
            return r,cfg
        q='아직 안 담은 2인 퍼즐 게임 추천해 줘'
        a,_=await query(q)
        b,_=await query('오늘은 좀 지쳤어. '+q)
        assert a['games']==b['games'] and a['plan']['filters']==b['plan']['filters']
        assert [s['answer'].count('https://') for s in (a,b)]==[3,1]
        assert all('퍼즐' in g['tags'] and any(2 in (v or []) for v in g['modes'].values()) for g in a['games'])
        print('후보 수',len(a['games']),'응답 글자 수',len(a['answer']),len(b['answer']))
        for decision,expected in [('거절',[]),('승인',['620']),('승인',['620'])]:
            before=await call('wishlist')
            r,cfg=await query('포탈 2 담아줘')
            item=r['__interrupt__'][0].value
            print('승인 대기',item['title'],item['id'])
            assert item['id']=='620' and await call('wishlist')==before
            out=await graph.ainvoke(Command(resume=decision),cfg)
            print(decision,out['result'])
            assert await call('wishlist')==expected
        c,_=await query(q)
        assert c['games']==a['games'][1:]
        for text in ['포탈 시리즈 담아줘','15인 퍼즐 추천']:
            r,_=await query(text)
            assert r['answer'].count('?')==1 and not r.get('__interrupt__')
        r,_=await query('한국어 자막 온라인 2인 요리 게임 추천')
        assert [x['id'] for x in r['games']]==['728880']
        print('검사 완료')
if __name__=='__main__': asyncio.run(test())

