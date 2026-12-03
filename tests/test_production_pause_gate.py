from pathlib import Path

import yaml

from tools.ops.production_pause_gate import STUDIO_RELATIVE_CONFIG, production_paused


def test_pause_flag_blocks_deployment_and_missing_studio_config_fails_closed(tmp_path):
    config = tmp_path / STUDIO_RELATIVE_CONFIG
    config.mkdir(parents=True)

    assert not production_paused(tmp_path)
    (config / "production_pause.flag").write_text("owner pause", encoding="utf-8")
    assert production_paused(tmp_path)
    assert production_paused(tmp_path / "missing-home")


def test_private_deploy_job_requires_pause_gate_output():
    workflow = Path(".github/workflows/deploy-v2-king-server.yml").read_text(
        encoding="utf-8"
    )
    jobs = yaml.safe_load(workflow)["jobs"]

    assert jobs["owner-production-pause"]["outputs"]["paused"] == (
        "${{ steps.pause.outputs.paused }}"
    )
    deploy = jobs["deploy-v2-private"]
    assert deploy["needs"] == "owner-production-pause"
    assert deploy["if"] == "needs.owner-production-pause.outputs.paused != 'true'"
