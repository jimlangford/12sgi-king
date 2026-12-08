# Local-first AI and tenant boundaries

This is the current implementation guide for Claude Code, Codex, GitHub Copilot,
and the local AI. It records repository-backed behavior; it is not authorization
to deploy, publish, change production, or access private owner data.

## Read before changing code

1. `CANON.md` and `AGENTS.md` define the standing boundaries and repository rules.
2. `docs/ACTIVE_AGENT_HANDOFF.md` identifies current ownership, holds, and next actions.
3. `docs/AI_CHANGE_BROADCAST.md` and the latest entries in
   `docs/AI_CHANGE_FEED.jsonl` explain cross-agent coordination.
4. Read the relevant service documentation and tests before changing that service.

The local AI is the owner's primary system. Other agents are scoped helpers, not
independent operators. The repository feed is shared context; it does not send a
message to a live Claude or other AI chat.

## Local-first runtime

- The local machine is the primary runtime for local AI, Neo4j, private services,
  and deployment. GitHub is a source-control and support surface, not the local
  runtime.
- The repository's v2 service authorization uses the Auth service for verified
  token introspection. Local model execution is routed through the GPU Router;
  do not add cloud AI providers or silently fall back to them.
- Shared compute does not imply shared tenant data. Do not duplicate models,
  databases, containers, or hardware per tenant unless an owner-approved
  requirement and migration plan demonstrate the need.
- Validation is not deployment approval. Do not start/restart services, alter
  queues, publish content, or bypass a production pause because tests pass.

## Tenant isolation contract

Treat Civic, Studio, Game, Music/Video, and each other creative business as
independent access domains. Their identifiers must not inherit permissions from
another domain. A shared host, local model runner, or database is not an
authorization boundary.

For authenticated v2 business APIs:

- The Auth service's verified `tenant_id` claim is the caller's tenant scope.
  `services/authz.py` owns the shared `require_claims`,
  `enforce_tenant_scope`, and `enforce_resource_tenant` checks.
- Never trust a tenant ID supplied only in a request body, query parameter,
  browser state, prompt, or agent-provided context. If a caller supplies a
  tenant ID, compare it with the verified claim; reject a mismatch.
- Persist a tenant ID on every tenant-owned record/job and scope reads, writes,
  status changes, and downstream service calls to that ID. Verify ownership of
  the resource, not just the caller's role or scope.
- Owner cross-tenant access is permitted only on an endpoint that explicitly
  allows it and must use the existing audited override behavior. Do not turn
  Owner access into an implicit default for ordinary endpoints.
- Service identity and service-to-service trust do not replace end-user tenant
  authorization. Forward the caller's authorization where downstream services
  must independently enforce access.

Verified examples and regression coverage:

- Tenant cases: `services/tenant/app/main.py`;
  `tests/v2/test_v2_integration_stack.py` covers cross-tenant reads/writes,
  request overrides, missing claims, and explicit Owner access.
- Game lobby: `services/games/app/main.py`;
  `tests/v2/test_games_multiplayer.py` covers allowed game-tenant membership
  and rejection of a different tenant.
- GPU jobs: `tests/v2/test_gpu_router_hardening.py` covers tenant-bound jobs,
  operational filters, and non-owner isolation.
- Gateway tool execution: `tests/v2/test_ai_gateway_execution_boundary.py`
  covers caller-token forwarding to tenant-guarded service reads.

These are service-specific contracts, not proof that every repository data
surface is tenant-private.

## Neo4j and graph boundary

Neo4j and King Bridge are local graph infrastructure, but the current graph tree
helper (`services/king_bridge/app/_tree.py`) deliberately aggregates Studio
assets, civic chains, money-flow data, cross-links, surfaces, and learning
summaries. Do not describe that aggregate as a tenant-isolated private API, and
do not expose it to a new audience based only on v2 SQLite tenant tests.

The `/api/v2/bridge/tree` handler currently does not authenticate a caller. The
Compose host mapping binds King Bridge port 8109 to `127.0.0.1`; this network
boundary is not tenant authorization. Do not forward this route through a
public proxy, iframe, or registered-user backend bridge. Its response includes
the configured Neo4j HTTP endpoint as well as an aggregate across domains.

Before adding tenant-private graph reads or writes, trace the complete path:
ingestion, node/relationship ownership fields, queries, API authentication,
downstream callers, and regression tests. Every private result must be filtered
by verified claims at the API boundary and by resource ownership in the graph
query. Preserve existing public civic outputs and owner-only surfaces. Separate
Neo4j databases or subgraphs are not currently an implemented tenant boundary.

`config/tenant_registry.v2.json` is not referenced by runtime code in this
repository and is not an authorization source. In particular, its current
`civic` → `studio` parent mapping must not be used to grant inherited access or
to override the owner's stated independent business boundaries. If the registry
becomes operational, first reconcile its hierarchy with the canonical tenant
IDs and add schema/authorization tests.

## Cross-agent change visibility

After a material change is validated, update `docs/ACTIVE_AGENT_HANDOFF.md` and
append one safe `PUBLIC` or `BRIDGE` event using `tools/announce_ai_change.py`.
State what changed, what checks ran, what was not done, and the next safe action.
Do not include credentials, private paths, private data, or claims of direct
delivery to another AI. Follow `docs/AI_CHANGE_BROADCAST.md`.
