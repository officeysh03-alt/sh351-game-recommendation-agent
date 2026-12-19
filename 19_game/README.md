# 게임 검색·추천 멀티 에이전트 (로컬 검토본)

Windows 11, Python 3.12.14. 이 폴더와 같은 상위 디렉터리에 .venv와 모델 파일 두 개를 둔다. 기존 PC에서는 run.cmd로 모델 실행. 빈 줄로 종료한다. 규칙만 실행하려면 아래 명령에서 project.py 뒤 --model을 뺀다. 처음 실행하는 경우 이 폴더에서 PowerShell로 다음을 실행한다.

    py -3.12 -m venv ..\.venv
    ..\.venv\Scripts\python.exe -m pip install -r requirements.txt
    ..\.venv\Scripts\python.exe -X utf8 project.py --model

llama-cpp-python의 소스 설치에는 CMake와 C++ 빌드 도구가 필요할 수 있다. 모델은 ZIP에서 제외했다. https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/main 의 Q4_K_M 분할 파일을 원래 이름으로 나란히 둔다. 첫 파일을 열면 두 번째 파일도 읽는다.

    qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db
    qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf 539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a

## 고정본 실행 및 검증

논문의 기준은 lock.json에 등재된 코드와 데이터다. 개발 단계의 16_game, 18_audit와 분리돼 있다. 실행 폴더 안에서 PowerShell을 사용한다. 모델을 사용하지 않을 때는 project.py만 실행하면 된다. 인터페이스는 단일 요청 단위로 작동한다. 중단 상태에서 정확히 승인이라고 입력해야 로컬에 저장된다. 앱을 종료하려면 빈 줄을 입력한다.

    $python = '..\.venv\Scripts\python.exe'
    & $python -B -X utf8 score.py

위 명령은 제공한 32건 원본을 다시 집계하며 코드 및 시험 파일의 SHA-256을 검사한다. 테스트 파일과 lock.json, test.sha256의 줄바꿈과 UTF-8 인코딩을 그대로 유지한다. 결과 로그를 덮어쓰지 않도록 실제 시험은 복사본에서 진행한다. 새 실행 전 복사본에서 trial.jsonl과 session.jsonl만 다른 이름으로 바꾼다.

    & $python -B -X utf8 checks.py
    & $python -B -X utf8 evaluate.py
    & $python -B -X utf8 score.py

evaluate.py는 기본적으로 같은 모델 인스턴스로 32개 비교와 7개 연속 통합 요청을 실행한다. --trial 또는 --demo로 한쪽만 실행할 수도 있다. evaluate.py --lock은 개발 단계 최초 1회만 사용하는 고정 명령이다. 배포본의 lock.json을 변경하지 않는다. 모든 평가의 SQLite DB는 메모리에 분리하며 시험 중 실제 관심목록은 접근하지 않는다.

- test.tsv의 각 줄은 군, 의도, 피로, 활동, 태도, 사전 허용 ID, 질문 순이다. 구분자는 세로줄이다. 단순 행번호를 시험 ID로 쓴다. A군은 1·2번, 3·4번, 5·6번, 7·8번의 비교다. B군만 첫 추천과 전체 표시 위치를 사전 ID로 평가한다. D군과 F군 ID는 목표 게임을 기록한 것이다.
- trial.jsonl에서 rule은 규칙 단독, hybrid는 실제 모델을 연결한 결합 실행이다. plan.raw는 영어 라벨로 제한한 원출력이다. plan.audit_fields는 규칙값과 모델값의 일치 및 반영 여부를 기록한다. shared는 둘의 일치를 나타낸다. model은 모델값과 결과가 같으면서 규칙값과 다른 경우다. 이 표지만으로 인과 관계를 추정하지 말고 실행 쌍을 함께 확인한다.
- trace에서 supervisor는 선택한 도구와 조사 목표를, documents는 검토한 후보 및 근거 충족 ID를 기록한다. deep은 대표 문단에서 보충 문단까지 조사 범위를 넓혔음을 나타낸다. 본문에 근거가 없는 희망 활동은 빈 결과로 남을 수 있다.
- session.jsonl은 실제 구절 발췌와 로컬 관심목록 승인·거절·중복·재조회를 같은 모델과 DB로 실행한 원본이다. audit.source는 원자료에 기초해 한국어로 작성한 근거 문단이고 audit.draft는 실제 생성한 구절이다. 생성이 근거 문단에서 벗어나지 않도록 출력 문법을 제한했다.
- regression.py는 개발용이다. 과거 분류를 재생한다. 상위 폴더의 16_game/raw.jsonl과 18_audit/audit.jsonl을 읽는다. 원래 모델 재실행 결과나 신규 시험 성적으로 합산하지 않는다. 회귀 자료는 ZIP의 별도 폴더로 제공한다.
- checks.py는 규칙만으로 기본 승인 처리와 명시 조건을 검사한다. 실제 실행의 승인 단계에서만 저장을 허용하며 사용자 확인은 서버 자체의 별도 인증을 대체하지 않는다.
- 데이터 자료는 data/games.json, data/docs.json이다. 타이틀별 Steam URL과 확인일을 참조한다. 주요 협동 근거는 별도 notes.md에 정리한다. 시험에 사용한 모델 가중치나 개인 DB는 ZIP에 들어 있지 않다.
