# Auronexus v1 smoke test

Run these on a clean install. Each item maps to a spec §19 acceptance criterion.

1. clone + install + run produces a working app at http://127.0.0.1:8765
2. First-run creates encrypted DB
3. Seed importer populates 21 agents
4. Edit SEO Agent vision ability model — persists
5. Cron task fires; Monitor streams events
6. HITL pauses; Inbox approval resumes the run
7. HOTL auto-approves after timer
8. Master chat with SEO Agent produces a streamed reply tied to a Run
9. State persists across restart
