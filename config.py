import re,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
GAMES=json.loads((ROOT/'data/games.json').read_text('utf8'))
def norm(q):
    return re.sub(r'[^가-힣a-z0-9]','',q.lower())

def parse_request(q):
    s=norm(q)
    hits=[(norm(a),g['id']) for g in GAMES for a in [g['title'],*g['aliases']] if norm(a) in s]
    ids=sorted({i for a,i in hits if not any(a in b and a!=b for b,_ in hits)})
    if '포탈시리즈' in s or '포털시리즈' in s:
        ids=['400','620']
    nums=re.findall(r'(\d+)\s*(?:인|명)',q)
    n=int(nums[0]) if nums else next((v for k,v in [('혼자',1),('싱글',1),('둘',2),('두명',2),('셋',3),('넷이',4)] if k in s),0)
    tags=sorted({t for g in GAMES for t in g['tags'] if t in s})
    mode=next((k for k in ['온라인','로컬','싱글','LAN'] if k.lower() in s),'')
    if '한화면' in s: mode='로컬'
    unseen=bool(re.search('안담|안넣|미등록|관심목록에없|저장하지않|목록제외',s))
    save=bool(re.search('담아|담기|담을래|저장해|저장요청|추가해|넣어|저장$|추가$',s)) and not re.search('말아|하지마|지마|말고|안담아|안저장',s)
    sub='자막' in s
    filters=dict(n=n,tags=tags,mode=mode,ui='ui' in s or '한글' in s or ('한국어' in s and not sub),
                 sub=sub,unseen=unseen,coop='협동' in s or '같이' in s or '친구와' in s)
    question=''
    if len(ids)>1 or (save and not ids):
        question='어느 게임 한 편을 말씀하셨나요? '+', '.join(g['title'] for g in GAMES if g['id'] in ids)
    elif len(set(nums))>1 or ('온라인' in s and '로컬' in s):
        question='원하는 인원과 플레이 방식 한 가지를 알려주시겠어요?'
    elif not ids and not any(filters.values()) and '추천' not in s and '목록' not in s:
        question='등록된 게임 제목이나 원하는 장르를 알려주시겠어요?'
    return dict(ids=ids,filters=filters,save=save,question=question,
                listing='목록' in s and not ids and not unseen and '추천' not in s and not save)

# Explicit constraints and evidence take priority over inferred preferences.

ACTIVITIES={
 '무전':['무전','워키토키','무전기'], '역할':['역할','역할분담','분업'],
 '물리':['물리','물체','잡고','옮기'], '탈출':['탈출','빠져나'],
 '구조':['구조신호','구조대','구조요청'], '탐험':['탐험','탐색'],
 '농사':['작물','농사','농작물'], '요리':['조리','주방','서빙'],
 '카드':['덱빌딩','덱구성','카드조합'], '점프':['점프','대시'],
 '협동':['협력','함께','협동','같이','친구랑','친구와']}
UNSUPPORTED='공포|호러|레이싱|경주|축구|스포츠|리듬|슈팅|fps|rpg|롤플레잉|격투|비행|건설|무료|유료|오픈월드|배틀로얄|방치형|턴제|힐링|좀비|캐주얼|보드게임|디펜스|음성지원|더빙'
def analyze(q):
    s=norm(q)
    p=parse_request(q)
    f=p['filters']
    denied=re.search(r'안피곤|피곤(?:하진|하지|한건|한게|한것은|한건|하다는뜻은)(?:않|아니)|지치(?:진|지)않|지친(?:건|게|것은|거|건절대)?아니|안지쳤|지쳤다는(?:뜻은|건)아니|힘들지않',s)
    cue=re.search(r'피곤|지쳤|지쳐|지친|기진맥진|고르기귀찮|힘들어|힘들다|진이빠|기운이없|녹초|선택하기힘',s)
    p['tired']=bool(cue and not denied)
    p['evidence']=denied[0] if denied else cue[0] if cue else ''
    p['activity']=[a for a,words in ACTIVITIES.items() if any(w in s for w in words)]
    if '협동' in p['activity']: f['coop']=True
    if not f['n']:
        f['n']=next((v for w,v in [('한명',1),('세명',3),('네명',4),('다섯명',5),('여섯명',6)] if w in s),0)
    if '한국어자막' in s or '한글자막' in s: f['ui']='ui' in s or '인터페이스' in s
    if '한국어인터페이스' in s: f['ui']=True
    if re.search('관심목록에없는|아직담지않|담지않은',s): f['unseen']=True
    if '목록에담긴' in s or '담은게임제외' in s: f['unseen']='제외' in s
    if re.search('담지|담지마|저장하지|넣지|추가하지|안담아|말아|말고',s): p['save']=False
    missing=re.search(UNSUPPORTED,s)
    if missing:
        p['question']=f'‘{missing[0]}’ 조건은 목록에서 확인할 수 없습니다. 다른 장르나 조건을 알려주시겠어요?'
    elif re.search('빼고|말고|없는게임|제외',s) and not f['unseen'] and not p['ids']:
        p['question']='제외할 조건을 정확히 처리하기 어렵습니다. 포함할 조건으로 다시 알려주시겠어요?'
    elif not p['ids'] and not any(f.values()) and not p['activity'] and not p['listing'] and not p['save']:
        rest=re.sub('부탁해|해주세요|해줘|추천|게임|좀|하나|세개|해줄래|아무거나|오늘은|피곤해|지쳤어|스팀|pc','',s)
        if rest: p['question']='등록된 조건을 찾지 못했습니다. 원하는 장르나 플레이 인원을 알려주시겠어요?'
    return p
