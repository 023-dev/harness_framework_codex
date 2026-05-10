# PRD: Harness Framework for Codex

## 목표
Codex가 큰 작업을 작고 검증 가능한 phase step으로 나누고, 각 step을 독립적으로 실행·검증·기록할 수 있게 한다.

## 사용자
- Codex로 구현 작업을 맡기는 개발자
- phase 기반 계획과 실행 로그를 남기고 싶은 프로젝트 오너
- 문서화된 요구사항을 단계별 작업 단위로 넘겨야 하는 팀

## 핵심 기능
1. `AGENTS.md`와 `docs/*.md`를 읽어 프로젝트 규칙과 설계 의도를 step prompt에 주입한다.
2. `phases/index.json`, `phases/{task}/index.json`, `step{N}.md`로 실행 계획과 진행 상태를 관리한다.
3. `scripts/execute.py`가 `codex exec`로 pending step을 순차 실행하고 결과를 기록한다.
4. `.codex/skills/harness`와 `.codex/skills/review`로 계획/리뷰 워크플로우를 재사용한다.

## MVP 제외 사항
- 웹 UI 대시보드
- 원격 queue 기반 worker orchestration
- Codex 외 다른 에이전트 CLI 지원
- 외부 SaaS 저장소 연동

## 디자인
- 운영 표면은 파일 기반이어야 한다. 사람이 diff로 리뷰할 수 있는 Markdown/JSON을 우선한다.
- 출력은 짧고 실행 가능해야 한다. 추상적인 상태 설명보다 파일 경로, status, 검증 커맨드를 남긴다.
