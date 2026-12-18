import json
from config import ROOT
DOCS=json.loads((ROOT/'data/docs.json').read_text('utf8'))

def retrieve(g):
    doc=DOCS[g['id']]
    assert doc['url']==g['url'] and doc['date']==g['date']
    return doc

def render(g,doc):
    def count(ns):
        if not ns: return '인원 미확인'
        return (str(ns[0]) if len(ns)==1 else f'{ns[0]}~{ns[-1]}')+'인'
    modes=', '.join(k+' '+count(v) for k,v in g['modes'].items())
    lang=' · '.join(label+(' ✓' if g[key] else ' 미표시') for key,label in [('ui','한국어 UI'),('sub','한국어 자막')])
    return f"{g['title']} | {'·'.join(g['tags'])} | {modes}\n{doc['text']}\n{lang} | Steam {doc['date']} {doc['url']}"



from functools import lru_cache

def rank(games,p):
    f=p['filters']
    wants=set(p['activity'])
    if f['n']==1 or f['mode']=='싱글': wants.add('싱글')
    def key(g):
        doc=retrieve(g)
        texts=[dict(keys=[],text=doc['text'])]+doc['passages']
        if g['id']=='620':
            if '싱글' in wants: texts=texts[-1:]
            else: texts=texts[:-1]
        def overlap(t):
            return sorted(w for w in wants if w in t["keys"] or w in t["text"])
        best=max(texts,key=lambda t:(len(overlap(t)),len(wants.intersection(t["keys"]))))
        hits=overlap(best)
        modes=[k for k,v in g['modes'].items() if (not f['mode'] or f['mode']==k)
               and (not f['n'] or f['n'] in (v or [])) and (not f['coop'] or k!='싱글')]
        doc=dict(doc,text=best['text'],hits=hits,matched=modes)
        return (-len(hits),-len(modes),int(g['id'])),g,doc
    ranked=sorted(map(key,games))
    return [g for _,g,d in ranked],[d for _,g,d in ranked]

def reason(g,d,f):
    if d['hits']:
        phrases={'무전':'목소리로 단서를 주고받고 싶을 때 적합합니다.', '역할':'각자 다른 일을 맡고 싶을 때 적합합니다.',
                 '물리':'직접 물체를 움직이는 퍼즐을 원할 때 적합합니다.', '구조':'구조 임무를 함께 하고 싶을 때 적합합니다.'}
        return phrases.get(d['hits'][0],'관련 활동 · '+', '.join(d['hits']))
    if f['n']==1: return '혼자 플레이할 수 있습니다.'
    if f['n'] and len(d['matched'])>=2:
        return f"{f['n']}인이 "+' 또는 '.join(d['matched'])+' 방식으로 할 수 있습니다.'
    if f['n']: return f"{d['matched'][0]} {f['n']}인 조건에 맞습니다."
    return '분류는 '+'·'.join(g['tags'])+'입니다.'

def grounded(g,d,f,model):
    fact=d['text']
    why=reason(g,d,f)
    text=model.compose(fact,why) if model else fact+' '+why
    if d.get('notice') and d['notice'] not in text: text+=' '+d['notice']
    return dict(d,text=text)

class LocalModel:
    def __init__(self,path):
        from llama_cpp import Llama
        self.llm=Llama(model_path=str(path),n_ctx=1024,n_threads=4,seed=42,verbose=False)

    @lru_cache(maxsize=128)
    def choose(self,task,options):
        from llama_cpp import LlamaGrammar
        grammar=LlamaGrammar.from_string('root ::= '+' | '.join(json.dumps(x,ensure_ascii=False) for x in options),verbose=False)
        prompt=('<|im_start|>system\nSelect the best answer. Return just the answer.<|im_end|>\n'
                '<|im_start|>user\n'+task+'<|im_end|>\n<|im_start|>assistant\n')
        out=self.llm(prompt,grammar=grammar,max_tokens=220,temperature=0,stop=['<|im_end|>'])['choices'][0]['text'].strip()
        if out not in options: raise ValueError('근거 범위를 벗어난 출력')
        return out

    def infer(self,q):
        labels=('무전','역할','물리','탈출','구조','탐험','농사','요리','카드','점프','없음')
        prompt='활동 분류. 서로 말로 단서를 전달 → 무전, 물건을 밀고 당기기 → 물리, 일을 나눠 하기 → 역할. 해당 없으면 없음. '+q+' →'
        return self.choose(prompt,labels)

    def compose(self,fact,why):
        return self.choose('플레이 활동과 추천 이유를 한 문단으로 안내하세요. '+fact+' '+why,(fact+' '+why,why+' '+fact))

make_writer=LocalModel
