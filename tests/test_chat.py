import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

import app
from promo import ai, database
from promo.routes import chat
from promo.schemas import ChatInput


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

    def test_registered_works_are_persistent_and_private(self):
        work = {"title": " 달빛 도서관 ", "synopsis": " 사서가 사라진 책을 찾는다. "}
        self.assertEqual(self.client.get("/api/me/works").status_code, 401)
        self.assertEqual(self.client.post("/api/me/works", json=work).status_code, 401)
        self.login("writer1")
        invalid = self.client.post("/api/me/works", json={**work, "title": " "})
        self.assertEqual(invalid.status_code, 422)
        response = self.client.post("/api/me/works", json=work)
        self.assertEqual(response.status_code, 201)
        saved = response.json()
        self.assertEqual(saved["title"], work["title"].strip())
        self.assertEqual(saved["synopsis"], work["synopsis"].strip())
        self.assertEqual(self.client.get("/api/me/chats").json(), [])
        self.client.post("/api/logout")
        self.login("writer2")
        self.assertEqual(self.client.get("/api/me/works").json(), [])
        self.client.post("/api/logout")
        account = {"username": "writer1", "password": "temporary-test-password"}
        self.assertEqual(self.client.post("/api/login", json=account).status_code, 200)
        self.assertEqual(self.client.get("/api/me/works").json(), [saved])

    def test_page_urls_and_swagger_tags(self):
        for path in ("/", "/works", "/chat", "/history"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn('aria-label="작업실 메뉴"', response.text)

        paths = self.client.get("/openapi.json").json()["paths"]
        self.assertEqual(paths["/api/login"]["post"]["tags"], ["인증"])
        self.assertEqual(paths["/api/me/works"]["get"]["tags"], ["작품"])
        self.assertEqual(paths["/api/chat"]["post"]["tags"], ["채팅"])
        self.assertEqual(paths["/api/me/chats"]["get"]["tags"], ["채팅"])
        self.assertEqual(paths["/api/synopsis/extract"]["post"]["tags"], ["문서 추출"])
        self.assertNotIn("/history", paths)
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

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
        self.assertNotEqual(first.headers["x-request-id"], second.headers["x-request-id"])
        self.assertEqual(self.client.get("/api/me/chats").headers["cache-control"], "no-store")
        self.assertIn(self.question["question"], second.json()["answer"])
        self.assertEqual(self.client.get("/api/me/chats").json(), [first.json(), second.json()])
        self.login("writer2")
        self.assertEqual(self.client.get("/api/me/chats").json(), [])

    def test_upstream_failures_do_not_save_or_stop_service(self):
        self.login("writer1")
        request = httpx.Request("POST", "https://example.test/v1/chat/completions")
        unauthorized = httpx.Response(401, request=request)
        rate_limited = httpx.Response(429, request=request)
        failures = [
            (httpx.ReadTimeout("timeout", request=request), 504, "AI_TIMEOUT"),
            (httpx.HTTPStatusError("rejected", request=request, response=unauthorized), 502, "AI_AUTH_ERROR"),
            (httpx.HTTPStatusError("limited", request=request, response=rate_limited), 429, "AI_RATE_LIMIT"),
        ]
        for error, status, code in failures:
            with self.subTest(code=code), patch.object(chat, "generate", AsyncMock(side_effect=error)):
                with self.assertLogs(chat.LOG, level="WARNING") as captured:
                    result = self.client.post("/api/chat", json=self.question)
                self.assertEqual(result.status_code, status)
                self.assertIn(code, result.json()["detail"])
                self.assertIn("ai_call_failure", captured.output[0])
                self.assertIn(result.headers["x-request-id"], captured.output[0])
                self.assertEqual(self.client.get("/api/me/chats").json(), [])
        with patch.object(database, "save_chat", side_effect=database.sqlite3.OperationalError):
            with self.assertLogs(chat.LOG, level="ERROR") as captured:
                result = self.client.post("/api/chat", json=self.question)
            self.assertEqual(result.status_code, 503)
            self.assertIn(result.headers["x-request-id"], captured.output[0])
            self.assertEqual(self.client.get("/api/me/chats").json(), [])
        self.assertEqual(self.client.post("/api/chat", json=self.question).status_code, 200)


    def test_report_accepts_long_synopsis_and_keeps_draft_context(self):
        self.login("writer1")
        draft = self.client.post("/api/chat", json=self.question)
        self.assertEqual(draft.status_code, 200)

        synopsis = "Another story. " * 500
        report_request = {"channel": "report", "question": synopsis}
        report = self.client.post("/api/chat", json=report_request)
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.json()["channel"], "report")
        self.assertEqual(self.client.get("/api/me/chats").json()[-1], report.json())

        messages = ai.build_messages(ChatInput(**report_request), [draft.json()])
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[1]["content"], synopsis.strip())
        self.assertIn("## 캐릭터 매력", messages[0]["content"])

        long_draft = {**report_request, "channel": "shorts"}
        self.assertEqual(self.client.post("/api/chat", json=long_draft).status_code, 422)
        for _ in range(3):
            self.assertEqual(self.client.post("/api/chat", json=report_request).status_code, 200)
        revised = self.client.post("/api/chat", json={**self.question, "question": "Revise."})
        self.assertEqual(revised.status_code, 200)
        self.assertIn(self.question["question"], revised.json()["answer"])


    def test_synopsis_import_extracts_office_text_without_saving_a_chat(self):
        destination = "/api/synopsis/extract"
        self.assertEqual(self.client.post(destination + "?format=docx", content=b"invalid").status_code, 401)
        self.login("writer1")
        samples = {
            "docx": {"word/document.xml": '<w:document xmlns:w="urn:word"><w:body>'
                     '<w:p><w:r><w:t>달빛</w:t><w:br/><w:t>도서관</w:t></w:r></w:p></w:body></w:document>'},
            "hwpx": {
                "Contents/section10.xml": "<sec><p><t>도서관</t></p></sec>",
                "Contents/section2.xml": "<sec><p><t>달빛</t></p></sec>",
            },
        }
        for kind, entries in samples.items():
            with self.subTest(kind=kind):
                buffer = BytesIO()
                with ZipFile(buffer, "w") as archive:
                    for filename, xml in entries.items():
                        archive.writestr(filename, xml)
                result = self.client.post(destination + "?format=" + kind, content=buffer.getvalue())
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json(), {"text": "달빛\n도서관", "truncated": False})
        self.assertEqual(self.client.post(destination + "?format=hwp", content=b"invalid").status_code, 422)
        self.assertEqual(self.client.get("/api/me/chats").json(), [])
