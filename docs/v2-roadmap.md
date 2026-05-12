# Auronexus v2 Roadmap — Deferred Work

Tracked items that were intentionally deferred from v1 per the spec §16 and §17. Each entry names the file/path that already has a stub or pointer, so resuming work is straightforward.

---

## Feature deferrals

### [ ] Broadcast chat across a whole crew
A user message fans out to every agent in the target crew; each replies in its own pane.

- **Plan reference:** spec §10 ("Three thread types"); v1 supports `crew` and `agent`, deferred `broadcast`.
- **Touch points:**
  - `backend/app/db/models/chat.py:ChatThread.target_kind` — extend to allow `"broadcast"`.
  - `backend/app/api/routers/chat.py:send` — branch on `target_kind == "broadcast"` and fan out one `kickoff_crew` per crew agent with a shared thread_id.
  - `frontend/src/pages/Chat.tsx` — add a per-agent pane view for broadcast threads.

### [ ] A2A inbound (expose your own agents as A2A servers)
v1 implements outbound (`A2AClientConfig`) only. v2 wires `A2AServerConfig` so other A2A clients can delegate work to your agents.

- **Plan reference:** spec §7.
- **Touch points:**
  - `backend/app/db/models/a2a_endpoint.py` — `direction == "server"` data path already exists.
  - `backend/app/runtime/agent_builder.py:build_crewai_agent` — extend the `A2AClientConfig` block to also produce `A2AServerConfig` entries.
  - Decide and document how the FastAPI process hosts the A2A server port(s).

### [ ] `on_event` external producers (webhook receivers)
v1 has the dispatch path; producers are only internal (manual UI buttons, master chat). v2 adds webhook endpoints so external systems can fire scheduled tasks.

- **Plan reference:** spec §9.
- **Touch points:**
  - `backend/app/scheduler.py` — currently ignores `schedule_kind == "on_event"`. Add a webhook router (e.g., `/api/events/{event_name}`) that looks up matching `Task` rows and calls `kickoff_crew`.
  - Catalog UI: surface webhook URLs per task in the Tasks page.

### [ ] Cost tracking, budget caps, per-agent spend dashboards
Use `Model.pricing_hint` (already in the schema) plus litellm's response usage fields.

- **Plan reference:** spec §16 deferred list.
- **Touch points:**
  - `backend/app/runtime/event_bridge.py` — capture `litellm.completion` usage from `LLMEndEvent` (in `crewai.events.types.llm_events`); persist to a new `RunCost` row.
  - New entity: `RunCost(run_id, model_id, input_tokens, output_tokens, cost_usd)`.
  - Frontend: cost column on Runs list, totals on Crew/Agent detail pages.

### [ ] Knowledge sources / RAG
The `Crew.knowledge_source_ids[]` column is in the schema but always empty in v1.

- **Plan reference:** spec §3.1 (`Crew.knowledge_source_ids`).
- **Touch points:**
  - New entity: `KnowledgeSource(id, name, kind: pdf|url|text, source_ref, embedding_model_id)`.
  - Backend ingestion pipeline; CrewAI already supports knowledge via `Crew(knowledge_sources=[...])`.
  - Catalog page + per-Crew picker.

### [ ] Multi-user, permissions, audit log
v1 is single-user behind a master password. v2 introduces real users and an audit trail.

- **Plan reference:** spec §1 non-goals (deliberately out of v1 scope).
- **Touch points:**
  - New entities: `User`, `Role`, `Permission`, `AuditLog`.
  - Replace `Vault`/master-password auth with per-user passwords + session tokens.
  - Wire auth dependencies into every router. Significant migration cost — plan separately.

### [ ] Mobile / responsive UI
Desktop-first v1. Pages use fixed widths and modal forms unsized for small screens.

- **Plan reference:** spec §1 non-goals.
- **Touch points:** every page in `frontend/src/pages/`. Tailwind responsive prefixes throughout; rework modal forms into sheets on narrow viewports.

---

## Risk follow-ups (from spec §17)

### [ ] HOTL "rollback" is fake — UI prominence
HOTL rejection cannot un-send a Slack message or un-publish a post. Today the irreversibility is documented; v2 should surface it in the UI on every HOTL review screen so the operator can't miss it.

- **Touch points:** `frontend/src/pages/Oversight.tsx` — add a warning banner on HOTL items explaining that rejection records the decision for the learning loop but does not undo side effects.

### [ ] Long-running runs in-process — move to a worker
A hung CrewAI run consumes an asyncio worker. v1 uses `asyncio.timeout` per task; v2 should run kickoffs out-of-process (Celery / RQ / a dedicated worker process).

- **Plan reference:** spec §17 risk #2.
- **Touch points:** `backend/app/runtime/runner.py:_execute` — currently `loop.run_in_executor(None, _execute)`. Replace with a job queue submission. Workers connect to the same SQLCipher DB and event bus (the bus may need a process-spanning transport — Redis pub/sub is the obvious upgrade).

### [ ] HITL stdin redirection — fragility watchpoint
`backend/app/runtime/hitl_stdin.py` monkey-patches `builtins.input` per-thread. If a CrewAI upgrade changes the call site, prompts may be lost. Add an integration test that runs a real HITL crew and asserts the redirect fires.

- **Plan reference:** spec §17 risk #7.
- **Touch points:** new `backend/tests/test_hitl_redirect.py` — spin up a one-task crew with `human_input=True`, kick it off in a thread, assert the `_pending` map gets an entry within N seconds.

---

## Test debt

### [ ] Test coverage for runtime modules
v1 has unit tests for the vault, secrets box, CRUD factory, Model and Agent entities, LLM factory, and agent builder. Not yet covered:

- `backend/app/runtime/event_bridge.py` — event handler bindings (mock crewai event bus, fire an event, assert recorder emits the right kind).
- `backend/app/runtime/runner.py` — end-to-end with a mocked CrewAI Crew (kicks off, status transitions to done, ChatMessage written for chat-trigger runs).
- `backend/app/runtime/oversight.py` — HITL block/resume timing, HOTL auto-approve timer.
- `backend/app/scheduler.py` — `refresh()` adds/removes jobs idempotently when Task rows change.
- `backend/app/api/routers/chat.py` — `send` creates the ephemeral crew for agent threads.
- `backend/app/api/routers/calendar.py` — `upcoming` returns sorted future fires for cron + interval tasks.

### [ ] Frontend tests
None in v1. Add Vitest + Testing Library coverage for at least: `Login`, `Models`, `AbilityPicker`, `Oversight` (approve/reject flow), `Monitor` (event stream rendering).

---

## Plan deviation log (closed)

These were resolved during v1 execution and are committed; listed here only as reference for v2 work that interacts with these areas:

- CrewAI pin: **1.14.4** (not 0.95.0). `crewai-tools` must match major.
- SQLCipher binding: **`sqlcipher3-wheels==0.5.7`** (cross-platform), exports `sqlcipher3` module.
- SQLAlchemy URL: **`sqlite://`** with `creator=` (not `sqlite+pysqlcipher://`).
- `MCPServerAdapter` takes a **single** params object and auto-starts in `__init__`.
- CrewAI events live under `crewai.events.event_bus` and `crewai.events.types.*` (not `crewai.utilities.events`).
- Vault `create()` writes a sentinel table to force page-1 flush — required on Windows for wrong-password detection.
