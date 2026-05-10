---
name: harness
description: Use for this project's Harness workflow when the user invokes $harness, asks to plan implementation phases, create phase step files, maintain phases/index.json, run scripts/execute.py, or manage phased autonomous execution from AGENTS.md and docs/*.md.
---

# Harness

Use this Codex-native Harness workflow to turn a requested implementation into small, executable phase steps.

## Workflow

1. Read `AGENTS.md`, `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/ADR.md`, and other relevant `docs/` files.
2. Explore the current code before planning. Use parallel repo lookup when it helps, but keep the plan grounded in local files.
3. If implementation details are materially unclear, present the concrete decision points before generating phase files.
4. When the user asks for an implementation plan, draft focused steps. Ask for feedback only when step boundaries or requirements are ambiguous.
5. When the plan is ready to execute, create or update `phases/index.json`, `phases/{task-name}/index.json`, and one `phases/{task-name}/step{N}.md` file per step.
6. Execute with `python3 scripts/execute.py {task-name}` when asked to run the Harness flow. Use `--push` only when the user explicitly asks for push behavior.

## Step Design Rules

- Keep each step scoped to one layer or module. Split unrelated changes.
- Make every step file self-contained; do not rely on prior chat context.
- Require the executing Codex session to read relevant docs and previously changed files before editing.
- Give interface-level direction for files, functions, APIs, and behavior. Pin only the critical rules that must not vary.
- Express acceptance criteria as runnable commands.
- Write warnings as "Do not do X. Reason: Y."
- Use kebab-case step names such as `project-setup`, `core-types`, or `api-layer`.

## Phase Files

Create `phases/index.json` if missing. If it exists, append a new phase entry without rewriting unrelated entries.

```json
{
  "phases": [
    {
      "dir": "0-mvp",
      "status": "pending"
    }
  ]
}
```

Create `phases/{task-name}/index.json`:

```json
{
  "project": "<project-name>",
  "phase": "<task-name>",
  "steps": [
    { "step": 0, "name": "project-setup", "status": "pending" },
    { "step": 1, "name": "core-types", "status": "pending" }
  ]
}
```

Initial status is always `"pending"`. Do not add `created_at`, `started_at`, `completed_at`, `failed_at`, or `blocked_at` at creation time; `scripts/execute.py` owns timestamps.

## Step File Template

Use this structure for each `phases/{task-name}/step{N}.md`:

````markdown
# Step {N}: {name}

## 읽어야 할 파일

먼저 아래 파일들을 읽고 프로젝트의 아키텍처와 설계 의도를 파악하라:

- `/AGENTS.md`
- `/docs/ARCHITECTURE.md`
- `/docs/ADR.md`
- {previously created or modified files}

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

{Concrete implementation instructions, including file paths, signatures, and critical behavior rules.}

## Acceptance Criteria

```bash
python3 -m pytest scripts/test_execute.py
```

## 검증 절차

1. 위 AC 커맨드를 실행한다.
2. 아키텍처 체크리스트를 확인한다:
   - `docs/ARCHITECTURE.md`의 디렉토리 구조를 따르는가?
   - `docs/ADR.md`의 기술 스택을 벗어나지 않았는가?
   - `AGENTS.md`의 CRITICAL 규칙을 위반하지 않았는가?
3. 결과에 따라 `phases/{task-name}/index.json`의 해당 step을 업데이트한다:
   - 성공: `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 시도 후에도 실패: `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요: `"status": "blocked"`, `"blocked_reason": "구체적 사유"`

## 금지사항

- {Do not do X. Reason: Y.}
- 기존 테스트를 깨뜨리지 마라.
````

Adjust the AC command to the target repository's actual build system when using this framework inside another project. For this repository itself, prefer `python3 -m pytest scripts/test_execute.py`.

## Execution And Recovery

Run sequential execution with:

```bash
python3 scripts/execute.py {task-name}
```

Run push behavior only when explicitly requested:

```bash
python3 scripts/execute.py {task-name} --push
```

For recovery:

- If a step is `"error"`, set it back to `"pending"`, remove `error_message`, and rerun after addressing the cause.
- If a step is `"blocked"`, resolve `blocked_reason`, set it back to `"pending"`, remove `blocked_reason`, and rerun.
