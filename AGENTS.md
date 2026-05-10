# Harness Framework for Codex

이 저장소는 Codex에서 phase 기반 작업을 계획하고 실행하기 위한 Harness 프레임워크 템플릿이다. `AGENTS.md`와 `.codex/`가 Codex-facing 운영 표면이며, legacy assistant 전용 파일이나 명령을 새로 추가하지 않는다.

## 기술 스택

- Python 3 표준 라이브러리 기반 step executor
- pytest 기반 executor 회귀 테스트
- Markdown/JSON 기반 phase 계획 문서
- Codex CLI `codex exec` 기반 비대화식 step 실행

## 아키텍처 규칙

- CRITICAL: 프로젝트 규칙의 기준 파일은 `AGENTS.md`다. 새 가드레일이나 운영 규칙은 이 파일에 반영한다.
- CRITICAL: 에이전트 워크플로우는 `.codex/skills/*/SKILL.md`에 둔다. legacy command 디렉토리를 다시 만들지 않는다.
- CRITICAL: `scripts/execute.py`는 phase step을 `codex exec`로 실행해야 한다. 다른 에이전트 CLI 의존성을 추가하지 않는다.
- CRITICAL: Codex lifecycle hook 설정은 `.codex/hooks.json`에 두고, hook 스크립트는 공식 JSON 입출력 shape을 따라 `.codex/hooks/`에 둔다.
- CRITICAL: TDD guard는 production code 편집 전에 테스트 변경을 요구한다. 구현 파일 변경은 먼저 테스트를 수정하거나 같은 patch에 테스트 변경을 포함한다.
- `docs/`는 제품/아키텍처/ADR/UI 의도를 담고, phase step은 이 문서를 읽도록 작성한다.
- `phases/`는 실행 계획과 진행 상태를 담는다. timestamp와 step output은 executor가 관리한다.
- `scripts/test_codex_hooks.py`는 Codex hook 동작의 표준 라이브러리 회귀 안전망이다.
- `scripts/pre_commit_checks.py`는 Git pre-commit에서 실행되는 lint/build/test 품질 게이트다.
- `scripts/test_execute.py`는 executor 동작의 회귀 안전망이다. executor를 바꿀 때 테스트도 함께 갱신한다.

## 개발 프로세스

- CRITICAL: executor 동작 변경은 테스트를 먼저 보강하거나 기존 테스트를 갱신한 뒤 구현한다.
- 작은 diff를 유지하고, 기존 문서/스크립트의 역할을 재사용한다.
- 새 dependency는 명시 요청이 있을 때만 추가한다.
- 커밋 메시지는 conventional commits 형식을 따른다 (`feat:`, `fix:`, `docs:`, `refactor:`).

## 명령어

```bash
scripts/install-git-hooks.sh
python3 scripts/pre_commit_checks.py
python3 scripts/test_codex_hooks.py
python3 -m pytest scripts/test_execute.py
python3 scripts/execute.py <phase-dir>
python3 scripts/execute.py <phase-dir> --push
codex exec --cd . --dangerously-bypass-approvals-and-sandbox "<prompt>"
```
