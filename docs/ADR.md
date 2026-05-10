# Architecture Decision Records

## 철학
Codex에서 바로 실행 가능한 최소한의 파일 기반 워크플로우를 유지한다. 복잡한 orchestration보다 diff로 리뷰 가능한 Markdown/JSON, 표준 Python, 명확한 검증 커맨드를 우선한다.

---

### ADR-001: Codex-native guidance surface
**결정**: 프로젝트 규칙은 `AGENTS.md`, 워크플로우는 `.codex/skills`에 둔다.
**이유**: Codex가 자동으로 읽는 표면과 재사용 skill 구조에 맞추면 별도 설명 없이 같은 절차를 반복 실행할 수 있다.
**트레이드오프**: legacy command 파일과의 직접 호환성은 제공하지 않는다.

### ADR-002: `codex exec` as the step runner
**결정**: `scripts/execute.py`는 phase step을 `codex exec`로 실행한다.
**이유**: 이 프레임워크의 목적은 Codex-native autonomous execution이며, 실행 경로가 하나여야 테스트와 운영 문서가 단순하다.
**트레이드오프**: 다른 에이전트 CLI를 쓰려면 executor abstraction을 새로 설계해야 한다.

### ADR-003: Standard-library Python executor
**결정**: executor 구현은 Python 표준 라이브러리를 기본으로 유지하고, 테스트만 pytest를 사용한다.
**이유**: 프레임워크 bootstrap 단계에서 dependency 설치 없이 동작하는 것이 중요하다.
**트레이드오프**: 풍부한 CLI framework나 workflow engine 기능은 직접 구현해야 한다.

### ADR-004: Repo-local Codex lifecycle hooks
**결정**: Codex hooks는 `<repo>/.codex/hooks.json`에 두고, hook 스크립트는 `.codex/hooks/`의 표준 라이브러리 Python으로 유지한다.
**이유**: Codex 공식 hook discovery 경로와 맞추면서 dependency 설치 전에도 command safety와 stop-time validation이 동작해야 한다.
**트레이드오프**: 프로젝트 `.codex/` layer가 신뢰되지 않은 환경에서는 repo-local hook이 로드되지 않을 수 있으므로, 실행 환경에서 Codex project trust 상태를 별도로 확인해야 한다.

### ADR-005: TDD guard before production edits
**결정**: `apply_patch` 기반 production code 편집은 `.codex/hooks/tdd_guard.py`가 `PreToolUse`에서 검사한다.
**이유**: 프레임워크가 스스로 test-first 작업 습관을 강제해야 하며, hook 계층에서 편집 직전에 누락을 잡는 것이 가장 빠르다.
**트레이드오프**: hook은 `apply_patch` 계열 편집에 대한 guardrail이며 모든 가능한 파일 변경 경로를 완전 차단하는 보안 경계는 아니다.

### ADR-006: Git pre-commit quality gate
**결정**: Git pre-commit은 `.githooks/pre-commit`에서 `scripts/pre_commit_checks.py`를 실행한다.
**이유**: commit 직전에 lint/build/test를 같은 순서로 강제하되, shell hook은 얇게 두고 실제 로직은 테스트 가능한 Python 스크립트로 유지한다.
**트레이드오프**: pytest가 설치되지 않은 Python에서는 pytest 기반 executor suite를 skip하고, 표준 라이브러리 hook tests와 smoke build까지만 실행한다.
