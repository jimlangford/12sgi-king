import json
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.v2._test_helpers import load_module  # noqa: E402


class TestAiGatewaySingleModel(unittest.TestCase):
    def test_chat_profiles_route_to_unified_local_model(self):
        module = load_module(
            ROOT / "services" / "ai_gateway" / "app" / "main.py",
            f"ai_gateway_single_model_{time.time_ns()}",
            env_overrides={"LOCAL_LLM_MODEL": "king-quad-os-unified"},
        )
        module.require_claims = lambda **kwargs: {
            "sub": "owner-test", "role": "Owner", "tenant_id": "tenant-test",
            "scopes": ["gateway:chat"],
        }
        module.enforce_tenant_scope = lambda **kwargs: "tenant-test"
        module._gpu_status = lambda: {"engines": {}}
        called_models = []
        called_inference = {}

        def fake_infer(**kwargs):
            called_models.append(kwargs["model"])
            called_inference.update(kwargs)
            return {"message": {"content": "Local model route confirmed."}}

        module._gpu_infer = fake_infer
        with TestClient(module.app) as client:
            response = client.post(
                "/api/v1/chat/completions",
                json={
                    "model": "12sgi-owner",
                    "messages": [{"role": "user", "content": "test"}],
                    "max_tokens": 80,
                    "temperature": 0.15,
                },
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(called_models, ["king-quad-os-unified"])
        self.assertEqual(called_inference["max_tokens"], 80)
        self.assertEqual(called_inference["temperature"], 0.15)
        self.assertEqual(
            response.json()["choices"][0]["message"]["content"],
            "Local model route confirmed.",
        )

    def test_gpu_router_payload_matches_prompt_contract_and_preserves_chat_messages(self):
        module = load_module(
            ROOT / "services" / "ai_gateway" / "app" / "main.py",
            f"ai_gateway_payload_{time.time_ns()}",
        )

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b'{"response":"ok"}'

        with patch.object(module.request, "urlopen", return_value=FakeResponse()) as mocked:
            module._gpu_infer(
                authorization="Bearer test-token",
                profile_id="12sgi-owner",
                model="king-quad-os-unified",
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=96,
                temperature=0.2,
            )

        sent = json.loads(mocked.call_args.args[0].data.decode())
        self.assertEqual(sent["prompt"], "USER:\nHello")
        self.assertEqual(sent["messages"], [{"role": "user", "content": "Hello"}])
        self.assertEqual(sent["options"], {"num_predict": 96, "temperature": 0.2})


if __name__ == "__main__":
    unittest.main()
