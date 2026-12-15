import importlib
import os
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from services.studio_assets.app import game_api, main, security


class StudioGameApiBoundaryTests(unittest.TestCase):
    def test_every_game_api_route_has_the_shared_owner_dependency(self):
        game_routes = [
            route for route in main.app.routes
            if getattr(route, "path", "").startswith(game_api.router.prefix)
        ]
        self.assertTrue(game_routes)
        for route in game_routes:
            dependencies = [dependency.call for dependency in route.dependant.dependencies]
            self.assertIn(security.require_studio_owner, dependencies, route.path)

    def test_game_api_rejects_anonymous_requests_when_owner_auth_is_enabled(self):
        with mock.patch.object(security, "REQUIRE_AUTH", True):
            response = TestClient(main.app).get("/api/v2/media/game/projects")
        self.assertEqual(response.status_code, 401)

    def test_game_database_defaults_beside_the_shared_studio_assets_database(self):
        assets_db = Path("C:/tmp/studio_assets.db")
        env = os.environ.copy()
        env["STUDIO_ASSETS_DB_PATH"] = str(assets_db)
        env.pop("STUDIO_GAME_DB_PATH", None)
        with mock.patch.dict(os.environ, env, clear=True):
            importlib.reload(game_api)
            self.assertEqual(Path(game_api.GAME_DB_PATH), assets_db.with_name("game.db"))
        importlib.reload(game_api)


if __name__ == "__main__":
    unittest.main()
