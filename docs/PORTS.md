# King port map (verified 2026-12-02)

Architecture: hybrid. Docker runs the V2 API tier; native processes on the King run the host tier (king_serve, workboard_server, ComfyUI, watchdogs). Tailscale serve is the front door (king.tail760750.ts.net).

## Docker services (12sgi-king project, docker-compose.v2.yml + local override)

All published on host loopback only (127.0.0.1) unless noted.

| Host port | Container port | Service | Notes |
|---|---|---|---|
| 8101 | 8101 | auth | |
| 8102 | 8102 | tenant | |
| 8103 | 8103 | documents | |
| 8104 | 8104 | storage | |
| 8105 | 8105 | ai | |
| 8106 | 8000 | health | |
| 8107 | 8107 | gpu-router | |
| 8108 | 8108 | studio-assets (separate project) | |
| 8109 | 8109 | king-bridge | health: /api/v2/ready |
| 8110 | 8110 | ai-gateway | |
| 8080 | 80 | web-server | |
| 7474 / 7687 | 7474 / 7687 | lotus-neo4j | |
| 8798 | 8799 | board-api (services.board_api.main:app) | published via docker-compose.override.yml on the King; app binds 0.0.0.0 inside container; health: /health, API under /api/* |

connector-runner and games containers expose ports internally only (not published to host).

## Native host services

| Host port | Process | Notes |
|---|---|---|
| 8799 | king_serve.py (C:\Users\12sgi\AppData\Local\king-extract\) | console/static tier; no /health route (404 expected) |
| 8000 | ComfyUI | |

## Rules

- Apps inside containers must bind 0.0.0.0, not 127.0.0.1, or published ports cannot reach them (board-api fix, 2026-12-02).
- The board-api app module is services.board_api.main:app. services.gordon_api has no `app` attribute; pointing uvicorn at it crash-loops.
- Machine-local compose changes go in docker-compose.override.yml on the King, not in docker-compose.v2.yml.
- Probes: Docker APIs on their host ports above; king_serve on 8799; Tailscale /board routes to the workboard tier.
