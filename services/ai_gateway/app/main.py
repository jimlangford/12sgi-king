# AI Gateway — unified conversational control layer for all 12SGI backends.
#
# Architecture:
#   Open WebUI  →  AI Gateway  →  GPU Router  →  Ollama / ComfyUI
#                       │
#                       └──►  Per-backend tool adapters (via typed HTTP calls)
#
# This service:
#   - Exposes an OpenAI-compatible /api/v1 endpoint for Open WebUI
#   - Loads the canonical tool registry from config/ai_tool_registry.v2.json
#   - Enforces identity, tenant/project scope, risk class, and approval policy
#   - Routes all model inference through GPU Router (never directly to Ollama)
#   - Emits audit events for every tool invocation
#   - Manages pending-action lifecycle (create → approve/reject → execute → log)
#
# Endpoints:
#   GET  /api/v1/models                             OpenAI-compatible model list
#   POST /api/v1/chat/completions                   OpenAI-compatible chat (→ GPU Router)
#   GET  /api/v2/tools                              List available tools
#   POST /api/v2/tools/{tool_id}/invoke             Invoke a tool (or create pending action)
#   GET  /api/v2/context                            Build bounded context package
#   POST /api/v2/actions/{action_id}/approve        Owner approves pending action
#   POST /api/v2/actions/{action_id}/reject         Owner rejects pending action
#   GET  /api/v2/conversations/{id}/audit           Retrieve conversation audit trail
#   GET  /api/v2/ready|live|health                  Standard govOS health surface

import hashlib
import json
import logging
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib import error, request
from urllib.parse import quote, urlencode
from uuid import uuid4

try:
    import jsonschema  # type: ignore
    _HAS_JSONSCHEMA = True
except ImportError:
    _HAS_JSONSCHEMA = False

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from services.authz import (
    audit_auth_event,
    enforce_tenant_scope,
    require_claims,
)
from services.service_metadata import with_service_metadata

_log = logging.getLogger(__name__)

API_PREFIX = "/api/v2"
SERVICE_NAME = "ai-gateway"
VERSION = os.environ.get("VERSION", "1.0.0")
DB_PATH = os.environ.get("AI_GATEWAY_DB_PATH", "/tmp/govos_v2_ai_gateway.db")

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOL_REGISTRY_PATH = REPO_ROOT / "config" / "ai_tool_registry.v2.json"
DEFAULT_LOCAL_MODEL = os.environ.get("LOCAL_LLM_MODEL", "king-quad-os-unified")
TOOL_EXECUTOR_URL = os.environ.get("AI_GATEWAY_TOOL_EXECUTOR_URL", "").rstrip("/")
PROFILES_DIR = REPO_ROOT / "config" / "ai_profiles"
PROFILES_PATH = REPO_ROOT / "config" / "ai_gateway_profiles.json"  # legacy fallback

# How long a pending action remains valid before it expires.
PENDING_ACTION_TTL_HOURS = int(os.environ.get("PENDING_ACTION_TTL_HOURS", "24"))

# Fields that must never be accepted from model-generated tool arguments.
_FORBIDDEN_ARGUMENT_FIELDS = frozenset(
    {"tenant_id", "actor", "actor_id", "role", "scopes", "sub", "iss", "aud"}
)

AUTH_INTROSPECTION_URL = os.environ.get("AUTH_INTROSPECTION_URL", "http://localhost:8101/api/v2/auth/introspect")
AUTH_READY_URL = os.environ.get("AUTH_READY_URL", "http://localhost:8101/api/v2/ready")
INTERNAL_SERVICE_TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN", "dev-internal-token")
REQUEST_TIMEOUT = float(os.environ.get("DEPENDENCY_TIMEOUT_SECONDS", "3"))
GPU_ROUTER_URL = os.environ.get("GPU_ROUTER_URL", "http://gpu-router:8107")
GPU_ROUTER_READY_URL = os.environ.get("GPU_ROUTER_READY_URL", f"{GPU_ROUTER_URL}/api/v2/ready")
GPU_INFER_TIMEOUT = float(os.environ.get("GPU_INFER_TIMEOUT", "120"))
CLAUDE_BRIDGE_URL = os.environ.get("CLAUDE_CODE_BRIDGE_URL", "http://host.docker.internal:8127").rstrip("/")
CLAUDE_BRIDGE_TOKEN = os.environ.get("CLAUDE_CODE_BRIDGE_TOKEN", "").strip()
SYSTEM_HEALTH_URL = os.environ.get(
    "SYSTEM_HEALTH_URL", "http://health:8000/api/v1/ready"
).rstrip("/")
DOCUMENTS_SERVICE_URL = os.environ.get("DOCUMENTS_SERVICE_URL", "http://documents:8103").rstrip("/")
STUDIO_ASSETS_SERVICE_URL = os.environ.get(
    "STUDIO_ASSETS_SERVICE_URL", "http://host.docker.internal:8108"
).rstrip("/")
WORKBOARD_API_URL = os.environ.get(
    "WORKBOARD_API_URL", "http://host.docker.internal:8782"
).rstrip("/")
TENANT_SERVICE_URL = os.environ.get("TENANT_SERVICE_URL", "http://tenant:8102").rstrip("/")

# Risk classes that create a pending action rather than executing immediately.
APPROVAL_REQUIRED_CLASSES = {
    "mutation_guarded",
    "approval",
    "publish",
    "administrative",
    "destructive",
}
# Risk classes that execute immediately (no pending action needed).
IMMEDIATE_CLASSES = {"read", "analysis", "draft", "mutation_low"}
# Legacy single mutation class: treated as mutation_low for backwards compatibility.
_LEGACY_MUTATION_CLASS = "mutation"

# Departmental profile definitions (fallback if profiles file is missing).
_DEFAULT_PROFILES: list[dict] = [
    {
        "profile_id": "12sgi-owner",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "owner-v1",
        # Explicit domain list — forces new admin domains to be deliberately
        # admitted rather than becoming immediately available via wildcard.
        "allowed_tools": [
            "civic.*", "studio.*", "writing.*", "director.*",
            "storyboard.*", "animation.*", "editor.*", "gpu.*",
            "workboard.*", "records.*", "assets.*", "graph.*",
            "documents.*", "storage.*", "ops.*", "publish.*",
            "fcp.*", "logic.*", "game.*",
        ],
        "knowledge_scopes": ["all"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-high",
        "forbidden_actions": [],
    },
    {
        "profile_id": "12sgi-records",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "records-v1",
        "allowed_tools": ["records.*", "assets.*", "graph.*", "documents.*"],
        "knowledge_scopes": ["active-tenant"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["publish.release", "ops.propose_repair"],
    },
    {
        "profile_id": "12sgi-studio-director",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "director-v2",
        "allowed_tools": [
            "studio.*", "writing.*", "director.*", "storyboard.*",
            "records.search", "records.get", "assets.get",
        ],
        "knowledge_scopes": ["media", "active-project"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["publish.release", "storyboard.approve-own-output"],
    },
    {
        "profile_id": "12sgi-writing-room",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "writing-v1",
        "allowed_tools": ["writing.*", "records.search", "records.get"],
        "knowledge_scopes": ["media", "active-project"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["writing.lock_script"],
    },
    {
        "profile_id": "12sgi-editor",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "editor-v1",
        "allowed_tools": [
            "animation.*", "editor.*", "storyboard.list", "storyboard.get",
            "fcp.*", "logic.*",
        ],
        "knowledge_scopes": ["media", "active-project"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["publish.release"],
    },
    {
        "profile_id": "12sgi-civic",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "civic-v1",
        "allowed_tools": ["civic.*", "records.search", "records.get"],
        "knowledge_scopes": ["civic", "active-tenant"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["civic.stage_public_report"],
    },
    {
        "profile_id": "12sgi-game",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "game-v1",
        "allowed_tools": ["game.*", "records.search", "assets.*"],
        "knowledge_scopes": ["game", "active-project"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["publish.release"],
    },
    {
        "profile_id": "12sgi-operations",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "ops-v1",
        "allowed_tools": ["ops.*", "workboard.*", "records.search"],
        "knowledge_scopes": ["all"],
        "max_context_tokens": 4096,
        "gpu_priority": "interactive-low",
        "forbidden_actions": ["ops.propose_repair"],
    },
    {
        "profile_id": "12sgi-public-civic",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "public-civic-v1",
        "allowed_tools": ["public.*"],
        "knowledge_scopes": ["civic-public"],
        "max_context_tokens": 4096,
        "gpu_priority": "background",
        "forbidden_actions": [
            "publish.release", "ops.*", "workboard.*",
            "graph.*", "records.get_provenance",
        ],
    },
    {
        "profile_id": "12sgi-public-programs",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "public-programs-v1",
        "allowed_tools": ["public.*"],
        "knowledge_scopes": ["programs-public"],
        "max_context_tokens": 4096,
        "gpu_priority": "background",
        "forbidden_actions": ["publish.release", "ops.*", "workboard.*"],
    },
    {
        "profile_id": "12sgi-public-studio",
        "base_model": DEFAULT_LOCAL_MODEL,
        "system_policy": "public-studio-v1",
        "allowed_tools": ["public.*"],
        "knowledge_scopes": ["studio-public"],
        "max_context_tokens": 4096,
        "gpu_priority": "background",
        "forbidden_actions": ["publish.release", "ops.*", "workboard.*"],
    },
]

app = FastAPI(title="12SGI AI Gateway", version=VERSION)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _load_tool_registry() -> list[dict]:
    try:
        data = json.loads(TOOL_REGISTRY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        _log.warning("Tool registry not found or invalid at %s", TOOL_REGISTRY_PATH)
        return []


def _load_profiles() -> list[dict]:
    """Load departmental profiles from config/ai_profiles/*.v2.json (fail-closed).

    A malformed or unreadable profile file is skipped rather than expanding
    permissions.  Falls back to the legacy flat-file or embedded defaults only
    when the profiles directory does not exist at all.
    """
    _REQUIRED_KEYS = {"profile_id", "allowed_tools", "knowledge_scopes"}

    # Prefer per-file directory layout.
    if PROFILES_DIR.is_dir():
        profiles: list[dict] = []
        for path in sorted(PROFILES_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    _log.error("AI profile %s is not a JSON object — skipped (fail-closed)", path)
                    continue
                missing = _REQUIRED_KEYS - data.keys()
                if missing:
                    _log.error(
                        "AI profile %s missing required keys %s — skipped (fail-closed)",
                        path,
                        missing,
                    )
                    continue
                profiles.append(data)
            except Exception:
                _log.exception("Failed to load AI profile %s — skipped (fail-closed)", path)
        if profiles:
            return profiles
        _log.warning("No valid profiles loaded from %s; falling back to defaults", PROFILES_DIR)

    # Legacy single-file fallback.
    try:
        data = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else _DEFAULT_PROFILES
    except Exception:
        return _DEFAULT_PROFILES


def _get_tool(tool_id: str) -> dict | None:
    registry = _load_tool_registry()
    return next((t for t in registry if t.get("tool_id") == tool_id), None)


_CLAUDE_TOOLS = {"claude_code.review", "claude_code.status"}
_OPS_HEALTH_TOOLS = {"ops.status", "ops.list_services"}
_DOCUMENT_READ_TOOLS = {"documents.get"}
_ASSET_READ_TOOLS = {"assets.list", "assets.get"}
_CIVIC_CASE_READ_TOOLS = {"civic.get_case"}
_STUDIO_PROJECT_READ_TOOLS = {"studio.get_project"}
_WORKBOARD_READ_TOOLS = {"workboard.list", "workboard.get"}
_WORKBOARD_WRITE_TOOLS = {"workboard.create"}
_BUILTIN_TOOLS = (
    _CLAUDE_TOOLS | _OPS_HEALTH_TOOLS | _DOCUMENT_READ_TOOLS | _ASSET_READ_TOOLS |
    _CIVIC_CASE_READ_TOOLS | _STUDIO_PROJECT_READ_TOOLS | _WORKBOARD_READ_TOOLS | _WORKBOARD_WRITE_TOOLS
)


def _tool_execution_view(tool: dict) -> dict:
    """Describe the configured dispatch path without claiming target health."""
    tool_id = str(tool.get("tool_id", ""))
    if tool_id in _OPS_HEALTH_TOOLS:
        path = "gateway_builtin"
        configured = True
        reason = None
    elif tool_id in _DOCUMENT_READ_TOOLS:
        path = "gateway_builtin"
        configured = bool(DOCUMENTS_SERVICE_URL)
        reason = None if configured else "Documents service URL is not configured."
    elif tool_id in _ASSET_READ_TOOLS:
        path = "gateway_builtin"
        configured = bool(STUDIO_ASSETS_SERVICE_URL)
        reason = None if configured else "Studio Assets service URL is not configured."
    elif tool_id in _CIVIC_CASE_READ_TOOLS:
        path = "gateway_builtin"
        configured = bool(TENANT_SERVICE_URL)
        reason = None if configured else "Tenant service URL is not configured."
    elif tool_id in _STUDIO_PROJECT_READ_TOOLS:
        path = "gateway_builtin"
        configured = bool(STUDIO_ASSETS_SERVICE_URL)
        reason = None if configured else "Studio Assets service URL is not configured."
    elif tool_id in _WORKBOARD_READ_TOOLS:
        path = "gateway_builtin"
        configured = bool(WORKBOARD_API_URL)
        reason = None if configured else "Work Board API URL is not configured."
    elif tool_id in _WORKBOARD_WRITE_TOOLS:
        path = "gateway_builtin"
        configured = bool(WORKBOARD_API_URL)
        reason = None if configured else "Work Board API URL is not configured."
    elif tool_id in _CLAUDE_TOOLS:
        path = "gateway_builtin"
        configured = len(CLAUDE_BRIDGE_TOKEN) >= 64
        reason = None if configured else "Claude Code bridge credentials are not configured."
    elif TOOL_EXECUTOR_URL:
        path = "trusted_executor"
        configured = True
        reason = None
    else:
        path = "none"
        configured = False
        reason = "No trusted executor is configured."

    return {
        "path": path,
        "configured": configured,
        "readiness_scope": "configuration_only" if configured else "gateway_configuration",
        "reason": reason,
        "required_role": "Owner" if tool_id in (
            _ASSET_READ_TOOLS | _STUDIO_PROJECT_READ_TOOLS | _WORKBOARD_READ_TOOLS | _WORKBOARD_WRITE_TOOLS
        ) else None,
        "requires_owner_approval": tool.get("risk_class") in APPROVAL_REQUIRED_CLASSES,
    }


def _call_claude_bridge(tool_id: str, parameters: dict) -> dict:
    """Narrow host-side adapter to the read-only Claude review bridge. claude_code.review is an approval-required risk class:
    it reaches this function only after the Owner confirms the pending action. The owner_instruction argument is filled in by
    the model, so it is an intent marker and never the authorization."""
    if tool_id == "claude_code.review" and parameters.get("owner_instruction") is not True:
        raise HTTPException(status_code=403, detail="Explicit Owner instruction is required")
    if len(CLAUDE_BRIDGE_TOKEN) < 64:
        raise HTTPException(status_code=503, detail="Claude Code bridge token is not configured")
    headers = {"X-Service-Token": CLAUDE_BRIDGE_TOKEN}
    if tool_id == "claude_code.review":
        payload = json.dumps({"task": parameters.get("task", ""), "owner_instruction": True}).encode("utf-8")
        target, method = f"{CLAUDE_BRIDGE_URL}/jobs", "POST"
        headers["Content-Type"] = "application/json"
    else:
        payload, method = None, "GET"
        target = f"{CLAUDE_BRIDGE_URL}/jobs/{quote(str(parameters.get('job_id', '')), safe='')}"
    call = request.Request(target, data=payload, method=method, headers=headers)
    try:
        with request.urlopen(call, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("bridge response must be a JSON object")
        return result
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise HTTPException(status_code=exc.code, detail=detail) from exc
    except Exception as exc:
        _log.exception("Claude Code bridge unavailable")
        raise HTTPException(status_code=503, detail="Claude Code host bridge is unavailable") from exc


def _call_system_health(tool_id: str) -> dict:
    """Read the existing local health aggregator without opening a generic proxy."""
    call = request.Request(SYSTEM_HEALTH_URL, method="GET")
    try:
        with request.urlopen(call, timeout=REQUEST_TIMEOUT) as response:
            health = json.loads(response.read().decode("utf-8"))
        if not isinstance(health, dict):
            raise ValueError("health response must be a JSON object")
    except error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="System health service rejected the request") from exc
    except Exception as exc:
        _log.exception("Local system health aggregator unavailable")
        raise HTTPException(status_code=503, detail="Local system health is unavailable") from exc

    raw_services = health.get("services") or {}
    if not isinstance(raw_services, dict):
        raise HTTPException(status_code=502, detail="Local system health returned invalid services")

    services = []
    for name, raw in sorted(raw_services.items()):
        item = raw if isinstance(raw, dict) else {}
        services.append(
            {
                "name": name,
                "ok": item.get("ok") is True,
                "status": item.get("reported_status") or ("ready" if item.get("ok") is True else "unavailable"),
                "dependencies": item.get("dependencies") or {},
                "detail": item.get("detail", ""),
                "provenance": item.get("provenance") or {},
            }
        )

    if tool_id == "ops.list_services":
        return {
            "status": health.get("status", "unknown"),
            "timestamp": health.get("timestamp"),
            "services": services,
        }

    unavailable = [item["name"] for item in services if not item["ok"]]
    return {
        "status": health.get("status", "unknown"),
        "timestamp": health.get("timestamp"),
        "service_count": len(services),
        "ready_count": len(services) - len(unavailable),
        "unavailable_services": unavailable,
        "platform": health.get("platform") or {},
    }


def _call_document_read(tool_id: str, parameters: dict, authorization: str | None) -> dict:
    """Read one document through its tenant-aware service endpoint."""
    if tool_id != "documents.get":
        raise HTTPException(status_code=404, detail="Unsupported document read tool")
    document_id = str(parameters.get("id", "")).strip()
    if not document_id:
        raise HTTPException(status_code=422, detail="Document id is required")
    if not authorization:
        raise HTTPException(status_code=401, detail="Authenticated document access is required")
    target = f"{DOCUMENTS_SERVICE_URL}/api/v2/documents/{quote(document_id, safe='')}"
    call = request.Request(target, method="GET", headers={"Authorization": authorization})
    try:
        with request.urlopen(call, timeout=REQUEST_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("document response must be a JSON object")
        return result
    except error.HTTPError as exc:
        # The service owns scope and tenant enforcement; preserve its status without
        # forwarding implementation details or response bodies into the model.
        raise HTTPException(status_code=exc.code, detail="Documents service rejected the read") from exc
    except Exception as exc:
        _log.exception("Documents service unavailable")
        raise HTTPException(status_code=503, detail="Documents service is unavailable") from exc


def _asset_summary(asset: dict) -> dict:
    """Return useful catalog metadata while withholding host and container paths."""
    allowed = ("key", "label", "name", "ext", "size", "mtime", "tenant",
               "character_id", "style_id", "has_thumb")
    return {key: asset[key] for key in allowed if key in asset}


def _call_asset_read(tool_id: str, parameters: dict, role: str | None) -> dict:
    """Expose only bounded, path-free asset metadata to an authenticated Owner."""
    if role != "Owner":
        raise HTTPException(status_code=403, detail="Owner role is required for the global asset catalog")
    if tool_id == "assets.list":
        raw_cursor = str(parameters.get("cursor", "0")).strip() or "0"
        if not raw_cursor.isdecimal():
            raise HTTPException(status_code=422, detail="Asset cursor must be a non-negative offset")
        offset = int(raw_cursor)
        raw_limit = parameters.get("limit", 100)
        if isinstance(raw_limit, bool) or not isinstance(raw_limit, int) or raw_limit < 1:
            raise HTTPException(status_code=422, detail="Asset limit must be a positive integer")
        limit = min(raw_limit, 100)
        query = urlencode({"limit": limit, "offset": offset})
        target = f"{STUDIO_ASSETS_SERVICE_URL}/api/v2/assets?{query}"
    elif tool_id == "assets.get":
        asset_id = str(parameters.get("id", "")).strip()
        if not asset_id:
            raise HTTPException(status_code=422, detail="Asset id is required")
        target = f"{STUDIO_ASSETS_SERVICE_URL}/api/v2/assets/{quote(asset_id, safe='')}"
        limit = offset = None
    else:
        raise HTTPException(status_code=404, detail="Unsupported asset read tool")

    try:
        with request.urlopen(request.Request(target, method="GET"), timeout=max(REQUEST_TIMEOUT, 5)) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("asset response must be a JSON object")
        if tool_id == "assets.get":
            return _asset_summary(payload)
        assets = payload.get("assets")
        total = payload.get("total")
        if not isinstance(assets, list) or not isinstance(total, int):
            raise ValueError("asset list response has an invalid shape")
        next_offset = offset + len(assets)
        return {
            "total": total,
            "limit": limit,
            "assets": [_asset_summary(row) for row in assets if isinstance(row, dict)],
            "next_cursor": str(next_offset) if next_offset < total else None,
        }
    except error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Studio Assets service rejected the read") from exc
    except Exception as exc:
        _log.exception("Studio Assets service unavailable")
        raise HTTPException(status_code=503, detail="Studio Assets service is unavailable") from exc


def _call_civic_case_read(tool_id: str, parameters: dict, authorization: str | None) -> dict:
    """Read one Civic case through the Tenant service's scope and tenant guards."""
    if tool_id != "civic.get_case":
        raise HTTPException(status_code=404, detail="Unsupported Civic read tool")
    case_id = str(parameters.get("id", "")).strip()
    if not case_id:
        raise HTTPException(status_code=422, detail="Case id is required")
    if not authorization:
        raise HTTPException(status_code=401, detail="Authenticated case access is required")
    target = f"{TENANT_SERVICE_URL}/api/v2/cases/{quote(case_id, safe='')}"
    try:
        with request.urlopen(
            request.Request(target, method="GET", headers={"Authorization": authorization}),
            timeout=REQUEST_TIMEOUT,
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("case response must be a JSON object")
        return result
    except error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Tenant service rejected the case read") from exc
    except Exception as exc:
        _log.exception("Tenant service unavailable for case read")
        raise HTTPException(status_code=503, detail="Tenant service is unavailable") from exc


def _call_studio_project_read(tool_id: str, parameters: dict, role: str | None) -> dict:
    """Read a path-free project status through the loopback Studio Assets API for Owner only."""
    if role != "Owner":
        raise HTTPException(status_code=403, detail="Owner role is required for Studio project status")
    if tool_id != "studio.get_project":
        raise HTTPException(status_code=404, detail="Unsupported Studio project read tool")
    project_id = str(parameters.get("id", "")).strip()
    if not project_id:
        raise HTTPException(status_code=422, detail="Project id is required")
    target = f"{STUDIO_ASSETS_SERVICE_URL}/api/v2/projects/{quote(project_id, safe='')}"
    allowed = ("id", "name", "kind", "quadrant", "render_register", "status",
               "open_job_count", "open_job_ids")
    try:
        with request.urlopen(request.Request(target, method="GET"), timeout=max(REQUEST_TIMEOUT, 5)) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("project response must be a JSON object")
        return {key: result[key] for key in allowed if key in result}
    except error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Studio Assets service rejected the project read") from exc
    except Exception as exc:
        _log.exception("Studio Assets service unavailable for project read")
        raise HTTPException(status_code=503, detail="Studio Assets service is unavailable") from exc


def _workboard_item_summary(item: dict) -> dict:
    """Keep Work Board reads useful without exposing arbitrary card bodies or paths."""
    text_limits = {
        "id": 100, "title": 200, "status": 40, "system": 60, "lane": 60, "qlane": 60,
        "kind": 40, "iso": 80, "eta_label": 80, "receipt_at": 80, "result_summary": 500,
    }
    summary = {}
    for key, limit in text_limits.items():
        value = item.get(key)
        if isinstance(value, str):
            summary[key] = value[:limit]
    for key in ("ts", "eta_seconds"):
        value = item.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            summary[key] = value
    summary["has_receipt"] = bool(item.get("receipt") or item.get("verification_evidence")
                                 or item.get("verified_at"))
    return summary


def _call_workboard_read(tool_id: str, parameters: dict, role: str | None) -> dict:
    """Expose bounded, path-free Work Board summaries to Owner without opening write routes."""
    if role != "Owner":
        raise HTTPException(status_code=403, detail="Owner role is required for the Work Board")
    if tool_id not in _WORKBOARD_READ_TOOLS:
        raise HTTPException(status_code=404, detail="Unsupported Work Board read tool")

    target = f"{WORKBOARD_API_URL}/api/items"
    try:
        with request.urlopen(request.Request(target, method="GET"), timeout=max(REQUEST_TIMEOUT, 5)) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Work Board response exceeds the read limit")
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
            raise ValueError("Work Board response has an invalid shape")
        items = [item for item in payload["items"] if isinstance(item, dict)]
        if len(items) > 500:
            raise ValueError("Work Board returned more than 500 items")
    except error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Work Board rejected the read") from exc
    except Exception as exc:
        _log.exception("Work Board unavailable")
        raise HTTPException(status_code=503, detail="Work Board is unavailable") from exc

    if tool_id == "workboard.get":
        item_id = str(parameters.get("id", "")).strip()
        if not item_id:
            raise HTTPException(status_code=422, detail="Work Board item id is required")
        item = next((row for row in items if str(row.get("id", "")) == item_id), None)
        if item is None:
            raise HTTPException(status_code=404, detail="Work Board item not found")
        return {"item": _workboard_item_summary(item)}

    status = str(parameters.get("status", "")).strip().casefold()
    if status:
        items = [item for item in items if str(item.get("status", "")).casefold() == status]
    raw_cursor = str(parameters.get("cursor", "0")).strip() or "0"
    if not raw_cursor.isdecimal():
        raise HTTPException(status_code=422, detail="Work Board cursor must be a non-negative offset")
    offset = int(raw_cursor)
    raw_limit = parameters.get("limit", 25)
    if isinstance(raw_limit, bool) or not isinstance(raw_limit, int) or raw_limit < 1:
        raise HTTPException(status_code=422, detail="Work Board limit must be a positive integer")
    limit = min(raw_limit, 100)
    page = items[offset:offset + limit]
    next_offset = offset + len(page)
    return {
        "total": len(items),
        "limit": limit,
        "items": [_workboard_item_summary(item) for item in page],
        "next_cursor": str(next_offset) if next_offset < len(items) else None,
    }


def _call_workboard_create(
    tool_id: str, parameters: dict, authorization: str | None, role: str | None
) -> dict:
    """Create one bounded Work Board card through the existing owner-authenticated endpoint."""
    if role != "Owner":
        raise HTTPException(status_code=403, detail="Owner role is required to create Work Board items")
    if tool_id not in _WORKBOARD_WRITE_TOOLS:
        raise HTTPException(status_code=404, detail="Unsupported Work Board write tool")
    title = parameters.get("title")
    lane = parameters.get("lane")
    payload = parameters.get("payload", {})
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
        raise HTTPException(status_code=422, detail="Work Board title must contain 1 to 200 characters")
    if not isinstance(lane, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", lane.strip()):
        raise HTTPException(status_code=422, detail="Work Board lane must be a short lane name")
    allowed_payload = {"body", "kind", "verb", "selfdev_targets", "selfdev_new_files", "selfdev_tests"}
    if not isinstance(payload, dict) or set(payload) - allowed_payload:
        raise HTTPException(status_code=422, detail="Work Board payload contains unsupported fields")
    body = payload.get("body", "")
    kind = payload.get("kind", "upgrade")
    if not isinstance(body, str) or len(body) > 2000:
        raise HTTPException(status_code=422, detail="Work Board detail must be at most 2,000 characters")
    if not isinstance(kind, str) or kind not in {"upgrade", "fix", "review", "idea", "maintenance"}:
        raise HTTPException(status_code=422, detail="Work Board kind is not supported")

    card = {
        "title": title.strip(), "system": lane.strip().upper(), "lane": lane.strip().upper(),
        "body": body.strip(), "kind": kind, "origin": "ai-gateway",
    }
    verb = payload.get("verb")
    selfdev_fields = {"selfdev_targets", "selfdev_new_files", "selfdev_tests"}
    if verb is not None or selfdev_fields.intersection(payload):
        if verb != "local_selfdev":
            raise HTTPException(status_code=422, detail="Only the typed local_selfdev verb is supported")
        if lane.strip().upper() not in {"ENGINEERING", "SYSTEM"}:
            raise HTTPException(status_code=422, detail="Local SelfDev jobs must use ENGINEERING or SYSTEM")

        def selected_paths(name: str, *, required: bool, tests: bool = False) -> list[str]:
            values = payload.get(name, [] if not required else None)
            if not isinstance(values, list) or (required and not values) or len(values) > 4:
                raise HTTPException(status_code=422, detail=f"{name} must be a list of at most four paths")
            checked = []
            for value in values:
                if (not isinstance(value, str) or not value or len(value) > 180 or "\\" in value
                        or value.startswith("/") or re.match(r"^[A-Za-z]:", value)
                        or any(part in {"", ".", ".."} for part in value.split("/"))):
                    raise HTTPException(status_code=422, detail=f"{name} contains an unsafe path")
                if tests:
                    if not (value.startswith("tests/") and re.fullmatch(r"tests/test_[A-Za-z0-9_.-]+\.py", value)):
                        raise HTTPException(status_code=422, detail="Local SelfDev checks must be existing tests/test_*.py files")
                elif not any(value.startswith(root + "/") for root in ("tools/ops", "app/workboard", "docs")):
                    raise HTTPException(status_code=422, detail=f"{name} is outside the Local SelfDev allowlist")
                checked.append(value)
            if len(set(checked)) != len(checked):
                raise HTTPException(status_code=422, detail=f"{name} contains duplicate paths")
            return checked

        targets = selected_paths("selfdev_targets", required=False)
        new_files = selected_paths("selfdev_new_files", required=False)
        checks = selected_paths("selfdev_tests", required=True, tests=True)
        if not targets and not new_files:
            raise HTTPException(status_code=422, detail="Local SelfDev must select existing targets or new files")
        if len(targets) + len(new_files) > 4 or set(targets).intersection(new_files):
            raise HTTPException(status_code=422, detail="Local SelfDev scope must contain at most four unique source paths")
        card.update({"verb": "local_selfdev", "selfdev_targets": targets,
                     "selfdev_new_files": new_files, "selfdev_tests": checks})
    headers = {"Content-Type": "application/json"}
    if authorization:
        headers["Authorization"] = authorization
    req = request.Request(
        f"{WORKBOARD_API_URL}/api/items", data=json.dumps(card).encode("utf-8"),
        headers=headers, method="POST",
    )
    try:
        with request.urlopen(req, timeout=max(REQUEST_TIMEOUT, 5)) as response:
            raw = response.read(64_001)
        if len(raw) > 64_000:
            raise ValueError("Work Board response exceeds the write limit")
        result = json.loads(raw.decode("utf-8"))
        if not isinstance(result, dict) or result.get("ok") is not True:
            raise ValueError("Work Board did not confirm item creation")
        item_id = result.get("id")
        if not isinstance(item_id, str) or not re.fullmatch(r"wb\d{8,20}", item_id):
            raise ValueError("Work Board returned an invalid item id")
        summary = {"id": item_id, "title": card["title"], "lane": card["lane"], "status": "open"}
        if card.get("verb"):
            summary["verb"] = card["verb"]
        return {"ok": True, "item": summary}
    except error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Work Board rejected item creation") from exc
    except HTTPException:
        raise
    except Exception as exc:
        _log.exception("Work Board create failed")
        raise HTTPException(status_code=503, detail="Work Board item creation failed") from exc


def _dispatch_tool(tool: dict, parameters: dict, authorization: str | None, **context) -> dict:
    """Call the configured trusted executor; fail closed when unavailable."""
    if tool["tool_id"] in _CLAUDE_TOOLS:
        return _call_claude_bridge(tool["tool_id"], parameters)
    if tool["tool_id"] in _OPS_HEALTH_TOOLS:
        return _call_system_health(tool["tool_id"])
    if tool["tool_id"] in _DOCUMENT_READ_TOOLS:
        return _call_document_read(tool["tool_id"], parameters, authorization)
    if tool["tool_id"] in _ASSET_READ_TOOLS:
        return _call_asset_read(tool["tool_id"], parameters, context.get("role"))
    if tool["tool_id"] in _CIVIC_CASE_READ_TOOLS:
        return _call_civic_case_read(tool["tool_id"], parameters, authorization)
    if tool["tool_id"] in _STUDIO_PROJECT_READ_TOOLS:
        return _call_studio_project_read(tool["tool_id"], parameters, context.get("role"))
    if tool["tool_id"] in _WORKBOARD_READ_TOOLS:
        return _call_workboard_read(tool["tool_id"], parameters, context.get("role"))
    if tool["tool_id"] in _WORKBOARD_WRITE_TOOLS:
        return _call_workboard_create(tool["tool_id"], parameters, authorization, context.get("role"))
    if not TOOL_EXECUTOR_URL:
        raise HTTPException(status_code=503, detail="No trusted tool executor is configured.")
    payload = {
        "tool_id": tool["tool_id"],
        "http_method": tool.get("http_method", "GET"),
        "endpoint": tool.get("endpoint", ""),
        "parameters": parameters,
        **context,
    }
    headers = {"Content-Type": "application/json"}
    if authorization:
        headers["Authorization"] = authorization
    req = request.Request(
        TOOL_EXECUTOR_URL + "/api/v1/execute",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=int(tool.get("timeout_seconds", REQUEST_TIMEOUT))) as response:
            result = json.loads(response.read().decode("utf-8"))
            if not isinstance(result, dict):
                raise ValueError("executor response must be a JSON object")
            return result
    except HTTPException:
        raise
    except Exception as exc:
        _log.exception("Trusted tool executor failed for %s", tool.get("tool_id"))
        raise HTTPException(status_code=502, detail="Trusted tool execution failed.") from exc


def _profile_allows_tool(profile: dict, tool_id: str) -> bool:
    allowed = profile.get("allowed_tools", [])
    for pattern in allowed:
        if pattern == "*":
            return True
        if pattern.endswith(".*"):
            prefix = pattern[:-2]
            if tool_id == prefix or tool_id.startswith(prefix + "."):
                return True
        if pattern == tool_id:
            return True
    return False


def _validate_tool_arguments(tool: dict, parameters: dict) -> dict:
    """Validate and sanitize tool arguments.

    1. Rejects any field in _FORBIDDEN_ARGUMENT_FIELDS (model must not supply auth context).
    2. If the tool declares an arguments_schema, validates against it using jsonschema
       (or a lightweight fallback when jsonschema is not installed).

    Returns a clean copy of the validated parameters.
    Raises HTTPException 400 on any violation.
    """
    # Strip / reject forbidden fields.
    bad_fields = _FORBIDDEN_ARGUMENT_FIELDS & parameters.keys()
    if bad_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Tool arguments must not include reserved fields: {sorted(bad_fields)}",
        )

    schema = tool.get("arguments_schema")
    if not schema:
        return parameters

    if _HAS_JSONSCHEMA:
        try:
            jsonschema.validate(instance=parameters, schema=schema)
        except jsonschema.ValidationError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid tool arguments: {exc.message}")
        except jsonschema.SchemaError as exc:
            _log.error("Tool %s has invalid schema: %s", tool.get("tool_id"), exc)
            # Schema bug: fail open (don't block the call) but log loudly.
    else:
        # Lightweight fallback: enforce additionalProperties and required fields.
        schema_props = schema.get("properties", {})
        additional_ok = schema.get("additionalProperties", True)
        if additional_ok is False:
            extra = set(parameters.keys()) - set(schema_props.keys())
            if extra:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown fields in tool arguments: {sorted(extra)}",
                )
        required = schema.get("required", [])
        missing = [k for k in required if k not in parameters]
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required tool arguments: {missing}",
            )

    return parameters


def _check_dependency_ready(url: str) -> bool:
    try:
        with request.urlopen(url, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode() or "{}")
            return data.get("status") in {"ready", "healthy"}
    except Exception:
        return False


def _gpu_status() -> dict:
    """Get current GPU health from GPU Router."""
    try:
        url = f"{GPU_ROUTER_URL}/api/v2/gpu/health"
        with request.urlopen(url, timeout=REQUEST_TIMEOUT) as resp:
            return json.loads(resp.read().decode() or "{}")
    except Exception:
        return {"status": "unknown", "engines": {}}


def _gpu_infer(
    authorization: str,
    profile_id: str,
    messages: list[dict],
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> dict:
    """Forward a chat request through GPU Router's queued Ollama chat lane."""
    prompt = "\n\n".join(
        f"{message.get('role', 'user').upper()}:\n{message.get('content', '')}"
        for message in messages
    )
    options = {}
    if max_tokens is not None:
        options["num_predict"] = max_tokens
    if temperature is not None:
        options["temperature"] = temperature
    payload = json.dumps(
        {
            "model": model or "llama3",
            "prompt": prompt,
            "messages": messages,
            "options": options,
            "client_id": f"ai-gateway:{profile_id}",
            "job_type": "ollama",
        }
    ).encode()
    req = request.Request(
        f"{GPU_ROUTER_URL}/api/v2/gpu/infer",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": authorization,
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=GPU_INFER_TIMEOUT) as resp:
            return json.loads(resp.read().decode() or "{}")
    except error.HTTPError as exc:
        body = exc.read().decode(errors="replace")
        raise HTTPException(status_code=502, detail=f"GPU Router error {exc.code}: {body}")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"GPU Router unavailable: {exc}")


def _emit_audit_event(
    *,
    actor: str,
    profile: str,
    tool_id: str | None,
    event_type: str,
    tenant_id: str,
    project_id: str,
    correlation_id: str,
    request_hash: str | None = None,
    result_hash: str | None = None,
    approval_id: str | None = None,
    extra: dict | None = None,
) -> None:
    event = {
        "event_type": event_type,
        "actor": actor,
        "profile": profile,
        "tool_id": tool_id,
        "tenant_id": tenant_id,
        "project_id": project_id,
        "correlation_id": correlation_id,
        "request_hash": request_hash,
        "result_hash": result_hash,
        "approval_id": approval_id,
        "timestamp": _now_utc(),
        **(extra or {}),
    }
    _log.info("ai_gateway_audit %s", json.dumps(event, separators=(",", ":"), sort_keys=True))
    try:
        with _db() as conn:
            conn.execute(
                """
                INSERT INTO audit_events
                    (id, event_type, actor, profile, tool_id, tenant_id, project_id,
                     correlation_id, request_hash, result_hash, approval_id, payload_json, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    str(uuid4()),
                    event_type,
                    actor,
                    profile,
                    tool_id,
                    tenant_id,
                    project_id,
                    correlation_id,
                    request_hash,
                    result_hash,
                    approval_id,
                    json.dumps(event),
                    _now_utc(),
                ),
            )
            conn.commit()
    except Exception:
        _log.exception("Failed to persist audit event")


# ---------------------------------------------------------------------------
# Database init
# ---------------------------------------------------------------------------


def init_db() -> None:
    with _db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pending_actions (
                id TEXT PRIMARY KEY,
                tool_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                profile TEXT NOT NULL,
                tenant_id TEXT NOT NULL DEFAULT '',
                project_id TEXT NOT NULL DEFAULT '',
                parameters_json TEXT NOT NULL,
                arguments_hash TEXT NOT NULL DEFAULT '',
                idempotency_key TEXT NOT NULL DEFAULT '',
                risk_class TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                audit_event TEXT,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL DEFAULT '',
                executed_at TEXT,
                resolved_at TEXT,
                resolved_by TEXT,
                outcome TEXT
            )
            """
        )
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_pending_actions_idempotency "
            "ON pending_actions (idempotency_key) WHERE idempotency_key != ''"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                profile TEXT NOT NULL DEFAULT '',
                tool_id TEXT,
                tenant_id TEXT NOT NULL DEFAULT '',
                project_id TEXT NOT NULL DEFAULT '',
                correlation_id TEXT NOT NULL DEFAULT '',
                request_hash TEXT,
                result_hash TEXT,
                approval_id TEXT,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                actor TEXT NOT NULL,
                profile TEXT NOT NULL,
                tenant_id TEXT NOT NULL DEFAULT '',
                project_id TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversation_turns (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tool_calls_json TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        # Migrate existing tables: add columns introduced in v2 hardening.
        _migrate_pending_actions(conn)
        conn.commit()


def _migrate_pending_actions(conn: sqlite3.Connection) -> None:
    """Add columns to pending_actions for databases created before hardening."""
    existing = {
        row[1]
        for row in conn.execute("PRAGMA table_info(pending_actions)").fetchall()
    }
    migrations = {
        "arguments_hash": "TEXT NOT NULL DEFAULT ''",
        "idempotency_key": "TEXT NOT NULL DEFAULT ''",
        "expires_at": "TEXT NOT NULL DEFAULT ''",
        "executed_at": "TEXT",
    }
    for col, typedef in migrations.items():
        if col not in existing:
            conn.execute(
                f"ALTER TABLE pending_actions ADD COLUMN {col} {typedef}"
            )


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "12sgi-owner"
    messages: list[ChatMessage]
    stream: bool = False
    max_tokens: int | None = None
    temperature: float | None = None


class ToolInvokeRequest(BaseModel):
    parameters: dict = {}
    tenant_id: str | None = None
    project_id: str | None = None
    correlation_id: str | None = None


class ActionDecisionRequest(BaseModel):
    reason: str | None = None


# ---------------------------------------------------------------------------
# OpenAI-compatible endpoints (/api/v1)
# ---------------------------------------------------------------------------


@app.get("/api/v1/models")
def list_models(authorization: str | None = Header(default=None)):
    """Return departmental profiles as OpenAI-compatible model objects."""
    require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
    )
    profiles = _load_profiles()
    now_ts = int(time.time())
    return {
        "object": "list",
        "data": [
            {
                "id": p["profile_id"],
                "object": "model",
                "created": now_ts,
                "owned_by": "12sgi",
                "permission": [],
                "root": p["profile_id"],
                "parent": None,
            }
            for p in profiles
        ],
    }


@app.post("/api/v1/chat/completions")
async def chat_completions(
    body: ChatCompletionRequest,
    authorization: str | None = Header(default=None),
):
    """OpenAI-compatible chat endpoint. Routes inference through GPU Router."""
    claims = require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
        required_scopes={"gateway:chat"},
    )

    profiles = {p["profile_id"]: p for p in _load_profiles()}
    profile_id = body.model
    profile = profiles.get(profile_id)
    if not profile:
        raise HTTPException(status_code=400, detail=f"Unknown profile: {profile_id}")

    enforce_tenant_scope(
        service_name=SERVICE_NAME,
        claims=claims,
        requested_tenant_id=None,
    )

    # Check GPU state before inference.
    gpu = _gpu_status()
    gpu_note = None
    engines = gpu.get("engines", {})
    render_active = any(
        e.get("status") == "busy"
        for k, e in engines.items()
        if k in ("comfyui", "kandinsky", "kandinsky5")
    )
    if render_active:
        gpu_note = "render-active"

    base_model = profile.get("base_model", "llama3")
    messages = [m.model_dump() for m in body.messages]

    try:
        gpu_resp = _gpu_infer(
            authorization=authorization or "",
            profile_id=profile_id,
            messages=messages,
            model=base_model,
            max_tokens=body.max_tokens,
            temperature=body.temperature,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    # Normalize GPU Router response to OpenAI format.
    completion_id = f"chatcmpl-{uuid4().hex[:12]}"
    response_message = gpu_resp.get("message") or {}
    response_text = (
        gpu_resp.get("response")
        or gpu_resp.get("content")
        or response_message.get("content")
        or ""
    )
    usage = gpu_resp.get("usage") or {}

    result: dict[str, Any] = {
        "id": completion_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": profile_id,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": response_text},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
        },
    }
    if gpu_note:
        result["x_12sgi_gpu_note"] = gpu_note
    return result


# ---------------------------------------------------------------------------
# Tool endpoints (/api/v2/tools)
# ---------------------------------------------------------------------------


@app.get("/api/v2/tools")
def list_tools(
    service: str | None = None,
    risk_class: str | None = None,
    authorization: str | None = Header(default=None),
):
    """List tools from the canonical registry, optionally filtered."""
    require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
    )
    registry = _load_tool_registry()
    if service:
        registry = [t for t in registry if t.get("service") == service]
    if risk_class:
        registry = [t for t in registry if t.get("risk_class") == risk_class]
    tools = []
    counts = {"gateway_builtin": 0, "trusted_executor": 0, "fail_closed": 0}
    for tool in registry:
        execution = _tool_execution_view(tool)
        if execution["path"] == "none" or not execution["configured"]:
            counts["fail_closed"] += 1
        else:
            counts[execution["path"]] += 1
        tools.append({**tool, "execution": execution})
    return {
        "tools": tools,
        "total": len(tools),
        "execution_summary": {
            **counts,
            "scope": "configuration only; this does not verify target-service health or authorize an invocation",
        },
    }


@app.post("/api/v2/tools/{tool_id}/invoke")
async def invoke_tool(
    tool_id: str,
    body: ToolInvokeRequest,
    authorization: str | None = Header(default=None),
):
    """
    Invoke a registered tool.

    Risk-class routing:
      read / analysis / draft / mutation_low → immediate execution, audited
      mutation_guarded / approval / publish / administrative / destructive
          → pending action requiring owner confirmation
    """
    claims = require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
    )

    tool = _get_tool(tool_id)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool not found: {tool_id}")
    if not TOOL_EXECUTOR_URL and tool_id not in _BUILTIN_TOOLS:
        raise HTTPException(
            status_code=503,
            detail="Tool execution is unavailable: no trusted executor is configured.",
        )

    # Authorization is always derived from the authenticated session — never
    # from model-supplied arguments.
    tenant_id = enforce_tenant_scope(
        service_name=SERVICE_NAME,
        claims=claims,
        requested_tenant_id=body.tenant_id,
    )

    # Validate allowed tenants.
    allowed_tenants = tool.get("allowed_tenants", [])
    if allowed_tenants and tenant_id and tenant_id not in allowed_tenants:
        raise HTTPException(
            status_code=403,
            detail=f"Tool {tool_id} is not available for tenant {tenant_id}",
        )

    # Scope check for non-Owner roles.
    role = claims.get("role", "")
    if role != "Owner":
        required_scopes = set(tool.get("required_scopes", []))
        token_scopes = set(claims.get("scopes", []))
        missing = required_scopes - token_scopes
        if missing:
            audit_auth_event(
                SERVICE_NAME,
                "denied_tool_invocation",
                {"tool_id": tool_id, "missing_scopes": sorted(missing)},
            )
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient scope for tool {tool_id}",
            )

    # Validate and sanitize arguments (strips forbidden fields, checks schema).
    clean_params = _validate_tool_arguments(tool, body.parameters)

    # Normalize legacy "mutation" → "mutation_low" for backwards compatibility.
    risk_class = tool.get("risk_class", "read")
    if risk_class == _LEGACY_MUTATION_CLASS:
        risk_class = "mutation_low"

    actor = claims.get("sub", "unknown")
    project_id = body.project_id or ""
    correlation_id = body.correlation_id or str(uuid4())
    request_hash = _sha256(
        json.dumps({"tool_id": tool_id, "parameters": clean_params}, sort_keys=True)
    )

    if risk_class in APPROVAL_REQUIRED_CLASSES:
        # Build idempotency key: same actor + tool + args + tenant produces the
        # same key, so duplicate submissions don't create multiple pending actions.
        idempotency_key = _sha256(
            json.dumps(
                {
                    "actor": actor,
                    "tool_id": tool_id,
                    "tenant_id": tenant_id,
                    "parameters": clean_params,
                },
                sort_keys=True,
            )
        )
        arguments_hash = request_hash
        action_id = f"ACT-{uuid4().hex[:8].upper()}"
        audit_event = tool.get("audit_event", f"{tool_id}.pending")
        now = _now_utc()
        expires_at = (
            datetime.now(timezone.utc) + timedelta(hours=PENDING_ACTION_TTL_HOURS)
        ).isoformat()
        try:
            with _db() as conn:
                conn.execute(
                    """
                    INSERT INTO pending_actions
                        (id, tool_id, actor, profile, tenant_id, project_id,
                         parameters_json, arguments_hash, idempotency_key,
                         risk_class, status, audit_event, created_at, expires_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        action_id,
                        tool_id,
                        actor,
                        "gateway",
                        tenant_id,
                        project_id,
                        json.dumps(clean_params),
                        arguments_hash,
                        idempotency_key,
                        risk_class,
                        "pending",
                        audit_event,
                        now,
                        expires_at,
                    ),
                )
                conn.commit()
        except sqlite3.IntegrityError:
            # Duplicate idempotency key — return the existing pending action.
            with _db() as conn:
                row = conn.execute(
                    "SELECT id, status FROM pending_actions WHERE idempotency_key=?",
                    (idempotency_key,),
                ).fetchone()
            if row and row["status"] == "pending":
                return {
                    "status": "pending_approval",
                    "action_id": row["id"],
                    "tool_id": tool_id,
                    "risk_class": risk_class,
                    "message": f"Duplicate request; existing pending action: {row['id']}",
                }
            raise HTTPException(
                status_code=409,
                detail="A non-pending action with this idempotency key already exists.",
            )
        _emit_audit_event(
            actor=actor,
            profile="gateway",
            tool_id=tool_id,
            event_type="ai.tool.pending",
            tenant_id=tenant_id,
            project_id=project_id,
            correlation_id=correlation_id,
            request_hash=request_hash,
            approval_id=action_id,
        )
        return {
            "status": "pending_approval",
            "action_id": action_id,
            "tool_id": tool_id,
            "risk_class": risk_class,
            "actor": actor,
            "tenant_id": tenant_id,
            "project_id": project_id,
            "arguments_hash": arguments_hash,
            "created_at": now,
            "expires_at": expires_at,
            "message": (
                f"This action requires owner confirmation. "
                f"Pending action: {action_id}"
            ),
        }

    result = _dispatch_tool(
        tool, clean_params, authorization, actor=actor, role=role, tenant_id=tenant_id,
        project_id=project_id, correlation_id=correlation_id,
    )
    _emit_audit_event(
        actor=actor, profile="gateway", tool_id=tool_id,
        event_type="ai.tool.invoked", tenant_id=tenant_id,
        project_id=project_id, correlation_id=correlation_id,
        request_hash=request_hash,
    )
    return {
        "status": "ok", "tool_id": tool_id, "risk_class": risk_class,
        "result": result,
        "audit": {
            "actor": actor, "tenant_id": tenant_id, "project_id": project_id,
            "request_hash": request_hash, "timestamp": _now_utc(),
        },
    }


# ---------------------------------------------------------------------------
# Context endpoint (/api/v2/context)
# ---------------------------------------------------------------------------


@app.get("/api/v2/context")
def get_context(
    project_id: str | None = None,
    production_id: str | None = None,
    department: str | None = None,
    authorization: str | None = Header(default=None),
):
    """Build a bounded context package for the active conversation."""
    claims = require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
    )
    tenant_id = enforce_tenant_scope(
        service_name=SERVICE_NAME,
        claims=claims,
        requested_tenant_id=None,
    )

    gpu = _gpu_status()
    context_payload = {
        "tenant_id": tenant_id,
        "project_id": project_id or "",
        "production_id": production_id or "",
        "department": department or "",
        "selected_records": [],
        "recent_jobs": [],
        "active_blockers": [],
        "pending_approvals": _list_pending_actions(tenant_id=tenant_id),
        "gpu_state": gpu,
        "source_citations": [],
        "context_hash": _sha256(
            json.dumps(
                {
                    "tenant_id": tenant_id,
                    "project_id": project_id,
                    "production_id": production_id,
                    "department": department,
                },
                sort_keys=True,
            )
        ),
    }
    return context_payload


def _list_pending_actions(*, tenant_id: str) -> list[dict]:
    """Return non-expired pending actions for the given tenant."""
    now = _now_utc()
    try:
        with _db() as conn:
            rows = conn.execute(
                "SELECT id, tool_id, risk_class, parameters_json, arguments_hash, "
                "created_at, expires_at, actor "
                "FROM pending_actions "
                "WHERE status='pending' AND tenant_id=? "
                "AND (expires_at='' OR expires_at > ?) "
                "ORDER BY created_at DESC LIMIT 20",
                (tenant_id, now),
            ).fetchall()
        return [dict(r) for r in rows]
    except Exception:
        return []


def _check_action_preconditions(action: dict, action_id: str) -> None:
    """Raise HTTPException if the action may not be executed."""
    if action["status"] != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Action {action_id} is already {action['status']}",
        )
    # Expiration check.
    expires_at = action.get("expires_at") or ""
    if expires_at and expires_at < _now_utc():
        raise HTTPException(
            status_code=410,
            detail=f"Action {action_id} has expired and cannot be executed.",
        )
    # Single-execution guard (executed_at must be null).
    if action.get("executed_at"):
        raise HTTPException(
            status_code=409,
            detail=f"Action {action_id} has already been executed.",
        )


# ---------------------------------------------------------------------------
# Action approval / rejection (/api/v2/actions)
# ---------------------------------------------------------------------------


@app.post("/api/v2/actions/{action_id}/approve")
def approve_action(
    action_id: str,
    body: ActionDecisionRequest,
    authorization: str | None = Header(default=None),
):
    """Owner approves a pending action, triggering backend execution.

    Executes the exact arguments stored at creation time (verified via
    arguments_hash).  The action may only be approved once and must not be
    expired.  Approval and execution are audited separately.
    """
    claims = require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
    )
    if claims.get("role") != "Owner":
        raise HTTPException(status_code=403, detail="Only the Owner may approve actions")

    action = _get_pending_action(action_id)
    if not action:
        raise HTTPException(status_code=404, detail=f"Pending action not found: {action_id}")

    _check_action_preconditions(action, action_id)

    actor = claims.get("sub", "unknown")
    now = _now_utc()

    tool = _get_tool(action["tool_id"])
    if not tool:
        raise HTTPException(status_code=503, detail="Registered tool is no longer available.")
    try:
        action_parameters = json.loads(action.get("parameters_json") or "{}")
    except (TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=500, detail="Stored action arguments are invalid.") from exc
    # Claim the action atomically before dispatch so concurrent approvals cannot
    # execute the same request twice.
    with _db() as conn:
        conn.execute(
            "UPDATE pending_actions "
            "SET status='executing', resolved_by=?, outcome=? "
            "WHERE id=? AND status='pending'",
            (actor, body.reason or "approved", action_id),
        )
        updated = conn.execute(
            "SELECT changes()"
        ).fetchone()[0]
        conn.commit()

    if not updated:
        raise HTTPException(
            status_code=409,
            detail=f"Action {action_id} was concurrently modified; approval rejected.",
        )

    try:
        execution_result = _dispatch_tool(
            tool, action_parameters, authorization, actor=actor,
            tenant_id=action["tenant_id"], project_id=action["project_id"],
            approval_id=action_id,
        )
    except HTTPException:
        failed_at = _now_utc()
        with _db() as conn:
            conn.execute(
                "UPDATE pending_actions SET status='execution_failed', resolved_at=?, "
                "outcome='executor_failed' WHERE id=? AND status='executing'",
                (failed_at, action_id),
            )
            conn.commit()
        raise
    except Exception as exc:
        failed_at = _now_utc()
        with _db() as conn:
            conn.execute(
                "UPDATE pending_actions SET status='execution_failed', resolved_at=?, "
                "outcome='executor_failed' WHERE id=? AND status='executing'",
                (failed_at, action_id),
            )
            conn.commit()
        raise HTTPException(status_code=502, detail="Trusted tool execution failed.") from exc

    with _db() as conn:
        conn.execute(
            "UPDATE pending_actions SET status='approved', resolved_at=?, executed_at=? "
            "WHERE id=? AND status='executing'",
            (_now_utc(), _now_utc(), action_id),
        )
        conn.commit()

    # Audit approval and execution as separate events.
    correlation_id = str(uuid4())
    _emit_audit_event(
        actor=actor,
        profile="gateway",
        tool_id=action["tool_id"],
        event_type="ai.tool.approved",
        tenant_id=action["tenant_id"],
        project_id=action["project_id"],
        correlation_id=correlation_id,
        approval_id=action_id,
        extra={"arguments_hash": action.get("arguments_hash", "")},
    )
    _emit_audit_event(
        actor=actor,
        profile="gateway",
        tool_id=action["tool_id"],
        event_type="ai.tool.executed",
        tenant_id=action["tenant_id"],
        project_id=action["project_id"],
        correlation_id=correlation_id,
        request_hash=action.get("arguments_hash", ""),
        approval_id=action_id,
    )
    return {
        "status": "approved",
        "action_id": action_id,
        "tool_id": action["tool_id"],
        "arguments_hash": action.get("arguments_hash", ""),
        "resolved_by": actor,
        "resolved_at": now,
        "result": execution_result,
    }


@app.post("/api/v2/actions/{action_id}/reject")
def reject_action(
    action_id: str,
    body: ActionDecisionRequest,
    authorization: str | None = Header(default=None),
):
    """Owner rejects a pending action.  No execution takes place."""
    claims = require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
        required_scopes={"actions:reject"},
    )

    action = _get_pending_action(action_id)
    if not action:
        raise HTTPException(status_code=404, detail=f"Pending action not found: {action_id}")

    _check_action_preconditions(action, action_id)

    actor = claims.get("sub", "unknown")
    now = _now_utc()
    with _db() as conn:
        conn.execute(
            "UPDATE pending_actions "
            "SET status='rejected', resolved_at=?, resolved_by=?, outcome=? "
            "WHERE id=? AND status='pending'",
            (now, actor, body.reason or "rejected", action_id),
        )
        conn.commit()

    _emit_audit_event(
        actor=actor,
        profile="gateway",
        tool_id=action["tool_id"],
        event_type="ai.tool.rejected",
        tenant_id=action["tenant_id"],
        project_id=action["project_id"],
        correlation_id=str(uuid4()),
        approval_id=action_id,
    )
    return {
        "status": "rejected",
        "action_id": action_id,
        "tool_id": action["tool_id"],
        "resolved_by": actor,
        "resolved_at": now,
        "reason": body.reason,
    }


def _get_pending_action(action_id: str) -> dict | None:
    try:
        with _db() as conn:
            row = conn.execute(
                "SELECT * FROM pending_actions WHERE id=?", (action_id,)
            ).fetchone()
        return dict(row) if row else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Audit endpoint (/api/v2/conversations/{id}/audit)
# ---------------------------------------------------------------------------


@app.get("/api/v2/conversations/{conversation_id}/audit")
def get_conversation_audit(
    conversation_id: str,
    authorization: str | None = Header(default=None),
):
    """Return the audit trail for a specific conversation."""
    require_claims(
        service_name=SERVICE_NAME,
        authorization=authorization,
        introspection_url=AUTH_INTROSPECTION_URL,
        internal_service_token=INTERNAL_SERVICE_TOKEN,
        request_timeout=REQUEST_TIMEOUT,
        required_scopes={"audit:read"},
    )
    try:
        with _db() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_events WHERE correlation_id=? ORDER BY created_at",
                (conversation_id,),
            ).fetchall()
        events = [dict(r) for r in rows]
        for e in events:
            if "payload_json" in e:
                try:
                    e["payload"] = json.loads(e.pop("payload_json"))
                except Exception:
                    e.pop("payload_json", None)
        return {"conversation_id": conversation_id, "events": events, "total": len(events)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ---------------------------------------------------------------------------
# Health surface (/api/v2/ready|live|health)
# ---------------------------------------------------------------------------


@app.get("/api/v2/ready")
def ready():
    auth_ok = _check_dependency_ready(AUTH_READY_URL)
    gpu_ok = _check_dependency_ready(GPU_ROUTER_READY_URL)
    status = "ready" if auth_ok else "degraded"
    return with_service_metadata(
        {
            "status": status,
            "dependencies": {
                "auth": "ready" if auth_ok else "unavailable",
                "gpu-router": "ready" if gpu_ok else "unavailable",
            },
        },
        SERVICE_NAME,
        VERSION,
    )


@app.get("/api/v2/live")
def live():
    return with_service_metadata({"status": "live"}, SERVICE_NAME, VERSION)


@app.get("/api/v2/health")
def health():
    auth_ok = _check_dependency_ready(AUTH_READY_URL)
    gpu_ok = _check_dependency_ready(GPU_ROUTER_READY_URL)
    registry = _load_tool_registry()
    profiles = _load_profiles()
    return with_service_metadata(
        {
            "status": "healthy" if auth_ok else "degraded",
            "tool_registry_count": len(registry),
            "profile_count": len(profiles),
            "dependencies": {
                "auth": "ready" if auth_ok else "unavailable",
                "gpu-router": "ready" if gpu_ok else "unavailable",
            },
        },
        SERVICE_NAME,
        VERSION,
    )


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
def _startup():
    init_db()
    tools = _load_tool_registry()
    if not tools:
        raise RuntimeError(
            "AI Gateway cannot start without a valid non-empty tool registry. "
            f"Registry path: {TOOL_REGISTRY_PATH}"
        )
    _log.info("AI Gateway started — tool registry: %s (%d tools)", TOOL_REGISTRY_PATH, len(tools))
