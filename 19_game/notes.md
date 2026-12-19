# 자료와 해석 범위

## 조회와 근거

데이터의 날짜와 URL은 각 행에 있다. 한국어 설명은 상점 문구를 요약한 저작물로 원문과 구별한다. 미확인 인원은 null, 한국어 표의 미표시는 false로 저장한다. 미표시는 미지원의 일반적 단정으로 사용하지 않는다. 20종의 장르와 활동은 검색용으로 정리한 제한된 분류다.

협동은 혼자 할 수 없는 모든 게임으로 정의하지 않았다. 근거가 있는 [Portal 2](https://store.steampowered.com/app/620/), [We Were Here](https://store.steampowered.com/app/582500/), [Too](https://store.steampowered.com/app/677160/We_Were_Here_Too/), [Together](https://store.steampowered.com/app/865360/We_Were_Here_Together/), [It Takes Two](https://store.steampowered.com/app/1426210/), [Overcooked](https://store.steampowered.com/app/448510/), [Overcooked! 2](https://store.steampowered.com/app/728880/), [Stardew Valley](https://store.steampowered.com/app/413150/)만 허용한다. 이 명단은 누락 가능성이 있다. [Human Fall Flat](https://store.steampowered.com/app/477160/)은 온라인과 로컬 기능의 구분을 보수적으로 처리했다. 미확인 작품 전체를 경쟁형으로 분류하지 않았다.

[Portal 2의 비언어적 단서 연구](https://graphicsinterface.org/wp-content/uploads/gi2016-6.pdf)를 무전 없이 협력하는 방법의 보충 근거로 쓴다. 이 자료가 다른 작품의 비음성 협력 가능성까지 부정하는 것은 아니다. 추가로 확인한 두 사람의 역할 분리 근거는 We Were Here의 공식 설명에서 제한된 영역에 머무는 사람과 성 안을 탐색하는 사람의 구분이다.

## B군 허용 ID와 한계

시험 전 기록은 test.tsv가 기준이다. 아래는 허용 집합의 의미와 결과 해석을 돕는 사후 설명이다. 활동 색인이나 추천 결과로 시험 파일을 다시 만들지 않았다.

|번호|허용한 제목|판정한 활동|
|---|---|---|
|9|[Stardew Valley](https://store.steampowered.com/app/413150/)|작물 재배|
|10|[Overcooked](https://store.steampowered.com/app/448510/), [Overcooked! 2](https://store.steampowered.com/app/728880/)|주문과 조리|
|11|[Slay the Spire](https://store.steampowered.com/app/646570/)|카드 덱 구성|
|12|[Celeste](https://store.steampowered.com/app/504230/Celeste/)|점프와 등반|
|13|We Were Here|성 안에서 출구 탐색|
|14|We Were Here Together|조난 구조|
|15|We Were Here 3개 작품|목소리로 단서 교환|
|16|We Were Here, We Were Here Too|비대칭 역할과 협력|

허용 집합은 완전한 객관적 정답으로 간주하지 않는다. 예를 들어 [We Were Here Together](https://store.steampowered.com/app/865360/We_Were_Here_Together/)의 공식 설명에는 성을 탈출하는 내용도 있다. 13번에는 해당 ID를 넣지 않았으며 최초 판정을 유지했다. 상점의 기능과 게임 안에서 사용자가 의도한 세부 행동이 일치하는지는 별도 사용자 검증이 필요하다. 질문 작성자와 평가자 간 독립성이 확보되지 않았다.

## 해석 및 안전 경계

모델은 동일한 로컬 인스턴스에서 분류와 근거 발췌를 수행한다. 도구 선택과 재조사는 그래프 정책이다. 독립된 모델 여러 개가 자율적으로 토론하는 구조는 아니다. Qwen은 DB 쓰기 도구를 직접 호출하지 않는다. 별도의 서버 보안 인증이나 복수 사용자 격리는 제공하지 않는다. 대화는 한 문장씩 처리한다. 사용자 승인은 앱 프로세스가 유지되는 동안 같은 thread_id로 복귀한다.
