import re,asyncio,sys,uuid
from typing import TypedDict
from contextlib import asynccontextmanager
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command,interrupt
from config import ROOT,GAMES
from policy import plan
from rag_tools import inspect_passages,render,grounded,explanation

class State(TypedDict,total=False):
    q:str
    plan:dict
    games:list
    decision:dict
    pool:list
    trace:list
    retry:bool
    audit:dict
    shown:list
    docs:list
    answer:str
    approved:bool
    result:str

def build_graph(call,model,explain=False):
    def analysis(s):
        p=plan(s['q'],model)
        return dict(plan=p,answer=p['question'])
    def supervisor(s):
        p=dict(s['plan'])
        action='wishlist' if p['listing'] else 'get_game' if p['ids'] else 'find_games'
        wanted=sorted((set(p['activity'])|set(p['filters']['required']))-{'협동'})
        return dict(plan=p,retry=False,decision=dict(tool=action,goals=wanted,
                    limit=1 if p['tired'] else 3,authorize=p['save']),
                    trace=[dict(node='supervisor',tool=action,goals=wanted)])
    async def lookup(s):
        p=s['plan']
        if s['decision']['tool']=='wishlist':
            ids=await call('wishlist')
            return dict(games=[],answer='관심목록 '+(', '.join(g['title'] for g in GAMES if g['id'] in ids) or '비어 있음'))
        args=dict(filters=p['filters'])
        games=await call(s['decision']['tool'],**args,**({'game_id':p['ids'][0]} if p['ids'] else {}))
        if not games and p['ids']:
            found=await call('get_game',game_id=p['ids'][0],filters=dict(n=0,tags=[],mode='',ui=False,sub=False,unseen=False,coop=False))
            if found:
                g=found[0]
                return dict(games=[],answer='요청 조건은 확인되지 않습니다.'+(' 저장하지 않았습니다.' if p['save'] else '')+'\n'+
                            render(g,dict(text='상점에서 확인한 모드와 언어입니다.',url=g['url'],date=g['date'])))
        return dict(games=games,answer='' if games else '확인된 후보가 없습니다. 어떤 조건을 바꿀까요?')
    def rag(s):
        pool=s['games']
        pairs=inspect_passages(pool,s['plan'],s['retry'])
        return dict(pool=pool,games=[g for g,d in pairs],docs=[d for g,d in pairs],
                trace=s['trace']+[dict(node='documents',deep=s['retry'],candidates=[g['id'] for g in pool],
                    backed=[g['id'] for g,d in pairs])])
    def validate(s):
        if s['decision']['goals'] and not s['retry'] and not s['plan']['ids'] and len(s['games'])<min(3,len(s['pool'])):
            return dict(retry=True)
        if not s['games']:
            return dict(answer='요청한 활동의 근거가 없습니다. 어떤 조건을 바꿀까요?',retry=False)
        for g,d in zip(s['games'],s['docs'],strict=True):
            if g['id'] in s['plan']['filters']['blocked'] or g['url']!=d['url']:
                return dict(answer='출처 검증 실패로 중단했습니다.')
        return dict(retry=False)
    async def investigate(s):
        p=s['plan']
        # The second worker searches detailed passages rather than repeating the same tag test.
        fresh=await call('find_games',filters=p['filters'])
        return dict(games=fresh,trace=s['trace']+[dict(node='supervisor',action='expand_passages')],
                    answer='' if fresh else '후보가 변경됐습니다. 조건을 다시 알려주시겠어요?')
    def write(s):
        p=s['plan']
        pairs=list(zip(s['games'],s['docs']))[:s['decision']['limit']]
        audit={}
        if explain and model and pairs:
            g,d=pairs[0]
            text,status,draft=explanation(model,p['focus'],g,d)
            audit=dict(status=status,draft=draft,source=d['text'])
            pairs[0]=(g,dict(d,text=text))
        pairs=[(g,grounded(g,d,p)) for g,d in pairs]
        prefix='한 편만 먼저 소개할게요.\n' if p['tired'] and len(s['games'])>1 else ''
        return dict(shown=[dict(id=g['id'],**d) for g,d in pairs],audit=audit,
                    answer=prefix+'\n\n'.join(render(*pair) for pair in pairs))
    def approve(s):
        g=s['games'][0]
        decision=interrupt(dict(id=g['id'],title=g['title'],preview=s['answer']))
        return dict(approved=decision=='승인',result='저장 취소' if decision!='승인' else '승인')
    async def save(s):
        i=s['games'][0]['id']
        result=await call('add_game',game_id=i,approved=s['approved'])
        ids=await call('wishlist')
        if i not in ids: raise RuntimeError('저장 확인 실패')
        return dict(result=f"{result} · 재조회 {ids}")
    b=StateGraph(State)
    for fn in (analysis,supervisor,lookup,rag,validate,investigate,write,approve,save): b.add_node(fn.__name__,fn)
    b.add_edge(START,'analysis')
    b.add_conditional_edges('analysis',lambda s:END if s['answer'] else 'supervisor')
    b.add_edge('supervisor','lookup')
    b.add_conditional_edges('lookup',lambda s:'rag' if s['games'] else END)
    b.add_edge('rag','validate')
    b.add_conditional_edges('validate',lambda s:END if s['answer'] else 'investigate' if s['retry'] else 'write')
    b.add_conditional_edges('investigate',lambda s:END if s['answer'] else 'rag')
    b.add_conditional_edges('write',lambda s:'approve' if s['decision']['authorize'] else END)
    b.add_conditional_edges('approve',lambda s:'save' if s['approved'] else END)
    b.add_edge('save',END)
    return b.compile(checkpointer=InMemorySaver())

@asynccontextmanager
async def runtime(db=None,trace=False,model=None,explain=False):
    params=StdioServerParameters(command=sys.executable,args=['-X','utf8',str(ROOT/'mcp_server.py')]+([str(db)] if db else []))
    async with stdio_client(params) as streams,ClientSession(*streams) as session:
        await session.initialize()
        async def call(name,**args):
            r=await session.call_tool(name,args)
            if r.is_error: raise RuntimeError(r.content)
            data=r.structured_content['result']
            if trace: print('MCP',name,args,'→',[x['id'] for x in data] if name in ('find_games','get_game') else data)
            return data
        yield build_graph(call,model,explain),call

def thread():
    return {'configurable':{'thread_id':uuid.uuid4().hex}}

async def main():
    print('Qwen 로컬 문맥 해석' if '--model' in sys.argv else '규칙 응답', ' | 종료하려면 빈 줄')
    from interpreter import Interpreter
    model=Interpreter() if '--model' in sys.argv else None
    async with runtime(model=model,explain=bool(model)) as (graph,call):
        while q:=input('질문 > ').strip():
            cfg=thread()
            r=await graph.ainvoke({'q':q},cfg)
            print('처리 경로',r.get('trace',[]))
            print(r['answer'])
            print('해석',r['plan']['fields'],'모델 반영',r['plan']['changes'],r.get('audit',{}).get('status',''))
            if r.get('__interrupt__'):
                item=r['__interrupt__'][0].value
                a=input(f"{item['title']} ({item['id']}) 앱 관심목록 저장 [승인/거절] > ")
                print((await graph.ainvoke(Command(resume=a),cfg))['result'])

if __name__=='__main__': asyncio.run(main())


