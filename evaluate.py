import sys,asyncio
from project import runtime,thread,Command
from config import GAMES,analyze
from rag_tools import retrieve

async def run():
    for g in GAMES: retrieve(g)
    assert len(set(g['id'] for g in GAMES))==20
    print('문서 대조 20/20', 'Qwen2.5 0.5B Q4_K_M' if '--model' in sys.argv else '규칙')
    async with runtime(':memory:',True) as (graph,call):
        async def ask(q):
            print('입력',q)
            r=await graph.ainvoke({'q':q},thread())
            print('판단',r['plan']['evidence'],r['plan'].get('inferred'),r['plan']['activity'])
            print(r['answer'])
            assert not r.get('__interrupt__')
            return r
        for q,prefix,n in [('아직 안 담은 2인 퍼즐 게임 추천해 줘','오늘은 좀 지쳤어. ',5),
                           ('2인 요리 추천','피곤해. ',2),('혼자 할 액션 추천','녹초야. ',5),
                           ('한국어 자막 온라인 2인 퍼즐 추천','고르기 귀찮아. ',5)]:
            a,b=await ask(q),await ask(prefix+q)
            assert a['games']==b['games'] and len(a['games'])==n
            assert a['plan']['filters']==b['plan']['filters'] and a['docs']==b['docs']
            assert not a['plan']['tired'] and b['plan']['tired']
            assert [r['answer'].count('https://') for r in (a,b)]==[min(n,3),1]
            print('비교',q,n,len(a['answer']),len(b['answer']),[g['id'] for g in a['games']])
        for q in ['오늘은 고르기 지친 게 아니야. 2인 퍼즐 추천','피곤하지 않아. 2인 퍼즐 추천']:
            a=await ask(q)
            assert not a['plan']['tired'] and a['answer'].count('https://')==3
        for q in ['스팀에서 둘이 할 공포 게임 추천','포탈 시리즈 담아줘','15인 퍼즐 추천','2인 레이싱 추천']:
            a=await ask(q)
            assert a['answer'].count('?')==1 and not a.get('games')
        for q,i in [('무전','582500'),('역할','677160'),('물리','477160'),('구조 신호','865360')]:
            a=await ask(q+' 중심의 2인 퍼즐 추천')
            assert a['games'][0]['id']==i
        for q in ['서로 말로 단서를 전달하는','물건을 밀고 당기는','일을 나눠 하는']:
            a=await ask(q+' 2인 퍼즐 추천')
            print('추론',q,a['plan']['inferred'],a['games'][0]['title'])
        if '--model' in sys.argv:
            for q,expected in [('목소리로 정보를 주고받는','무전'),('상자를 밀고 길을 만드는','물리'),('둘이 작업을 나누는','역할')]:
                a=await ask(q+' 2인 퍼즐 추천')
                assert expected in a['plan']['activity']
                print('새 표현',q,'기대',expected,'출력',a['plan']['inferred'],a['games'][0]['title'])
        a=await ask('포탈2 혼자 할 때 뭐 해?')
        assert '혼자 할 때' in a['answer']
        assert await call('wishlist')==[]
        print('확장 검사 완료')
if __name__=='__main__': asyncio.run(run())

