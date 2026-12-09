import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

import app
from promo import database
from promo.routes import chat


class ChatTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(database, "DB", Path(directory) / "test.sqlite3"))
        self.enterContext(patch.dict(os.environ, {"AI_MODE": "demo", "COOKIE_SECURE": "false"}))
        self.client = self.enterContext(TestClient(app.app))
        self.question = {"channel": "shorts", "question": "Write a teaser."}

    def login(self, username):
        account = {"username": username, "password": "temporary-test-password"}
        self.assertEqual(self.client.post("/api/register", json=account).status_code, 201)
        self.assertEqual(self.client.post("/api/login", json=account).status_code, 200)

    def test_protected_routes(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.post("/api/chat", json=self.question).status_code, 401)
        self.assertEqual(self.client.get("/api/me/chats").status_code, 401)
        self.login("writer1")
        self.assertEqual(self.client.get("/api/me").json()["username"], "writer1")
        self.assertEqual(self.client.post("/api/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/me/chats").status_code, 401)

    def test_context_and_user_history(self):
        self.login("writer1")
        invalid = {**self.question, "question": "   "}
        self.assertEqual(self.client.post("/api/chat", json=invalid).status_code, 422)
        first = self.client.post("/api/chat", json=self.question)
        second = self.client.post("/api/chat", json={**self.question, "question": "Revise."})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertIn(self.question["question"], second.json()["answer"])
        self.assertEqual(self.client.get("/api/me/chats").json(), [first.json(), second.json()])
        self.login("writer2")
        self.assertEqual(self.client.get("/api/me/chats").json(), [])

    def test_upstream_failures_do_not_save_or_stop_service(self):
        self.login("writer1")
        request = httpx.Request("POST", "https://example.test/v1/chat/completions")
        unauthorized = httpx.Response(401, request=request)
        failures = [
            (httpx.ReadTimeout("timeout", request=request), 504, "AI_TIMEOUT"),
            (httpx.HTTPStatusError("rejected", request=request, response=unauthorized), 502, "AI_ERROR"),
        ]
        for error, status, code in failures:
            with self.subTest(code=code), patch.object(chat, "generate", AsyncMock(side_effect=error)):
                with self.assertLogs(chat.LOG, level="WARNING") as captured:
                    result = self.client.post("/api/chat", json=self.question)
                self.assertEqual(result.status_code, status)
                self.assertIn(code, result.json()["detail"])
                self.assertIn("ai_call_failure", captured.output[0])
                self.assertEqual(self.client.get("/api/me/chats").json(), [])
        self.assertEqual(self.client.post("/api/chat", json=self.question).status_code, 200)
