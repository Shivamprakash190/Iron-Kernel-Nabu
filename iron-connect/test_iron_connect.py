"""Network-level tests; use an isolated loopback server and temporary files."""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import quote
from unittest.mock import patch

from iron_connect import LinkServer, State, local_peer, safe_name

class LinkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = State(self.temp.name)
        self.server = LinkServer(("127.0.0.1", 0), self.state)
        self.port = self.server.server_port
        self.origin = f"http://127.0.0.1:{self.port}"
        self.runner = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.runner.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.runner.join()
        self.temp.cleanup()

    def request(self, method, path, body=None, cookie=None, origin=True, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        hdr = {}
        if origin: hdr["Origin"] = self.origin
        if cookie: hdr["Cookie"] = cookie
        if isinstance(body, dict):
            body = json.dumps(body)
            hdr["Content-Type"] = "application/json"
        if headers: hdr.update(headers)
        try:
            conn.request(method, path, body=body, headers=hdr)
            response = conn.getresponse()
            data = response.read()
            return response.status, dict(response.getheaders()), data
        finally:
            conn.close()

    def pair(self, device="Tablet"):
        status, headers, data = self.request("POST", "/api/pair", {"code": self.state.code, "device": device})
        self.assertEqual(status, 200, data)
        self.assertIn("HttpOnly", headers["Set-Cookie"])
        self.assertIn("SameSite=Strict", headers["Set-Cookie"])
        return headers["Set-Cookie"].split(";",1)[0]

    def test_pair_share_roundtrip(self):
        pc = self.pair("PC")
        tablet = self.pair("Pad 5")
        status, _, _ = self.request("POST", "/api/note", {"text":"Notes ✨"}, pc)
        self.assertEqual(status, 200)
        status, _, raw = self.request("GET", "/api/state", cookie=tablet)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["note"]["text"], "Notes ✨")
        self.assertEqual(len(json.loads(raw)["devices"]), 2)
        payload = bytes(range(256)) * 5000
        status, _, raw = self.request("POST", "/api/upload", payload, tablet,
                                      headers={"Content-Type":"application/octet-stream","X-File-Name":quote("class notes.pdf")})
        self.assertEqual(status, 201, raw)
        file_id = json.loads(raw)["id"]
        status, headers, raw = self.request("GET", "/api/file/" + file_id, cookie=pc)
        self.assertEqual(status, 200)
        self.assertEqual(payload, raw)
        self.assertIn("class%20notes.pdf",headers["Content-Disposition"])
        self.assertEqual(self.request("POST", "/api/delete", {"id":file_id}, pc)[0], 200)
        self.assertEqual(self.request("GET", "/api/file/" + file_id, cookie=tablet)[0], 404)
        self.assertEqual(list(Path(self.temp.name).iterdir()), [])

    def test_auth_and_wrong_origin(self):
        self.assertEqual(self.request("GET", "/api/state")[0], 401)
        self.assertEqual(self.request("POST","/api/note",{"text":"test"})[0],401)
        self.assertEqual(self.request("POST","/api/pair",{"code":"wrong","device":"test"})[0],403)
        pc = self.pair()
        self.assertEqual(self.request("POST","/api/note",{"text":"test"},pc,origin=False)[0],403)
        self.assertEqual(self.request("POST","/api/note",{"text":"test"},pc,headers={"Origin":"http://evil.example"})[0],403)
        self.assertEqual(self.request("GET","/api/state",cookie=pc,headers={"Host":"evil.example"})[0],403)
        self.assertEqual(self.request("GET","/api/file/../../secret",cookie=pc)[0],404)
        self.assertEqual(self.request("POST","/api/logout",{},pc)[0],200)
        self.assertEqual(self.request("GET","/api/state",cookie=pc)[0],401)

    def test_rate_limit(self):
        for _ in range(8):
            self.assertEqual(self.request("POST","/api/pair",{"code":"wrong","device":"test"})[0],403)
        self.assertEqual(self.request("POST","/api/pair",{"code":self.state.code,"device":"test"})[0],429)

    def test_storage_limits(self):
        pc = self.pair()
        with patch("iron_connect.MAX_FILE", 8), patch("iron_connect.MAX_TOTAL", 12):
            hdr = {"Content-Type":"application/octet-stream","X-File-Name":"test"}
            self.assertEqual(self.request("POST","/api/upload",b"123456789",pc,headers=hdr)[0],413)
            self.assertEqual(self.request("POST","/api/upload",b"12345678",pc,headers=hdr)[0],201)
            self.assertEqual(self.request("POST","/api/upload",b"12345",pc,headers=hdr)[0],507)

    def test_asset_and_sanitization(self):
        status, headers, raw = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Iron Connect", raw)
        self.assertEqual(headers["X-Frame-Options"],"DENY")
        self.assertEqual(safe_name("..%2F..%2F%3Cfoo%3E.pdf"),"foo.pdf")
        self.assertTrue(local_peer("192.168.1.2"))
        self.assertTrue(local_peer("127.0.0.1"))
        self.assertFalse(local_peer("8.8.8.8"))
        self.assertFalse(local_peer("not-an-ip"))

if __name__ == "__main__": unittest.main(verbosity=2)
