import re,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
GAMES=json.loads((ROOT/'data/games.json').read_text('utf8'))
def norm(q):
    return re.sub(r'[^가-힣a-z0-9]','',q.lower())

ACTIVITIES={
 '무전':['무전','워키토키','무전기'], '역할':['역할','역할분담','분업','분담'],
 '물리':['물리','물체','잡고','옮기'], '탈출':['탈출','빠져나'],
 '구조':['구조신호','구조대','구조요청'], '탐험':['탐험','탐색'],
 '농사':['작물','농사','농작물'], '요리':['조리','주방','서빙'],
 '카드':['덱빌딩','덱구성','카드조합'], '점프':['점프','대시'],
 '협동':['협력','함께','협동','같이','친구랑','친구와']}
UNSUPPORTED='어려운|어렵게|고난도|쉬운|저난도|공포|호러|레이싱|경주|축구|스포츠|리듬|슈팅|fps|rpg|롤플레잉|격투|비행|건설|무료|유료|오픈월드|배틀로얄|방치형|턴제|힐링|좀비|캐주얼|보드게임|디펜스|음성지원|더빙'

# Find distinct mentions by position, not by deleting every shorter alias.
def titles(q,excluded=False):
    s=norm(re.sub(r'\d+\s*(?:인용|인|명)(?![데가])',' ',q))
    # A portal as a device in an activity description is not a title request.
    if '추천' in s and re.search('포[탈털](?:을연결|로|을열)',s):
        s=re.sub('포[탈털](?=을연결|로|을열)','',s)
    spans=[]
    for g in GAMES:
        for a in (g['title'],*g['aliases']):
            for m in re.finditer(re.escape(norm(a)),s):
                spans.append((m.start(),m.end(),g['id']))
    ids=[]
    for start,end,i in spans:
        if any(l<=start and end<=r and r-l>end-start for l,r,_ in spans):
            continue
        if bool(re.match(r'(?:은|는|을|를)?(?:말고|대신|제외|빼고|빼줘|싫)',s[end:]))!=excluded:
            continue
        if i not in ids: ids.append(i)
    if not excluded and re.search('포[탈털]시리즈',s): ids=['400','620']
    return ids

CUE=r'피곤|지쳤|지쳐|지친|기진맥진|고르기귀찮|힘들어|힘들다|진이빠|기운이(?:하나도|전혀|조금도)?없|지치지|녹초|선택하기힘|기력이없|지친다|지치네'
DENY=r'(?:안|별로안)(?:피곤|지쳤|힘들)|(?:피곤|지치|힘들|지쳐|지친|지쳤|녹초).{0,9}?(?:않|아니|안해|없어졌)'
PERSON=r'(?:친구|동료|형|누나|동생|엄마|아빠|상대|팀원|애인)(?:가|이|는|은|도)|(?:나|저|내|제)(?:는|도|가)'
def fatigue(q):
    trace=[]
    for part in re.split(r'[.!?,。]|하지만|그런데|반면|지만',q):
        s=norm(part)
        for m in re.finditer(CUE,s):
            people=re.findall(PERSON,s[:m.start()])
            other=people and not people[-1].startswith(('나','저','내','제'))
            neg=re.search(DENY,s[max(0,m.start()-3):m.end()+10])
            reported=re.match(r'(?:하대|하다고해|다고하|대)',s[m.end():])
            if re.search('^(?:한|해하는|친|한건|한사람은|한건우리|한사람이)?(?:친구|팀원|동생|형|동료|누나|부모|남편|아내)',s[m.end():]) or re.search('(?:옆사람|일행|짝꿍|상대방|같이하는사람)(?:은|이|도|가)$',s[:m.start()]):
                other=True
            tag='타인' if other or reported else '부정' if neg else '본인'
            trace.append((m[0],tag))
    return any(tag=='본인' for _,tag in trace),trace

def analyze(q):
    s=norm(q)
    ids=titles(q)
    tired,evidence=fatigue(q)
    nums=[int(n) for n in re.findall(r'(\d+)\s*(?:인|명)(?![데가])',q)]
    if re.search('한명.+다른한명',s):
        if not nums: nums=[2]
        s=s.replace('한명','')
    nums += [v for k,v in [('혼자',1),('싱글',1),('한명',1),('둘이',2),('둘만',2),('두명',2),('셋이',3),('세명',3),('네명',4),('넷이',4),('다섯명',5),('여섯명',6)] if k in s]
    if '둘' in s and '둘중' not in s and not nums: nums=[2]
    modes=[k for k in ['온라인','로컬','싱글','LAN'] if k.lower() in s]
    if '한화면' in s: modes.append('로컬')
    tags=sorted({t for g in GAMES for t in g['tags'] if t in s})
    unseen=bool(re.search('안담|안넣|미등록|관심목록에없|저장하지않|목록제외|담지않은|담은게임제외|담긴게임제외',s))
    save=bool(re.search('담아|담기|담을래|저장해|저장요청|추가해|넣어|저장$|추가$',s)) and not re.search('담지|말아|하지마|지마|안담아|안저장|넣지|저장하지|추가하지',s)
    no_voice=bool(re.search(r'(?:마이크|음성|통화|보이스|무전기?|워키토키|말하|말을).{0,8}(?:없|없이|없이도|싫|불가|못|말고|제외|빼|안쓰|안되|어려|않|필요없|필요하지않|피하)|노마이크|비음성|말없이|조용히둘이',s))
    activities=[]
    exclude=[]
    for name,words in ACTIVITIES.items():
        for word in words:
            if word not in s: continue
            neg=re.search(re.escape(word)+r'(?:는|은|를|가|이|을|하기|하는건|게임|중심|기){0,3}(?:싫|빼|말고|제외|피하|원하지않|별로|없|안좋아)',s)
            if neg or (name=='무전' and no_voice): exclude.append(name)
            else: activities.append(name)
            break
    if no_voice: exclude.append('무전')
    if re.search('(?:난|나는|제가|저는|내가)(?:너무|좀|정말|매우)?(?:피곤|지쳤|녹초)',s) and not re.search(DENY,s):
        tired=True
    if not no_voice and re.search('(목소리|음성).*(전달|소통|대화|주고받|교환)',s): activities.append('무전')
    activities=sorted(set(activities)-set(exclude))
    if re.search('음성|목소리|마이크|통화|말할',s) and re.search('수(?:가|는|도)?없|사용불가|쓸수없|말하지못',s):
        no_voice=True
        exclude=sorted(set(exclude+['무전']))
        activities=[a for a in activities if a!='무전']
    if re.search('(?:음성|무전|마이크).{0,5}필수(?:는|가)?아니',s):
        no_voice=False
        exclude=[a for a in exclude if a!='무전']
    sub='자막' in s
    f=dict(n=nums[0] if nums else 0,tags=tags,mode=modes[0] if modes else '',
           ui='ui' in s or '인터페이스' in s or (not sub and ('한국어' in s or '한글' in s)),
           sub=sub,unseen=unseen,coop='협동' in activities,no_voice=no_voice,exclude=sorted(set(exclude)))
    listing='관심목록' in s and not ids and not unseen and '추천' not in s and not save
    f['blocked']=titles(q,True)
    f['exact_two']=bool(re.search('2인전용|2인만|두명만가능|두명전용',s))
    f['required']=[]
    missing=re.search(UNSUPPORTED,s)
    question=''
    if len(ids)>1 or (save and not ids):
        names=', '.join(g['title'] for g in GAMES if g['id'] in ids)
        question=(names+' 중 ' if names else '')+'어느 게임 한 편을 원하시나요?'
    elif len(set(nums))>1 or len(set(modes))>1:
        question='원하는 인원과 플레이 방식 한 가지를 알려주시겠어요?'
    elif missing:
        question=f'‘{missing[0]}’ 조건은 자료에 없습니다. 다른 조건으로 찾을까요?'
    elif re.search('빼고|말고|제외|싫어',s) and not (exclude or unseen or ids or titles(q,True)):
        question='제외 조건이 모호합니다. 포함할 조건으로 알려주시겠어요?'
    elif not ids and not any(f.values()) and not activities and not listing and '추천' not in s:
        question='게임 제목이나 원하는 조건을 알려주시겠어요?'
    return dict(ids=ids,filters=f,save=save,listing=listing,tired=tired,evidence=evidence,
                activity=activities,question=question,inferred='',query=q)

