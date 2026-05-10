# 아키텍처

## 디렉토리 구조
```
AGENTS.md             # Codex-facing 프로젝트 규칙
.codex/
├── config.toml        # Codex repo-local 설정
├── hooks.json         # Codex lifecycle hook wiring
├── hooks/             # 안전/검증 hook 스크립트
└── skills/            # Harness, review 등 Codex skill
docs/                  # PRD, architecture, ADR, UI guide
phases/                # 작업 계획과 실행 상태
scripts/
├── execute.py         # phase step executor
├── pre_commit_checks.py # Git pre-commit lint/build/test gate
├── test_codex_hooks.py # Codex hook 회귀 테스트
├── test_pre_commit_checks.py # Git hook 회귀 테스트
└── test_execute.py    # executor 회귀 테스트
```

## 패턴
- File-backed workflow: 계획, 상태, 결과는 Markdown/JSON 파일로 남긴다.
- Single executor: phase 실행 상태 전이는 `scripts/execute.py`가 관리한다.
- Codex-native invocation: step 실행은 `codex exec`로 통일한다.
- Skill-based commands: 재사용 가능한 워크플로우는 `.codex/skills/*/SKILL.md`에 둔다.

## 데이터 흐름
```
사용자 요청
→ .codex/skills/harness 가 phase 파일 생성
→ scripts/execute.py 가 pending step 탐색
→ AGENTS.md + docs/*.md + 이전 step summary 로 prompt 구성
→ codex exec 로 step 실행
→ phases/{task}/index.json 과 step output 갱신
→ git commit / optional push
```

## 상태 관리
- `phases/index.json`: task 단위 상태 (`pending`, `completed`, `error`, `blocked`)
- `phases/{task}/index.json`: step 단위 상태와 summary
- `phases/{task}/step{N}-output.json`: executor가 저장하는 실행 stdout/stderr
- `.codex/hooks/`: `PreToolUse`, `PermissionRequest`, `Stop` 기반 command safety, TDD guard, stop-time validation
- `.githooks/pre-commit`: commit 직전에 `scripts/pre_commit_checks.py`로 lint/build/test 실행
