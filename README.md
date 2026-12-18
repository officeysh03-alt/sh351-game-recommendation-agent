# 사용자의 감정과 취향을 고려한 게임 정보 검색·추천 멀티 에이전트

Windows 11 x64, Python 3.12.14 기준. 이 폴더에서 PowerShell로 실행한다. 수업 ch9_starter의 분석, 조사, 작성, 승인 구조를 게임용으로 변경했다.

~~~powershell
py -3.12 -m venv ../.venv
../.venv/Scripts/python -m pip install --only-binary=:all: --no-deps llama-cpp-python==0.3.2 --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
../.venv/Scripts/python -m pip install -r requirements.txt
curl.exe -fL https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf -o ../model.gguf
Get-FileHash ../model.gguf
../.venv/Scripts/python -X utf8 test_graph.py --model
../.venv/Scripts/python -X utf8 project.py --model
~~~

SHA256 74A4DA8C9FDBCD15BD1F6D01D621410D31C6FC00986F5EB687824E7B93D7A9DB. 기존 작업 PC에는 상위 폴더에 모델과 가상환경이 있다. 마지막 두 줄만 실행하면 된다. --model 생략 시 규칙 응답이다. model.log와 demo.log는 각각 실제 생성과 규칙 응답 기록이다. 모델은 일부 간접 표현을 활동으로 분류하며 공식 소개를 요약한 문단과 조건 문장의 배치를 제한된 문법으로 생성한다. 조건 해석과 피로 판별은 규칙 기반이다.

## 시연
1. 포탈 2에서 뭐 해?
2. 아직 안 담은 2인 퍼즐 게임 추천해 줘
3. 오늘은 좀 지쳤어. 아직 안 담은 2인 퍼즐 게임 추천해 줘
4. 포탈 2 담아줘 → 거절 → 관심목록 조회
5. 포탈 2 담아줘 → 승인 → 관심목록 조회 → 동일 게임 다시 승인
6. 두 번째 질문을 반복한다. 빈 줄로 종료한다.

test_graph.py는 매번 빈 메모리 SQLite로 시작하며 승인 입력도 자동으로 전달한다. 대화 앱은 wishlist.sqlite에 저장한다. 승인 대기는 현재 프로세스에서만 유효하다. MCP 서버는 앱이 실행하는 로컬 stdio 전용이다. 직접 도구를 호출할 수 있는 외부 사용자를 인증하지 않는다. Steam 계정에는 연결하지 않는다.

## 자료
data/games.json은 Steam 상점 언어 표와 지원 기능, 소개를 정리한 목록이다. 장르는 검색용 주제 태그이고 한글 별칭은 입력 편의를 위해 정했다. 언어 false는 표에 체크가 없다는 뜻이다. 모드별 null은 인원 미확인으로 인원 지정 시 제외한다. 로컬은 한 PC에서 하는 방식이고 LAN은 별도다. data/docs.json에 같은 ID로 소개 요약, 원문 URL, 열람일을 수록했다. 후보 ID별 문단에서 선호 활동과 겹치는 어휘를 찾는다. 작품은 활동 일치 수와 조건을 충족하는 모드 수가 많은 순으로 정렬한다. 동점이면 앱 ID 오름차순이다. 미등록 표현, 복합 부정, 대화 간 대명사는 제한된다.

추가 검사 명령은 ../.venv/Scripts/python -X utf8 check.py 이다. checks.log는 규칙 기반 제목·별칭 시험과 승인 이외 입력 시험 결과다. Windows에서는 환경 구성 후 run.cmd로 실제 모델 대화를 시작할 수 있다.


## 확장 실험

~~~powershell
../.venv/Scripts/python -X utf8 evaluate.py --model
~~~

- evaluate.log에는 피로 표현만 달리한 네 쌍, 부정 표현, 지원하지 않는 조건, 직접 지정한 활동, 간접 표현과 싱글 조회 결과가 있다. 모델 호출은 같은 프로세스에서 같은 입력과 선택지에 대해 캐시한다.
- before_voice.log는 음성 소통 규칙을 추가하기 전의 실제 모델 시험이다. ‘새 표현’ 줄의 출력은 모델의 원시 분류이고 뒤의 영문 제목은 최종 순위 1위다. evaluate.log에서 목소리로 정보를 주고받는 요청의 원시 출력은 여전히 물리다. 명시적인 음성 소통 조건을 우선하여 최종 순위가 바뀌었다. 세 표현은 개발 중 관찰한 사례이므로 일반화 성능을 나타내지 않는다.
- [최종 터미널 시연](https://youtu.be/bT4n2gc5pLM)은 실제 모델, MCP 서버, 시연용 SQLite를 실행하며 터미널 입력과 출력을 녹화한 무음 영상이다. 자동으로 넣은 시연 입력을 사용하며, 기존 관심목록과 Steam 계정에는 영향을 주지 않는다.
- 저장 요청에서는 대기 중인 대화에 정확히 승인이라고 입력해야 한다. 사용자의 취향, 증상, 감정에 대한 판단만으로 쓰기 도구를 호출하지 않는다. 외부 인증이 없는 로컬 실습용이다.
