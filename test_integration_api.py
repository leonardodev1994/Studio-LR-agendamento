import datetime as dt
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

os.environ["APP_ENV"] = "development"
os.environ["DATABASE_URL"] = ""

import server


class IntegrationApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.original_path = server.DB_PATH
        cls.original_database = server.database
        cls.original_token = server.INTEGRATION_TOKEN
        server.DB_PATH = Path(cls.temp_dir.name) / "integration.sqlite3"
        server.database = server.Database("")
        server.INTEGRATION_TOKEN = "integration-test-secret"
        server.init_db()
        cls.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        conn = server.db()
        try:
            rows = server.execute(
                conn,
                "SELECT id, catalog_key FROM services WHERE active = 1 ORDER BY id",
            ).fetchall()
            cls.services = {row["catalog_key"]: row["id"] for row in rows}
        finally:
            conn.close()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=2)
        server.DB_PATH = cls.original_path
        server.database = cls.original_database
        server.INTEGRATION_TOKEN = cls.original_token
        cls.temp_dir.cleanup()

    @classmethod
    def request(cls, method, path, body=None, token=True, idempotency_key=""):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer integration-test-secret"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        request = urllib.request.Request(
            cls.base + path,
            data=json.dumps(body).encode() if body is not None else None,
            method=method,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            try:
                return error.code, json.loads(error.read())
            finally:
                error.close()

    @staticmethod
    def future_weekday(offset=0):
        candidate = dt.date.today() + dt.timedelta(days=1 + offset)
        while candidate.weekday() >= 6:
            candidate += dt.timedelta(days=1)
        return candidate.isoformat()

    def test_private_routes_require_bearer_token(self):
        status, _ = self.request("GET", "/api/integration/v1/health", token=False)
        self.assertEqual(status, 401)
        status, payload = self.request("GET", "/api/integration/v1/health")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])

    def test_snapshot_accepts_the_full_admin_history_window(self):
        status, payload = self.request(
            "GET",
            "/api/integration/v1/snapshot?from=2000-01-01&to=2100-12-31",
        )
        self.assertEqual(status, 200)
        self.assertIn("appointments", payload)
        self.assertEqual(payload["range"], {"from": "2000-01-01", "to": "2100-12-31"})

    def test_multi_service_create_is_idempotent_and_blocks_overlaps(self):
        date_value = self.future_weekday(0)
        body = {
            "client": {
                "name": "Cliente Integração",
                "phone": "(21) 99900-1000",
                "neighborhood": "Centro",
            },
            "service_ids": [
                self.services["manicure-simples"],
                self.services["pedicure-simples"],
            ],
            "date": date_value,
            "time": "08:00",
            "status": "Agendado",
            "price_cents": 8500,
        }
        status, created = self.request(
            "POST", "/api/integration/v1/appointments", body, idempotency_key="panel-create-1"
        )
        self.assertEqual(status, 201)
        self.assertEqual(created["appointment"]["panel_status"], "Agendado")
        self.assertEqual(len(created["appointment"]["services"]), 2)

        status, replay = self.request(
            "POST", "/api/integration/v1/appointments", body, idempotency_key="panel-create-1"
        )
        self.assertEqual(status, 200)
        self.assertTrue(replay["idempotent_replay"])
        self.assertEqual(replay["appointment"]["id"], created["appointment"]["id"])

        conflicting = {**body, "time": "08:30", "client": {**body["client"], "phone": "21999001001"}}
        status, _ = self.request(
            "POST", "/api/integration/v1/appointments", conflicting, idempotency_key="panel-create-2"
        )
        self.assertEqual(status, 409)

    def test_cancel_preserves_history_and_releases_same_start(self):
        date_value = self.future_weekday(1)
        service_id = self.services["manicure-simples"]
        body = {
            "client_name": "Cliente Cancelamento",
            "client_phone": "21999002000",
            "service_id": service_id,
            "date": date_value,
            "time": "14:00",
        }
        status, created = self.request("POST", "/api/integration/v1/appointments", body)
        self.assertEqual(status, 201)
        appointment_id = created["appointment"]["id"]
        status, canceled = self.request(
            "PATCH", f"/api/integration/v1/appointments/{appointment_id}", {"status": "Cancelado"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(canceled["appointment"]["status"], "Cancelado")

        replacement = {**body, "client_phone": "21999002001"}
        status, second = self.request("POST", "/api/integration/v1/appointments", replacement)
        self.assertEqual(status, 201)
        self.assertNotEqual(second["appointment"]["id"], appointment_id)

        query = urllib.parse.urlencode({"from": date_value, "to": date_value})
        status, snapshot = self.request("GET", f"/api/integration/v1/snapshot?{query}")
        self.assertEqual(status, 200)
        self.assertEqual(len(snapshot["appointments"]), 2)


if __name__ == "__main__":
    unittest.main()
