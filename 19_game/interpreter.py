"""Constrained user-understanding model. No access to the catalog or to write tools."""
import json
from pathlib import Path
from time import perf_counter
ROOT=Path(__file__).resolve().parent
FIELDS={
 'intent':('search','info','list','save'),
 'mood':('neutral','self','other','denied'),
 'topic':('none','voice','roles','physics','rescue','escape','explore','farm','cook','cards','jump','portal'),
 'stance':('none','like','avoid','must','allow')}
LABELS=tuple(FIELDS.values())
SYSTEM="""Classify a Korean game request. Return only intent|mood|topic|stance in English.
intent: search (recommend), info (specific title), list (read bookmarks), save (add bookmark).
mood: neutral by default, self (speaker exhausted), other (someone else tired), denied (speaker denies fatigue).
topic: none by default. Ignore genres, numbers, titles. Infer the activity: voice (speaking), roles (divide tasks), physics (balance or pushing), rescue, escape, explore, farm, cook, cards, jump, portal.
stance: none if no activity, like if desired, avoid if disliked or impossible, must if mandatory, allow if optional.
Examples:
둘이 퍼즐 할래 => search|neutral|none|none
오늘 너무 지쳐서 요리하고 싶다 => search|self|cook|like
같이 하는 애가 피곤하대. 말하기는 곤란해 => search|other|voice|avoid
관심작을 보여줘 => list|neutral|none|none
이 작품 즐겨찾기에 넣어줘 => save|neutral|none|none
기운이 넘쳐. 점프가 필수야 => search|neutral|jump|must
힘들지 않아. 포탈 2 설명해줘 => info|denied|none|none
Output labels only for classification. For a user message starting [RAG], instead extract the requested Korean evidence phrase from the supplied passage."""
class Interpreter:
    def __init__(self,path=ROOT.parent/'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf'):
        from llama_cpp import Llama,LlamaGrammar
        self.path=Path(path)
        self.llm=Llama(model_path=str(path),n_ctx=2048,n_threads=4,n_threads_batch=6,seed=42,verbose=False)
        parts=['('+' | '.join(json.dumps(x) for x in labels)+')' for labels in LABELS]
        self.grammar=LlamaGrammar.from_string('root ::= '+' "|" '.join(parts),verbose=False)
    def ask(self,system,q,grammar=None,limit=28):
        prompt='<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'+q.replace('<|','')+'<|im_end|>\n<|im_start|>assistant\n'
        ans=self.llm(prompt,temperature=0,max_tokens=limit,grammar=grammar,stop=['<|im_end|>','\n'])
        return ans['choices'][0]['text'].strip()
    def interpret(self,q):
        raw=self.ask(SYSTEM,q,self.grammar)
        fields={k:FIELDS[k][ks.index(t)] for k,ks,t in zip(FIELDS,LABELS,raw.split('|'),strict=True)}
        if not all(fields[k] in v for k,v in FIELDS.items()):raise ValueError(raw)
        return fields

