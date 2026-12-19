import json
from config import ROOT
DOCS=json.loads((ROOT/'data/docs.json').read_text('utf8'))

def retrieve(g):
    doc=DOCS[g['id']]
    if (doc['url'],doc['date'])!=(g['url'],g['date']): raise ValueError('출처 불일치')
    return doc

def render(g,doc):
    def count(ns):
        if not ns: return '인원 미확인'
        return (str(ns[0]) if len(ns)==1 else f'{ns[0]}~{ns[-1]}')+'인'
    modes=', '.join(k+' '+count(v) for k,v in g['modes'].items())
    lang=' · '.join(label+(' ✓' if g[key] else ' 미표시') for key,label in [('ui','한국어 UI'),('sub','한국어 자막')])
    extra="\n비음성 협동 근거 · "+doc["nonvoice"]["date"]+" "+doc["nonvoice"]["url"] if doc.get("use_voice_source") else ""
    if doc.get('secondary'): extra+='\n보충 근거 · '+doc['secondary']['date']+' '+doc['secondary']['url']
    return f"{g['title']} | {'·'.join(g['tags'])} | {modes}\n{doc['text']}\n{lang} | Steam {doc['date']} {doc['url']}{extra}"





def reason(g,d,f):
    if d['hits']:
        phrases={'무전':'목소리로 단서를 주고받고 싶을 때 적합합니다.', '역할':'각자 다른 일을 맡고 싶을 때 적합합니다.',
                 '물리':'물리 작용을 활용하는 퍼즐입니다.', '구조':'구조 임무를 함께 하고 싶을 때 적합합니다.'}
        return phrases.get(d['hits'][0],'관련 활동 · '+', '.join(d['hits']))
    if f['n']==1: return '혼자 플레이할 수 있습니다.'
    if f['n'] and len(d['matched'])>=2:
        return f"{f['n']}인이 "+' 또는 '.join(d['matched'])+' 방식으로 할 수 있습니다.'
    if f['n']: return f"{d['matched'][0]} {f['n']}인 조건에 맞습니다."
    return '분류는 '+'·'.join(g['tags'])+'입니다.'

def stems(text):
    # General Korean two-character substrings, never span a word boundary.
    import re
    words=[re.sub(r'(?<=..)(?:는|은|을|를|이|가|의|과|와|에|도)$','',w)
           for w in re.findall('[가-힣]+',text)]
    stop=set('에서 으로 게임 추천 한다 하는 하고 할수 있어 싶어 함께 서로 사람 인용 퍼즐 둘이 있는 합니 니다 하는 으며 에서 주는 시켜 이나 처럼 하며 하는 으로 에게 내가 우리 에서 에서'.split())
    return {w[i:i+2] for w in words for i in range(len(w)-1)}-stop

def support(query,pool):
    # Weight a fragment by the number of different titles whose passages contain it.
    parts=[stems(text) for _,text in pool]
    terms=stems(query)
    freq={t:len({gid for (gid,_),ps in zip(pool,parts) if t in ps}) for t in terms}
    return [round(sum(1/freq[t] for t in terms.intersection(ps)),4) for ps in parts]

def passages(g,f):
    d=retrieve(g)
    if (f['n']==1 or f['mode']=='싱글') and d.get('solo'):
        return [dict(text=d['solo'],keys=['싱글'])]
    if f['no_voice'] and g['voice']=='alternative' and f['n']!=1:
        return [dict(text=d['nonvoice']['text'],keys=['비음성'])]
    return [dict(text=d['text'],keys=[])]+[t for t in d['passages'] if '싱글' not in t['keys']]

def rank(games,p):
    f=p['filters']
    wants=(set(p['activity'])|set(f['required']))-{'협동'}
    pool=[(g['id'],part['text']) for g in games for part in passages(g,f)]
    scores=iter(support(p['focus'],pool))
    ranked=[]
    for g in games:
        modes=[k for k,v in g['modes'].items() if (not f['mode'] or f['mode']==k)
               and (not f['n'] or f['n'] in (v or [])) and (not f['coop'] or k!='싱글')]
        options=[]
        for t in passages(g,f):
            hits=sorted(w for w in wants if w in t['keys'] or w in t['text'])
            options.append(((len(hits),next(scores),len(wants.intersection(t['keys']))),t,hits))
        key,part,hits=max(options,key=lambda a:a[0])
        matched=sorted(wants.intersection(g['activities'])|set(hits))
        doc=dict(retrieve(g),text=part['text'],hits=hits,matched=modes,topics=matched,
                 use_voice_source='비음성' in part['keys'],score=key[1])
        ranked.append(((-len(matched),-key[1],-len(modes),int(g['id'])),g,doc))
    ranked.sort(key=lambda x:x[0])
    return [g for _,g,d in ranked],[d for _,g,d in ranked]

def grounded(g,d,p):
    text=d['text']
    if d.get('notice') and d['notice'] not in text.replace('「','').replace('」',''): text+=' '+d['notice']
    if not p['ids']:
        text+=' '+reason(g,d,p['filters'])
    return dict(d,text=text,excerpt=d['text'])

# Inspect the passage itself; a catalog tag alone cannot authorize display.
EVIDENCE={'농사':'농장|작물','무전':'무전|마이크','역할':'역할|능력을 조합|나눠|분담|조리 순서',
 '구조':'구조|조난','탈출':'탈출|출구','물리':'물체|발판|물리|블록을 밀','탐험':'탐험|탐색',
 '카드':'카드|덱을','점프':'점프|대시','요리':'주방|조리|서빙|음식','포털':'포털'}
def inspect_passages(games,p,deep=False):
    import re
    wanted=(set(p['activity'])|set(p['filters']['required']))-{'협동'}
    ranked,docs=rank(games,p)
    pairs=[]
    for g,d in zip(ranked,docs):
        if wanted and not p['ids']:
            pool=passages(g,p['filters'])
            alternatives=pool if deep else pool[:1]
            supported=[]
            for t in alternatives:
                if all(re.search(EVIDENCE.get(k,re.escape(k)),t['text']) for k in wanted):
                    supported.append(t)
            if not supported:continue
            chosen=next((t for t in supported if t['text']==d['text']),supported[0])
            d=dict(d,text=chosen['text'],hits=sorted(wanted),topics=sorted(wanted),secondary=chosen.get('source'))
        if not d['text'] or d['url']!=g['url'] or d['date']!=g['date']: continue
        pairs.append((g,d))
    return pairs

def explanation(model,question,g,d):
    # A short generated evidence span rather than free-form factual claims.
    from interpreter import SYSTEM
    from llama_cpp import LlamaGrammar
    import re
    fact=d['text']
    words=fact.split('.')[0].split()
    spans=[' '.join(words[i:i+3]) for i in range(len(words)-2)]
    # Each valid output is a verbatim fragment of the retrieved document.
    relevant=[t for t in spans if any(re.search(EVIDENCE.get(k,re.escape(k)),t) for k in d['hits'])]
    spans=relevant or spans
    if not spans:return fact,'짧은 문단',''
    grammar=LlamaGrammar.from_string('root ::= '+' | '.join(json.dumps(t,ensure_ascii=False) for t in spans),verbose=False)
    try:
        span=model.ask(SYSTEM,'[RAG] 근거 발췌 작업. 질문에 맞는 핵심 활동 세 어절만 발췌. 질문 '+question+' 문서 '+fact,grammar=grammar,limit=32)
    except (ValueError,RuntimeError):
        return fact,'오류 대체',''
    if span not in spans or span not in fact:return fact,'검증 실패',span
    return fact.replace(span,'「'+span+'」',1),'근거 구절 표시',span
