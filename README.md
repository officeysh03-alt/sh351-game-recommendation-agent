# 게임 정보 검색·추천 멀티 에이전트 | Qwen 7B 확정본

인지감성 AI 에이전트 기말 프로젝트입니다. LangGraph로 요청과 저장 승인을 처리하고, MCP로 PC 게임 목록과 로컬 관심목록을 조회합니다. RAG는 같은 게임 ID의 근거 문단과 Steam 출처를 답변에 연결합니다.

- **구현·실행 안내:** [19_game/README.md](19_game/README.md)
- **평가 및 점수 재집계:** [시험 문항](19_game/test.tsv) · [평가 원본](19_game/trial.jsonl) · [집계 결과](19_game/scores.txt)
- **코드·데이터 무결성:** [고정 상태](19_game/lock.json) · [배포 파일 SHA-256](20_review/SHA256.txt)

## 실행

먼저 실행 안내에 따라 Python 환경과 **Qwen2.5-7B-Instruct Q4_K_M** 분할 GGUF 두 파일을 저장소 루트에 준비합니다. 모델 가중치와 개인 관심목록은 포함하지 않습니다.

~~~powershell
cd 19_game
..\.venv\Scripts\python.exe -X utf8 project.py --model
..\.venv\Scripts\python.exe -B -X utf8 score.py
~~~

고정 코드와 평가 원본은 그대로 두고 새 측정은 별도 복사본에서 진행합니다. 0.5B 시연은 이전 버전이며 이 확정본의 실행 증거가 아닙니다. 관심목록 저장은 명시적 승인으로만 이루어지며 Steam 계정에 연결하지 않습니다.
