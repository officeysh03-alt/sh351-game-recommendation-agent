"""Shared ground truth constraints and optional semantic decisions."""
import re
from config import analyze,norm,ACTIVITIES,GAMES,CUE

TOPIC={'voice':'무전','roles':'역할','physics':'물리','rescue':'구조','escape':'탈출',
       'explore':'탐험','farm':'농사','cook':'요리','cards':'카드','jump':'점프','portal':'포털','none':''}
def rule_fields(q,p):
    s=norm(q)
    mood='self' if p['tired'] else ('other' if any(t=='타인' for _,t in p['evidence']) else
          'denied' if any(t=='부정' for _,t in p['evidence']) else 'neutral')
    intent='save' if p['save'] else 'list' if p['listing'] or re.search('찜한게임|찜목록|저장한게임|저장목록',s) and not p['filters']['unseen'] else 'info' if p['ids'] else 'search'
    acts=(set(p['activity'])|set(p['filters']['exclude']))-{'협동'}
    if re.search('음성|마이크|무전|보이스|통화',s): acts.add('무전')
    if re.search('발판|흔들흔들|비틀거|균형|상자',s): acts.add('물리')
    topic=next((k for k,v in TOPIC.items() if v in acts),'none')
    stance='none'
    if topic!='none':
        if TOPIC[topic] in p['filters']['exclude'] or re.search('싫|피하고|빼줘|원치않|제외해|별로야|불가능|곤란해',s):stance='avoid'
        elif re.search('상관없|무관|괜찮|있어도|필수아니|필수는아니|선택사항',s):stance='allow'
        elif re.search('필수|반드시|꼭|무조건|해야만|없으면안',s):stance='must'
        else:stance='like'
    return dict(intent=intent,mood=mood,topic=topic,stance=stance)

def plan(q,model=None):
    p=analyze(q)
    s=norm(q)
    f=p['filters']
    rules=rule_fields(q,p)
    raw=None
    reasons=[]
    if model is not None:
        try:raw=model.interpret(q)
        except (ValueError,RuntimeError) as e:reasons.append('모델 오류: '+str(e))
    result=dict(rules)
    # Distinguish bare constraints and affect-only clauses from descriptions of play.
    cue=r'(?:피곤|지쳤|지쳐|지친|기진맥진|녹초|고단|방전|기운이? (?:하나도 )?없|힘이 다 빠|지치지|고르기 귀찮)[가-힣]*'
    focus=re.sub(cue,' ',q)
    p['focus']=focus
    tags='|'.join(sorted({t for game in GAMES for t in game['tags']},key=len,reverse=True))
    rest=re.sub(tags+r'|[0-9]+(?:인|명)|한국어|자막|지원|추천|ui|온라인|로컬|게임|혼자|할|오늘|너무|진짜|친구|나는|괜찮아|동생|둘이|다른|피로|나도|저는|퍼즐|전략','',norm(focus))
    if raw:
        # Resolve uncertain fields, independently of catalog order or approval.
        if not re.search('저장해|담아|넣어|추가해|추천|설명|관심목록조회|찜목록',s) and not p['save']:
            result['intent']=raw['intent']
        if not p['evidence'] and (len(rest)>2 or focus!=q) and not p['ids'] and not p['listing']:
            if not re.search('싫|낼수(?:가|는|도)?없|할수(?:가|는|도)?없|못해|원하지않|불가능|곤란',s) or focus!=q:
                result['mood']=raw['mood']
        if rules['mood'] in ('other','denied') or re.search('피곤한건친구|피곤한사람은친구',s):
            result['mood']=rules['mood']
        # Inferred hard constraints need lexical evidence independent of affect.
        supported=(raw['stance']=='like' and (raw['mood'] not in ('self','other') or re.search('하고싶|고싶|좋|원해|선호|찾아|즐기|해볼',s))
                   or raw['stance']=='avoid' and re.search('싫|못|불가|낼수(?:가|는|도)?없|할수(?:가|는|도)?없|빼|제외|말고|원치않|피하|곤란|안쓰|어려워',s)
                   or raw['stance']=='must' and re.search('필수|꼭|반드시|없으면안|무조건',s)
                   or raw['stance']=='allow' and re.search('무관|괜찮|상관없|있어도|선택',s))
        if f['blocked'] and not re.search('하고싶|좋아|원해|필수|반드시|해보고|하고파|즐기',s):
            supported=False
        if f['unseen'] and not re.search('하고싶|좋아|원해|필수|반드시|해보고|하고파|즐기|곤란|싫|못해',s):
            supported=False
        if supported and rules['topic']=='none' and raw['topic']!='none' and not p['ids'] and len(rest)>3 and raw['stance']!='none' and result['intent']=='search' :
            result['topic']=raw['topic']
            result['stance']=raw['stance']
        elif supported and rules['stance']=='like' and raw['topic']==rules['topic'] and raw['stance'] in ('avoid','must','allow'):
            result['stance']=raw['stance']
    if re.search(r'(피곤|지치|힘들).{0,5}않.{0,4}아니',s):
        result['mood']=raw['mood'] if raw and raw['mood'] in ('self','other') else 'self'
    if re.search('저장해야|담아야|추가해야|저장하는법|왜저장|저장방법',s):
        result['intent']='info' if p['ids'] else 'search'
    # Preserve explicit identifiers and avoid inferred writes for questions or negation.
    if p['ids'] and result['intent'] in ('search','list'):
        result['intent']='info'
    if not p['ids'] and result['intent']=='info': result['intent']='search'
    if result['intent']=='save' and not p['save'] and not re.search('찜|보관|기억|즐겨찾|모아|담|저장|넣|체크|추가|등록|남겨|표시|북마크|기록|간직|챙겨',s):
        result['intent']='info' if p['ids'] else 'search'
    if result['intent']=='save' and re.search('하지마|담지|저장하지|하지않|하면|될까|어떻게|말아|지마|궁금',s):
        result['intent']='info' if p['ids'] else 'search'
    if result['intent']=='save' and not p['ids']:
        p['question']='저장할 게임 한 편을 지정해 주시겠어요?'
    if result['intent']=='list' and not p['ids'] and not f['unseen'] and '추천' not in s:
        if not p['question'] or p['question'].startswith('게임 제목'): p['question']=''
    elif result['intent']=='list':result['intent']='search'
    if result['intent']=='search' and raw and p['question'].startswith('게임 제목') and result['topic']!='none':p['question']=''
    p['save']=result['intent']=='save'
    p['listing']=result['intent']=='list'
    p['tired']=result['mood']=='self'
    activity=TOPIC[result['topic']]
    if activity and result['stance']=='none':result['stance']='like'
    if not activity:result['stance']='none'
    if activity:
        if result['stance']=='avoid':
            f['exclude']=sorted(set(f['exclude']+[activity]))
            if activity=='무전':f['no_voice']=True
        elif result['stance']=='must':f['required']=[activity]
        elif result['stance']=='like':p['activity']=sorted(set(p['activity']+[activity]))
        if result['stance'] in ('allow','avoid'):
            p['activity']=[t for t in p['activity'] if t!=activity]
    if result['stance']=='allow':
        p['focus']=''
    if result['mood']=='self':
        p['focus']=re.sub('(?:야근|퇴근|오늘|온종일|하루종일)[^.?!,]*(?:눈이 감겨|탈진했어|힘이 없어)','',p['focus'])
    if p['listing']:
        p['activity']=[]
    if p['ids'] and not p['save'] and re.search('설명|뭐야|어떤게임|뭘해|무슨게임',s):
        result['intent']='info'
    p['audit_fields']={k:dict(rule=rules[k],model=raw.get(k) if raw else None,final=v,
        source='model' if raw and v==raw[k] and rules[k]!=v else 'protected' if raw and v!=raw[k] else 'shared' if raw else 'rule') for k,v in result.items()}
    p.update(rules=rules,raw=raw,fields=result,changes=[k for k in result if result[k]!=rules[k]],warnings=reasons)
    return p
