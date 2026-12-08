# Claude / External AI Integration

This guide is kept as a compatibility entry point for agents that already look
for this filename. The current repository-backed guidance is
[`docs/AI_SYSTEM_GUIDE.md`](docs/AI_SYSTEM_GUIDE.md).

Before acting, read `CANON.md`, `AGENTS.md`,
`docs/ACTIVE_AGENT_HANDOFF.md`, and `docs/AI_CHANGE_BROADCAST.md`. The active
handoff and change feed are shared repository context; they do not deliver
messages to a separate live Claude chat.

## Operating boundaries

- The owner's local AI is the primary system. Claude and other external agents
  are helpers for the specific task the owner requested.
- Use verified Auth claims for tenant authorization. Never infer access from
  client-supplied tenant IDs, a prompt, or a parent/child label in a registry.
- Keep tenant data isolated across Civic, Studio, Game, Music/Video, and other
  creative businesses. Existing per-service tests and the Neo4j limitations are
  documented in `docs/AI_SYSTEM_GUIDE.md`.
- Do not add cloud AI fallback or claim tenant-private isolation for the
  aggregated Neo4j tree without completing the documented authorization and
  ownership trace.
- Tests and builds do not authorize deployment, service restarts, queue writes,
  publishing, or bypassing an owner production pause.

## Safe local checks

Use the repository's non-deploying validation entry points documented in
`README.md` and `tools/local_validation.py`. Check tool availability first and
run only the smallest checks relevant to the change. Never use
`docker compose down -v` as a generic restart or troubleshooting step: it
deletes named volumes and can destroy local databases and other persistent
state.

After a material change is ready for other agents, follow
`docs/AI_CHANGE_BROADCAST.md` to update the handoff and append a safe repository
change-feed event. Do not claim that Claude ran, received a direct notification,
or changed the owner's local system unless that is independently verified.
