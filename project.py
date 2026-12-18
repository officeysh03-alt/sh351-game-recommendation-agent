import asyncio,sys,uuid
from typing import TypedDict
from contextlib import asynccontextmanager
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command,interrupt
from config import analyze,ROOT,GAMES
from rag_tools import rank,render,grounded

class State(TypedDict,total=False):
    q:str
    plan:dict
    games:list
    docs:list
    answer:str
    approved:bool
    result:str

def build_graph(call,generate):
    def analysis(s):
        p=analyze(s['q'])
        return dict(plan=p,answer=p['question'])
    def preference(s):
        # The model can suggest a soft preference only. Filters and consent are immutable here.
        p=dict(s['plan'])
        import re
        clean=re.sub(r'^(오늘은 좀 지쳤어|피곤해|녹초야|고르기 귀찮아)[.!。]\s*','',s['q'],count=1)
        p['inferred']=''
        if re.search(r'(목소리|음성).*(전달|소통|대화|주고받|교환)',clean) and not re.search('없이|싫|안쓰|필요없',clean):
            p['activity']=list(dict.fromkeys([*p['activity'],'무전']))
        if generate and re.search('단서|밀고|당기|나눠|나누|주고받|소통|돌아다|키우|기르|목소리|말로',clean):
            p['inferred']=generate.infer(clean)
            if p['inferred']!='없음' and not set(p['activity'])-{'협동'}:
                p['activity']=p['activity']+[p['inferred']]
        return dict(plan=p)
    async def lookup(s):
        p=s['plan']
        if p['listing']:
            ids=await call('wishlist')
            return dict(games=[],answer='관심목록 '+(', '.join(g['title'] for g in GAMES if g['id'] in ids) or '비어 있음'))
        args=dict(filters=p['filters'])
        games=await call('get_game',game_id=p['ids'][0],**args) if p['ids'] else await call('find_games',**args)
        return dict(games=games,answer='' if games else '확인된 후보가 없습니다. 어떤 조건을 바꿀까요?')
    def rag(s):
        games,docs=rank(s['games'],s['plan'])
        return dict(games=games,docs=docs)
    def write(s):
        tired=s['plan']['tired']
        pairs=list(zip(s['games'],s['docs']))[:1 if tired else 3]
        pairs=[(g,grounded(g,d,s['plan']['filters'],generate)) for g,d in pairs]
        return dict(answer=('한 편만 먼저 소개할게요.\n' if tired else '')+'\n\n'.join(render(*pair) for pair in pairs))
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
    for fn in (analysis,preference,lookup,rag,write,approve,save): b.add_node(fn.__name__,fn)
    b.add_edge(START,'analysis')
    b.add_conditional_edges('analysis',lambda s:END if s['answer'] else 'preference')
    b.add_edge('preference','lookup')
    b.add_conditional_edges('lookup',lambda s:'rag' if s['games'] else END)
    b.add_edge('rag','write')
    b.add_conditional_edges('write',lambda s:'approve' if s['plan']['save'] else END)
    b.add_conditional_edges('approve',lambda s:'save' if s['approved'] else END)
    b.add_edge('save',END)
    return b.compile(checkpointer=InMemorySaver())

@asynccontextmanager
async def runtime(db=None,trace=False):
    params=StdioServerParameters(command=sys.executable,args=['-X','utf8',str(ROOT/'mcp_server.py')]+([str(db)] if db else []))
    async with stdio_client(params) as streams,ClientSession(*streams) as session:
        await session.initialize()
        async def call(name,**args):
            r=await session.call_tool(name,args)
            if r.is_error: raise RuntimeError(r.content)
            data=r.structured_content['result']
            if trace: print('MCP',name,args,'→',[x['id'] for x in data] if name in ('find_games','get_game') else data)
            return data
        from rag_tools import make_writer
        generate=make_writer(ROOT.parent/'model.gguf') if '--model' in sys.argv else None
        yield build_graph(call,generate),call

def thread():
    return {'configurable':{'thread_id':uuid.uuid4().hex}}

async def main():
    print('Qwen 로컬 생성' if '--model' in sys.argv else '규칙 응답', ' | 종료하려면 빈 줄')
    async with runtime() as (graph,call):
        while q:=input('질문 > ').strip():
            cfg=thread()
            r=await graph.ainvoke({'q':q},cfg)
            print(r['answer'])
            if r.get('__interrupt__'):
                item=r['__interrupt__'][0].value
                a=input(f"{item['title']} ({item['id']}) 앱 관심목록 저장 [승인/거절] > ")
                print((await graph.ainvoke(Command(resume=a),cfg))['result'])

if __name__=='__main__': asyncio.run(main())


