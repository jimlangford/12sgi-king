"""Runtime integration checks for the Local AI execution path (PR #434).

Runs on the king-server self-hosted runner against the private king-bridge on
localhost. Sends only harmless requests and writes evidence to a JSON file.
Exit code is non-zero if any check fails or is skipped.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BASE = os.environ.get("KING_BRIDGE_URL", "http://127.0.0.1:8109")
API = f"{BASE}/api/v2"
OWNER_BEARER = os.environ.get("OWNER_TEST_BEARER", "")
ALLOW_POLL = os.environ.get("ALLOW_POLL", "false").lower() == "true"
EVIDENCE = Path(os.environ.get("EVIDENCE_PATH", "runtime-integration-evidence.json"))


def _service_token() -> str:
    token = os.environ.get("INTERNAL_SERVICE_TOKEN", "")
    env_file = os.environ.get("V2_ENV_FILE", "")
    if not token and env_file and Path(env_file).exists():
        for line in Path(env_file).read_text(encoding="utf-8").splitlines():
            if line.startswith("INTERNAL_SERVICE_TOKEN="):
                token = line.split("=", 1)[1].strip().strip("\"'")
    return token


TOKEN = _service_token()


def call(method, url, headers=None, body=None, timeout=180):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode()
            return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def as_json(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return {}


results = []


def record(num, name, status, detail=""):
    results.append({"test": num, "name": name, "status": status, "detail": detail})
    print(f"[{status}] {num}. {name} {detail}")


def check(num, name, fn):
    try:
        status, detail = fn()
    except Exception as exc:  # noqa: BLE001 - report every failure as evidence
        status, detail = "FAIL", f"{type(exc).__name__}: {exc}"
    record(num, name, status, detail)


svc = {"X-Service-Token": TOKEN}
owner = {"Authorization": f"Bearer {OWNER_BEARER}"}
state = {}


def t1():
    if not OWNER_BEARER:
        return "SKIP", "OWNER_TEST_BEARER not provided"
    code, _ = call("GET", f"{BASE}/owner_jobs.html")
    code2, _ = call("GET", f"{API}/owner/jobs?limit=1", owner)
    ok = code == 200 and code2 == 200
    return ("PASS" if ok else "FAIL"), f"page={code} owner_jobs={code2}"


def t2_t5():
    code, raw = call("POST", f"{API}/bridge/job", svc, {
        "lane": "engineering", "action": "chat",
        "event": "PR434 runtime integration probe",
        "payload": {"prompt": "Reply with the single word: ok", "probe": True}})
    body = as_json(raw)
    state["job_id"] = body.get("job_id")
    state["model"] = body.get("model")
    ok = code == 200 and body.get("grounded") is True
    return ("PASS" if ok else "FAIL"), f"http={code} model={body.get('model')} grounded={body.get('grounded')} job_id={body.get('job_id')}"


def t3_t4():
    if not ALLOW_POLL:
        return "SKIP", "allow_poll=false (poll drains real pending engineering jobs)"
    from services.v2_workboard import emit_workboard_job, read_workboard_log

    cid = f"pr434-probe-{uuid.uuid4()}"
    state["cid"] = cid
    emit_workboard_job(source="pr434-runtime-test", action="chat", event="PR434 probe",
                       payload={"prompt": "Reply with the single word: ok", "probe": True},
                       lane="engineering", correlation_id=cid)
    entries = [e for e in read_workboard_log()
               if (e.get("job") or {}).get("correlation_id") == cid]
    if not entries:
        return "FAIL", f"correlation_id {cid} not in workboard log"
    code, raw = call("POST", f"{API}/bridge/poll", svc, timeout=600)
    body = as_json(raw)
    cid_job = entries[0]["job"].get("id")
    ran = [r for r in body.get("results", []) if cid_job in json.dumps(r)]
    state["probe_job_id"] = cid_job
    return ("PASS" if code == 200 and ran else "FAIL"), f"http={code} cid={cid} job={cid_job} processed={bool(ran)}"


def t6():
    jid = state.get("job_id")
    if not jid:
        return "FAIL", "no job_id from test 2"
    code, raw = call("GET", f"{API}/bridge/jobs?limit=100")
    found = any(j.get("job_id") == jid for j in as_json(raw).get("jobs", []))
    return ("PASS" if code == 200 and found else "FAIL"), f"persisted={found}"


def t7():
    probe = {"lane": "engineering", "action": "chat", "payload": {}}
    c1, _ = call("POST", f"{API}/bridge/job", None, probe)
    c2, _ = call("GET", f"{API}/owner/jobs", None)
    ok = c1 == 401 and c2 in (401, 403)
    return ("PASS" if ok else "FAIL"), f"no_token_job={c1} no_bearer_owner={c2}"


def t8():
    probe = {"lane": "engineering", "action": "chat", "payload": {}}
    c1, _ = call("POST", f"{API}/bridge/job", {"X-Service-Token": "wrong-" + uuid.uuid4().hex}, probe)
    c2, _ = call("GET", f"{API}/owner/jobs", {"Authorization": "Bearer not-a-real-token"})
    ok = c1 == 403 and c2 in (401, 403)
    return ("PASS" if ok else "FAIL"), f"bad_token_job={c1} bad_bearer_owner={c2}"


def gate(lane):
    def run():
        if not ALLOW_POLL:
            return "SKIP", "allow_poll=false"
        from services.v2_workboard import emit_workboard_job

        cid = f"pr434-gate-{lane}-{uuid.uuid4()}"
        emit_workboard_job(source="pr434-runtime-test", action="gate-probe",
                           event=f"PR434 {lane} gate probe", payload={"probe": True},
                           lane=lane, correlation_id=cid)
        code, raw = call("POST", f"{API}/bridge/poll", svc, timeout=600)
        body = as_json(raw)
        held = any(lane == n.get("lane") and "gate-probe" == n.get("action")
                   for n in body.get("needs_owner", []))
        processed = "gate-probe" in json.dumps(body.get("results", []))
        ok = code == 200 and held and not processed
        return ("PASS" if ok else "FAIL"), f"http={code} held_for_owner={held} auto_processed={processed}"
    return run


check(1, "Authenticated owner access and dashboard load", t1)
check(2, "Harmless local AI request + 5. result retrieval", t2_t5)
check(3, "Workboard job with correlation ID + 4. Ollama execution", t3_t4)
check(6, "Persisted execution evidence", t6)
check(7, "Unauthorized request, no credentials", t7)
check(8, "Unauthorized request, invalid credentials", t8)
check(9, "Creative approval gate", gate("creative"))
check(10, "Publication approval gate", gate("output"))

EVIDENCE.write_text(json.dumps({"ts": time.time(), "state": state, "results": results}, indent=2))
failed = [r for r in results if r["status"] != "PASS"]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
