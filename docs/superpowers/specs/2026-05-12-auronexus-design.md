# Auronexus — Design Spec

**Date:** 2026-05-12
**Status:** Approved for planning
**Author:** Master (Noor) + Claude
**Scope:** v1 / MVP

---

## 1. Mission & non-goals

**Mission.** A single-user, local visual orchestration system over CrewAI. Author persistent crews once — define abilities, agents, tasks, schedules, oversight, MCP tool servers, and A2A endpoints — then run, monitor, and chat with them from the same app. No export step; the app is the runtime.

**Non-goals (v1).**
- Multi-user / multi-tenant / cloud SaaS.
- Browser-only hosting; this is a local desktop-flavored app.
- Custom LLM training. RAG ingestion pipelines. Vector-DB management.
- Mobile / responsive layouts (desktop-first, keyed to the `autari_agents_v2.html` palette).
- Export to standalone CrewAI project folders (the user explicitly rejected export).

---

## 2. Persona & primary flows

One persona — **the Master**.

Five primary flows the MVP must support end-to-end:

1. **Configure once.** Register models, MCP servers, A2A endpoints, abilities, tools, agents, tasks, crews.
2. **Schedule.** Attach `cron` / `interval` / `manual` triggers to tasks. (`on_event` dispatch API exists; only internal producers wired in v1.)
3. **Oversight gate.** Set HITL / HOTL / HOOTL per task. Approve / reject HITL items from an inbox. Receive HOTL post-run review items with an auto-approve timer.
4. **Master chat.** Talk to a crew or a specific agent in threaded conversations. (Broadcast deferred.)
5. **Watch & intervene.** Live monitor streams agent thoughts, tool calls, and task transitions. Cancel a running run.

---

## 3. Data model

All entities live in one SQLCipher-encrypted SQLite database (`auronexus.db`) under the Master Password.

### 3.1 Catalog entities

```text
Model
  id (uuid), name, provider (openai|anthropic|google|ollama|groq|local|custom),
  model_id, base_url?, api_key_ref → Secret,
  supports { text, vision, audio_in, audio_out, tools },
  pricing_hint? { in_per_million, out_per_million }

Ability
  id, name, kind (writing|thinking|vision|listening|speaking|memorising|access|custom),
  description, default_model_id → Model,
  required_supports {}    // e.g. {vision: true} — validation rule

MCPServer
  id, name, transport (stdio|sse|streamable_http),
  stdio:    { command, args[], env{} },
  http_sse: { url, headers{}, auth_ref → Secret? },
  enabled, last_health_check?, available_tools[]   // cached after first probe

A2AEndpoint
  id, name, direction (client|server),
  client: { agent_card_url, timeout_sec, max_turns, auth_ref? },
  server: { public_url, auth_ref? }

Tool
  id, name, kind (builtin_crewai|python_callable|mcp_tool_ref),
  mcp_tool_ref?: { mcp_server_id, tool_name },
  config (JSON, tool-specific)

Agent
  id, name, role, goal, backstory,
  primary_model_id → Model,         // orchestrating LLM
  allow_delegation: bool,
  memory_enabled: bool,
  abilities[] → AgentAbility,        // join, with optional per-agent model override
  tools[] → Tool,
  mcp_server_ids[] → MCPServer,
  a2a_endpoint_ids[] → A2AEndpoint

AgentAbility   (join)
  agent_id, ability_id, model_override_id → Model | null

Task
  id, name, description, expected_output,
  agent_id → Agent,
  required_abilities[] → Ability,    // must be subset of agent.abilities
  tools_override[] → Tool,           // optional per-task tool list
  context_task_ids[],                // CrewAI Task(context=[…])
  async_execution: bool,
  schedule: Schedule,
  oversight: Oversight

Schedule
  kind (cron|interval|on_event|manual),
  cron_expr?,                        // 5-field
  interval_sec?,
  event_name?,
  next_fire_at?                      // cached

Oversight
  mode (HITL|HOTL|HOOTL),
  checkpoint_label,
  rationale,
  auto_approve_after_sec?,           // HOTL only
  notify { ui: true }                // v1: UI only

Crew
  id, name,
  process (sequential|hierarchical),
  manager_model_id?,                 // hierarchical only
  agent_ids[], task_order[],
  memory_config,
  knowledge_source_ids[]             // v1: always empty
```

### 3.2 Runtime / activity entities

```text
Run
  id, crew_id? | task_id?, started_at, finished_at?, status (queued|running|done|failed|cancelled),
  trigger (manual|scheduled|chat|a2a),
  inputs (JSON), outputs (JSON)?, error?

RunEvent
  id, run_id, ts, kind, payload (JSON)
  // kinds: agent.started, agent.thinking, agent.tool_call, agent.tool_result,
  // task.started, task.done, oversight.pending, oversight.approved,
  // oversight.rejected, oversight.timed_out, run.completed, run.failed

OversightItem
  id, run_id, task_id, mode,
  state (pending|approved|rejected|timed_out),
  draft_output, decision?, decided_by?, decided_at?

ChatThread
  id, target_kind (crew|agent), target_id, title, created_at

ChatMessage
  id, thread_id, role (user|agent), agent_id?, content, ts, run_id?
```

### 3.3 Secrets

```text
Secret
  id, name, kind (api_key|bearer|header), encrypted_value (bytes)
```

`encrypted_value` is encrypted at the application layer with the SQLCipher master key — never exists in plaintext on disk. Plaintext exists only in memory during a running session.

---

## 4. Architecture

```text
┌────────────────────────────────────────────────────────────────┐
│  Vite + React SPA                                              │
│  ├─ Catalog pages   (Models, Abilities, MCPs, A2A,             │
│  │                   Tools, Agents, Tasks, Crews)              │
│  ├─ Master Chat                                                │
│  ├─ Monitor         (WebSocket-driven live feed)               │
│  ├─ Calendar        (scheduled tasks, next-fire-at view)       │
│  └─ Oversight Inbox (HITL gates + HOTL review items)           │
└────────────────────────────────────────────────────────────────┘
                       ↕ REST + WebSocket
┌────────────────────────────────────────────────────────────────┐
│  FastAPI backend (one process)                                 │
│  ├─ Catalog API           CRUD                                 │
│  ├─ Runner API            POST /crews/{id}/kickoff,            │
│  │                        POST /tasks/{id}/run,                │
│  │                        POST /runs/{id}/cancel               │
│  ├─ Chat API              POST /chat/threads,                  │
│  │                        POST /chat/{id}/send                 │
│  ├─ Oversight API         POST /oversight/{id}/approve|reject  │
│  ├─ Events WS             /ws/events?run_id=...                │
│  ├─ Vault (SQLCipher)     master-password key derivation       │
│  ├─ Scheduler             APScheduler AsyncIOScheduler         │
│  └─ Run executor          asyncio task pool                    │
└────────────────────────────────────────────────────────────────┘
                       ↕ in-process imports
┌────────────────────────────────────────────────────────────────┐
│  CrewAI runtime                                                │
│  ├─ Agent builder         DB row → crewai.Agent                │
│  ├─ Ability tools         per-ability wrappers, each bound     │
│  │                        to its own LLM                       │
│  ├─ MCP loader            crewai_tools.MCPServerAdapter        │
│  │                        (stdio | sse | streamable-http)      │
│  ├─ A2A loader            A2AClientConfig (v1 outbound)        │
│  ├─ Event bridge          crewai events → WS bus               │
│  └─ Oversight middleware  intercepts task lifecycle            │
└────────────────────────────────────────────────────────────────┘
                       ↕
                SQLite (SQLCipher-encrypted)
```

**One process.** FastAPI hosts the HTTP API, the WebSocket bus, the in-process scheduler, the vault, and the CrewAI runtime. Closing the terminal stops everything.

---

## 5. Per-ability model routing

CrewAI assigns one LLM per agent. To support different models per ability without forking CrewAI, **each ability becomes a tool the agent can call**, and each tool binds to its own model. The agent's primary `llm=` is the model bound to the orchestrating ability (Thinking or Writing).

| Ability    | Realized as                  | Default model class    |
|------------|------------------------------|------------------------|
| Thinking   | Agent's primary `llm=`       | Reasoning              |
| Writing    | Agent's primary `llm=`       | Reasoning              |
| Vision     | `VisionAnalyzeTool`          | Vision-capable         |
| Listening  | `AudioTranscribeTool`        | Speech-to-text         |
| Speaking   | `TTSGenerateTool`            | Text-to-speech         |
| Memorising | CrewAI memory + recall tool  | Embedding              |
| Access     | URL fetcher / API wrapper    | none                   |
| Custom     | User-defined Python or MCP tool | per-binding         |

**Validation rules (enforced at save time and again at kickoff):**

- Every agent must have at least one of `Thinking` or `Writing`.
- The agent's primary LLM is taken from the bound model of that ability.
- If an agent has `Vision`, its bound model must have `supports.vision = true`.
- A task's `required_abilities` must be a subset of its agent's `abilities`.

**Builder pseudocode:**

```python
agent = Agent(
    role=row.role, goal=row.goal, backstory=row.backstory,
    llm=build_llm(thinking_or_writing_model),
    tools=[
        *(ability_tool(a) for a in row.abilities if a.kind != "thinking" and a.kind != "writing"),
        *user_tools,
    ],
    mcps=[build_mcp(s) for s in row.mcp_servers],
    a2a=[build_a2a_client(e) for e in row.a2a_endpoints if e.direction == "client"],
    memory=row.memory_enabled,
    allow_delegation=row.allow_delegation,
)
```

---

## 6. MCP integration

- **Registry, not tags.** Each MCP server is a row. Agents reference servers by id.
- **stdio** servers: stored as `(command, args[], env{})`; spawned as subprocesses at kickoff via `crewai_tools.MCPServerAdapter`.
- **SSE / streamable-HTTP** servers: stored as `(url, headers{})` with optional auth ref; connection opened at kickoff.
- **Health-check probe.** `POST /mcp/{id}/probe` connects, lists tools, caches `available_tools[]`. Agent builder UI shows which tool names will land on the agent.
- Each MCP server's lifecycle is bounded by the run that activated it (closed when the run ends).

---

## 7. A2A integration

- **Outbound (client) — v1.** Register an external A2A agent by its agent-card URL. Attach to any of your agents → CrewAI delegates via `A2AClientConfig`. Configurable `timeout_sec` and `max_turns`.
- **Inbound (server) — v2.** Marking your own agents as A2A-exposed is deferred. The data model has the column today; the wiring lands in v2.

---

## 8. Oversight mapping

| Mode    | CrewAI mechanism                                | Master UX                                           |
|---------|--------------------------------------------------|-----------------------------------------------------|
| HITL    | `Task(human_input=True)` — CrewAI pauses        | Run halts. Inbox shows draft output + Approve/Reject + free-text feedback. |
| HOTL    | Task callback emits `oversight.pending` post-run | Run completes. Review item with `auto_approve_after_sec`. If timer expires unanswered → `timed_out` (treated as approved). |
| HOOTL   | No gate.                                         | Visible only in monitor / run history.             |

**Side-effect caveat.** HOTL rejection cannot un-send an email or un-publish a post. v1 records the rejection for the learning loop; the UI surfaces this irreversibility on every HOTL screen.

**HITL prompt redirection.** CrewAI's default `human_input=True` reads from stdin. The runtime overrides the input source via a thread-local channel that surfaces the prompt as an `oversight.pending` event and blocks until the UI replies via `POST /oversight/{id}/approve` (with optional rewritten output) or `reject`.

---

## 9. Scheduler

- **APScheduler** `AsyncIOScheduler` running inside the FastAPI process.
- Triggers: `cron` (5-field strings via croniter), `interval` (seconds), `manual` (no scheduled job), `on_event` (registered as a dispatch handler but not auto-fired in v1).
- Each scheduled task gets one APScheduler job, keyed by `task.id`. CRUD on `Schedule` re-registers the job.
- The Calendar view queries APScheduler `get_jobs()` plus task metadata for a 7- and 30-day window.

---

## 10. Master chat

Two thread types in v1 (broadcast deferred):

| Type        | Behavior                                                                                          |
|-------------|---------------------------------------------------------------------------------------------------|
| Crew thread | Each user message → ephemeral task injected into the crew with `inputs={"history": [...], "message": "..."}`. The crew's process runs; outputs stream back to the thread. |
| Agent thread | Single-agent mini-crew; one ad-hoc task; the agent uses its full abilities, tools, MCPs, A2A.  |

**Persistence.** `ChatThread` + `ChatMessage` rows. Each assistant turn links to a `Run` so you can jump from a chat message into Monitor for that run.

**Context windowing.** v1 sends the last 20 messages of the thread as `history`. Older messages are summarized only on user request (`Compact this thread` button). Memory-enabled agents also have their own CrewAI memory layer in parallel.

---

## 11. Monitor

Live event stream over WebSocket at `/ws/events?run_id=<id>`.

Event kinds:

```
agent.started        { agent_id, run_id }
agent.thinking       { agent_id, run_id, chunk }       // streamed
agent.tool_call      { tool_name, args }
agent.tool_result    { tool_name, output_excerpt }
task.started         { task_id }
task.done            { task_id, status, output }
oversight.pending    { oversight_item_id }              // UI flips into action mode
oversight.approved   { oversight_item_id }
oversight.rejected   { oversight_item_id }
oversight.timed_out  { oversight_item_id }
run.completed        { run_id }
run.failed           { run_id, error }
```

CrewAI's event-listener system emits the source events; the `event_bridge` adapts them into the schema above and writes each event to `RunEvent` (for replay) before broadcasting.

**Replay.** A past run can be replayed visually by streaming its `RunEvent` rows in order.

---

## 12. Secrets & security

- **Master password** prompted on every app launch.
- Key derivation: Argon2id (`argon2-cffi`), parameters tuned for ≥250 ms on the user's machine, salt persisted in the DB header.
- The derived key opens the SQLCipher-encrypted SQLite file *and* unlocks an in-memory secret cache.
- `Secret.encrypted_value` is AES-GCM-encrypted with the same key (defense in depth so secrets aren't simply page-readable inside the SQLCipher pages).
- Plaintext secrets exist only in process memory and are wiped on shutdown.
- **No recovery.** Forgotten master password = unrecoverable DB. Setup screen shows this prominently and suggests a printable recovery sheet for the user to write the password on.
- Lockout: after 5 consecutive failed attempts, app exits and recommends a DB backup.
- `.env` is used only for dev config (ports, log level), never for secrets.

---

## 13. Project structure

```
Auronexus/
├─ backend/
│  ├─ app/
│  │  ├─ main.py                 FastAPI app + lifespan (scheduler, vault)
│  │  ├─ db/                     SQLAlchemy models + Alembic migrations
│  │  ├─ api/                    routers: catalog, runs, chat, oversight, ws
│  │  ├─ runtime/
│  │  │  ├─ agent_builder.py     DB row → crewai.Agent
│  │  │  ├─ ability_tools/       vision.py, audio.py, tts.py, memory.py, access.py
│  │  │  ├─ mcp_loader.py
│  │  │  ├─ a2a_loader.py
│  │  │  ├─ event_bridge.py      crewai events → WS bus + RunEvent rows
│  │  │  └─ oversight.py
│  │  ├─ scheduler.py
│  │  ├─ vault.py                SQLCipher + master-password handling
│  │  └─ config.py
│  ├─ pyproject.toml             uv-managed
│  └─ tests/
├─ frontend/
│  ├─ src/
│  │  ├─ pages/                  Catalog/*, Chat, Monitor, Calendar, Oversight, Login
│  │  ├─ components/             cards (port mockup styles), forms,
│  │  │                          MonitorFeed, ChatPanel, AbilityPicker
│  │  ├─ api/                    typed client (openapi-typescript)
│  │  ├─ ws/                     event-stream hooks
│  │  └─ store/                  Zustand + TanStack Query
│  ├─ index.html                 keyed to mockup palette / typography
│  ├─ vite.config.ts
│  └─ package.json
├─ scripts/
│  ├─ install.ps1                Windows one-shot setup
│  ├─ run.ps1                    launch
│  └─ seed_catalog.py            imports 21 agents from autari_agents_v2.html
├─ docs/
│  └─ superpowers/specs/         design docs
├─ .adrflow/
├─ .codegraphcontext/
└─ README.md
```

---

## 14. Tech stack

| Layer            | Choice                                                | Why |
|------------------|-------------------------------------------------------|-----|
| Frontend         | Vite + React + TypeScript + Tailwind + TanStack Query + Zustand | Matches the user's stack pick; ports the mockup styling cleanly. |
| Backend          | FastAPI + Uvicorn + Pydantic v2                       | Async, types align with the TS client via openapi-typescript. |
| ORM              | SQLAlchemy 2 + Alembic                                | Migrations matter even single-user; schema will evolve. |
| DB               | SQLite via SQLCipher (`sqlcipher3-binary`)            | Encrypted catalog. Plain SQLite as fallback if wheel install fails on the user's machine — flagged as a risk. |
| Scheduler        | APScheduler `AsyncIOScheduler`                        | Plays cleanly with FastAPI's asyncio loop. |
| Agent runtime    | `crewai`, `crewai-tools`, `crewai[a2a]`               | Native MCP + A2A. Versions pinned. |
| Python pkg mgr   | `uv`                                                  | Matches "clone + install + done." |
| JS pkg mgr       | `pnpm`                                                | Fast, disk-friendly. |
| Hashing / KDF    | `argon2-cffi`                                         | Memory-hard KDF for master password. |

---

## 15. Setup / install flow

```powershell
git clone <repo> Auronexus
cd Auronexus
.\scripts\install.ps1
# - installs uv (if missing)
# - installs pnpm (if missing)
# - runs `uv sync` in backend/
# - runs `pnpm install` in frontend/
# - builds the frontend into backend/static/
# - prepares an empty Alembic-migrated SQLCipher DB on first launch
.\scripts\run.ps1
# - starts uvicorn on http://localhost:8765
# - opens the URL in the default browser
# - first-run flow: create master password → optional seed import → catalog blank slate
```

No Docker. One terminal. Closing the terminal stops everything.

---

## 16. MVP scope

**In v1:**

- Full catalog CRUD: Models, Abilities, MCP Servers, A2A Endpoints, Tools, Agents, Tasks, Crews.
- Per-ability model binding with validation.
- Run buttons on Task and Crew (sync small / async with monitor).
- Master chat for Agent and Crew threads.
- Live Monitor + run replay.
- Scheduler: cron, interval, manual.
- HITL and HOOTL end-to-end. HOTL with auto-approve timer.
- A2A outbound (client).
- SQLCipher vault with master password.
- Seed importer for the 21 agents in `autari_agents_v2.html`.
- End-to-end proof: the **SEO agent** and **Profile Optimizer agent** run, are schedulable, monitorable, and chat-able.

**Deferred to v2+:**

- Broadcast chat across all agents in a crew.
- `on_event` external producers (webhook receivers).
- A2A inbound (exposing your own agents as A2A servers).
- Cost tracking, budget caps, per-agent spend dashboards.
- Knowledge sources / RAG.
- Multi-user, permissions, audit log.
- Export to standalone CrewAI project folders (explicitly dropped — user does not want export).
- Mobile / responsive UI.

---

## 17. Risks & open questions

1. **HOTL "rollback" is fake.** External side effects can't be undone. UI surfaces this irreversibility prominently; rejections are recorded for the learning loop, not as undo operations.
2. **Long-running scheduled jobs in-process.** A hung CrewAI run consumes an asyncio worker. v1 enforces `asyncio.timeout` per task (default 10 min, overridable per task). If this becomes a real problem, v2 moves runs to a Celery/RQ worker.
3. **SQLCipher on Windows.** `sqlcipher3-binary` ships Windows wheels; verify on the user's machine during week 1. Fallback: ship `pysqlcipher3` built-from-source instructions, or temporarily fall back to plain SQLite + per-row AES-GCM (degraded mode, flagged in UI).
4. **Per-ability tool routing fidelity.** Passive abilities (e.g., always-on listening) don't map cleanly to a tool call. v1 implements them as on-demand tools (agent explicitly invokes `audio_transcribe`); event-driven streaming is a v2 problem.
5. **CrewAI API churn.** MCP and A2A integrations are recent in CrewAI. We pin a specific minor version in `pyproject.toml` and add an integration smoke test that runs on dependency bumps in CI.
6. **Master password recovery is impossible.** UI must say this loud at setup. Suggest a printable recovery sheet.
7. **HITL prompt redirection.** Depends on CrewAI's internal stdin call site staying stable. If CrewAI changes this, we may need to fork the input source — flagged as a watchpoint.

---

## 18. Build plan (5 weeks)

| Week | Deliverable |
|------|-------------|
| 1 | Backend + frontend scaffolds. SQLCipher vault + master-password login. Model + Ability + Agent CRUD pages. Read-only catalog imported from `autari_agents_v2.html`. |
| 2 | MCP registry + probe. Agent builder UI with ability / tool / MCP attach. Task + Crew CRUD. |
| 3 | Runner: in-process CrewAI kickoff. Ability tools (vision, audio, tts, access). Event bridge. Monitor live feed. HITL via `human_input` redirection. |
| 4 | Scheduler + Calendar. HOTL review queue with auto-approve timer. A2A client. Master chat (Agent + Crew threads). |
| 5 | Polish. Seed the 21 agents. End-to-end SEO + Profile Optimizer demo. Install + run scripts. README. |

---

## 19. Acceptance criteria for v1

The system is "done" when, on a clean Windows 11 machine:

1. `git clone` + `install.ps1` + `run.ps1` produces a working app reachable at `http://localhost:8765`.
2. First-run master-password flow creates an encrypted DB.
3. The seed importer populates the 21 agents from the HTML mockup.
4. The Master can edit the SEO Agent, change its Vision ability's model, save, and see the change reflected in the next run.
5. A scheduled task on the SEO Agent fires on its cron schedule; Monitor streams its execution live.
6. A HITL task on the Profile Optimizer pauses, surfaces an approval prompt in the Oversight Inbox, and resumes when approved.
7. A HOTL task auto-approves after its timer expires.
8. Master chat opens a thread with the SEO Agent, sends a message, and gets a streamed reply tied to a viewable Run.
9. Closing the terminal cleanly stops all in-process workers and the scheduler.
