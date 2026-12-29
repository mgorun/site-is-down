"""Ruleaza cu: python3 -m unittest discover teste"""
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import verifica


class Server(BaseHTTPRequestHandler):
    """Joaca rolul site-ului (/) si al GitHub (/repos/...)."""
    status = 200
    issues = []
    comentarii = []

    def raspunde(self, cod, date=None):
        self.send_response(cod)
        self.end_headers()
        if date is not None:
            self.wfile.write(json.dumps(date).encode())

    def corp(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def do_GET(self):
        if self.path.startswith("/repos/"):
            self.raspunde(200, [i for i in Server.issues if i["state"] == "open"])
        elif self.path == "/muta":
            self.send_response(301)
            self.send_header("Location", "/")
            self.end_headers()
        else:
            self.raspunde(Server.status)

    def do_POST(self):
        date = self.corp()
        if self.path.endswith("/comments"):
            Server.comentarii.append((self.path, date["body"]))
            self.raspunde(201, {})
        else:
            issue = dict(date, number=len(Server.issues) + 1, state="open",
                         user={"login": verifica.ROBOT})
            Server.issues.append(issue)
            self.raspunde(201, issue)

    def do_PATCH(self):
        Server.issues[int(self.path.split("/")[-1]) - 1].update(self.corp())
        self.raspunde(200, {})

    def log_message(self, *a):
        pass


class TestVerifica(unittest.TestCase):
    def setUp(self):
        Server.status, Server.issues, Server.comentarii = 200, [], []
        self.server = HTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        for p in (
            mock.patch.object(verifica, "PAUZA", 0),
            mock.patch.object(verifica, "citeste_site_uri", lambda: [self.url]),
            mock.patch.dict(os.environ, {"GITHUB_API_URL": self.url, "GITHUB_TOKEN": "x",
                                         "GITHUB_REPOSITORY": "ana/site-is-down"}),
        ):
            p.start()
            self.addCleanup(p.stop)

    def test_statusuri(self):
        for status in (200, 403, 404, 500, 503):
            Server.status = status
            self.assertEqual(verifica.cere_status(self.url), (status == 200, f"status {status}"))

    def test_redirectionare(self):
        self.assertTrue(verifica.cere_status(self.url + "/muta")[0])

    def test_server_oprit(self):
        self.assertFalse(verifica.cere_status("http://127.0.0.1:1")[0])

    def test_un_issue_la_cadere_inchis_la_revenire(self):
        for status in (200, 503, 503, 503, 200, 200):
            Server.status = status
            verifica.ruleaza()
        self.assertEqual(len(Server.issues), 1)
        self.assertEqual(Server.issues[0]["state"], "closed")
        self.assertEqual(Server.issues[0]["assignees"], ["ana"])
        self.assertIn("status 503", Server.issues[0]["body"])
        self.assertIn("@ana", Server.issues[0]["body"])
        self.assertEqual(len(Server.comentarii), 1)
        self.assertIn("merge din nou", Server.comentarii[0][1])

    def test_ignora_issue_deschis_de_altcineva(self):
        Server.issues.append({"title": verifica.titlu(self.url), "number": 1, "state": "open",
                              "user": {"login": "strain"}})
        verifica.ruleaza()
        self.assertEqual(Server.issues[0]["state"], "open")

    def test_mesaj_de_proba(self):
        verifica.test()
        self.assertTrue(Server.issues[0]["title"].startswith("[TEST]"))
        self.assertEqual(Server.issues[0]["state"], "closed")


if __name__ == "__main__":
    unittest.main()
