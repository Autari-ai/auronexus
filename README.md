# Auronexus

A single-user, local visual orchestration system over CrewAI. Define abilities, agents, tasks, schedules, oversight, MCP tool servers, and A2A endpoints. Run crews, watch them live, and chat with them — all in one app.

**Status:** v1 (MVP)

## Quick start (Windows)

```powershell
git clone <repo-url> Auronexus
cd Auronexus
.\scripts\install.ps1
.\scripts\run.ps1
```

Open <http://127.0.0.1:8765>. Set a master password. There is no recovery — store it safely.

## What's in v1

- Catalog: Models, Abilities, MCP Servers, A2A Endpoints, Tools, Agents, Tasks, Crews
- Per-ability model binding (Vision uses your vision model, TTS uses your TTS model, etc.)
- In-process CrewAI runner with live event streaming
- Schedules: cron, interval, manual
- Oversight per task: HITL (pause), HOTL (post-run review with auto-approve timer), HOOTL (none)
- Master chat: per-agent and per-crew threads
- Live monitor + calendar of upcoming fires
- SQLCipher-encrypted catalog under a master password
- Seed importer for the 21 agents from `autari_agents_v2.html`

## Spec / Plan

- Spec: `docs/superpowers/specs/2026-05-12-auronexus-design.md`
- Plan: `docs/superpowers/plans/2026-05-12-auronexus-v1-implementation.md`
- Smoke test: `docs/v1-smoke-test.md`

## Architecture (one paragraph)

One Python process (FastAPI + Uvicorn) hosts the catalog API, scheduler, WebSocket bus, vault, and the in-process CrewAI runtime. The Vite + React + TypeScript SPA is built into `backend/app/static/` and served by the same process. SQLCipher-encrypted SQLite stores everything under a master password. Each ability is realized as a tool the agent calls; each tool binds to its own model.
