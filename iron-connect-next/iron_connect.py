"""Iron Connect Link beta — small, local-only PC host."""
from __future__ import annotations
import argparse
import hmac
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import tempfile
import threading
import time
import webbrowser
import hashlib
import datetime
import desktop
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

VERSION = "0.3.0-beta1"
MAX_FILE = 32 * 1024**3
MAX_TOTAL = 64 * 1024**3
MAX_FILES = 100
MAX_TEXT = 64 * 1024
MAX_CLIENTS = 12
SESSION_HOURS = 12
LAN_NETWORKS = tuple(ipaddress.ip_network(n) for n in
                     ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))
HTML = Path(__file__).with_name("dashboard.html").read_bytes()


def local_peer(address):
    try:
        ip = ipaddress.ip_address(address)
        return ip.is_loopback or any(ip in network for network in LAN_NETWORKS)
    except ValueError:
        return False


def interfaces():
    result = set()
    try:
        result.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    try:
        # This only selects the system route; no UDP payload is sent.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            result.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ip for ip in result if local_peer(ip) and not ip.startswith("127."))


def safe_name(raw):
    name = unquote(raw, errors="replace").replace("\\", "/").split("/")[-1]
    name = "".join(c for c in name if c.isprintable() and c not in '<>:"|?*')
    name = name.strip(". ")[:180]
    return name or "unnamed-file"


class State:
    def __init__(self, directory, tls=False, addresses=()):
        self.directory = Path(directory)
        self.tls = tls
        self.addresses = list(addresses)
        self.code = secrets.token_hex(8).upper()
        self.local_code = secrets.token_hex(8).upper()
        self.native_port = None
        self.pin = None
        self.sessions = {}
        self.attempts = {}
        self.files = {}
        self.reserved = 0
        self.pending = 0
        self.note = {"text": "", "device": "", "updated": 0}
        self.lock = threading.RLock()

    def prune(self):
        now = time.time()
        self.sessions = {k: v for k, v in self.sessions.items()
                         if now - v["seen"] < SESSION_HOURS * 3600}
        self.attempts = {k: v for k, v in self.attempts.items() if now - v[0] < 60}


class LinkServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 16

    def __init__(self, address, state, tls=None, context=None):
        self.state = state
        self.tls = state.tls if tls is None else tls
        self.context = context
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(address, Handler)

    def verify_request(self, request, address):
        return local_peer(address[0])

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            if self.context:
                request.settimeout(10)
                try:
                    request = self.context.wrap_socket(request, server_side=True)
                except (OSError, ssl.SSLError):
                    self.shutdown_request(request)
                    return
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    server_version = "IronConnect/0.2"
    sys_version = ""

    def setup(self):
        self.request.settimeout(30)
        super().setup()

    def log_message(self, format, *args):
        # Never log tokens, URLs, file names, clipboard or client details.
        pass

    @property
    def state(self):
        return self.server.state

    def reply(self, status=200, data=None, *, body=None, mime=None, headers=()):
        if body is None:
            body = json.dumps(data if data is not None else {}, ensure_ascii=True).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime or "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.common_headers()
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def common_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'unsafe-inline' 'self'; "
                         "style-src 'unsafe-inline' 'self'; object-src 'none'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.send_header("Connection", "close")

    def fail(self, status, message):
        self.reply(status, {"error": message})

    def trusted_host(self):
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1:
            return False
        try:
            parsed = urlsplit("http://" + hosts[0])
            local = self.connection.getsockname()[0]
            port = self.server.server_port
            return (not parsed.username and not parsed.password and not parsed.path and
                    not parsed.query and not parsed.fragment and
                    (parsed.port or (443 if self.server.tls else 80)) == port and
                    (parsed.hostname == local or
                     (parsed.hostname == "localhost" and ipaddress.ip_address(local).is_loopback)))
        except (ValueError, OSError):
            return False

    def guard(self, mutation=False):
        if not self.trusted_host():
            self.fail(403, "Local address required.")
            return False
        if mutation:
            scheme = "https" if self.server.tls else "http"
            if self.headers.get("Origin") != scheme + "://" + self.headers["Host"]:
                self.fail(403, "Cross-site request rejected.")
                return False
            if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
                self.fail(403, "Cross-site request rejected.")
                return False
        return True

    def body_length(self, limit):
        if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
            self.fail(411, "A single content length is required.")
            return None
        value = self.headers.get("Content-Length", "")
        if not re.fullmatch(r"[0-9]{1,12}", value):
            self.fail(400, "Invalid content length.")
            return None
        length = int(value)
        if length > limit:
            self.fail(413, "Item is too large.")
            return None
        return length

    def json_body(self, limit):
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.fail(415, "JSON required.")
            return None
        size = self.body_length(limit)
        if size is None:
            return None
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("truncated")
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError("object expected")
            return result
        except (ValueError, UnicodeError, OSError):
            self.fail(400, "Invalid request body.")
            return None

    def session(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
            token = cookie["iron_session"].value
        except (KeyError, ValueError, CookieError):
            return None, None
        with self.state.lock:
            self.state.prune()
            session = self.state.sessions.get(token)
            if not session or session.get("tls") != self.server.tls:
                return None, None
            session["seen"] = time.time()
            return token, dict(session)

    def pair(self):
        with self.state.lock:
            self.state.prune()
            addr = self.client_address[0]
            since, count = self.state.attempts.get(addr, (time.time(), 0))
            if count >= 8:
                return self.fail(429, "Too many attempts. Wait one minute.")
            if len(self.state.attempts) >= 256 and addr not in self.state.attempts:
                return self.fail(429, "Pairing temporarily limited.")
            self.state.attempts[addr] = (since, count + 1)
        data = self.json_body(2048)
        if data is None:
            return
        code = data.get("code")
        device = data.get("device")
        if not isinstance(code, str) or not isinstance(device, str):
            return self.fail(400, "Code and device name required.")
        code = code.replace("-", "").replace(" ", "").upper()
        expected = self.state.local_code if self.state.native_port and not self.server.tls else self.state.code
        if not code.isascii() or not hmac.compare_digest(code, expected):
            return self.fail(403, "Incorrect pairing code.")
        device = "".join(c for c in device if c.isprintable()).strip()[:48] or "Device"
        with self.state.lock:
            self.state.prune()
            previous, _ = self.session()
            if previous:
                del self.state.sessions[previous]
            if len(self.state.sessions) >= MAX_CLIENTS:
                return self.fail(429, "Too many paired devices. Disconnect one first.")
            token = secrets.token_urlsafe(32)
            self.state.sessions[token] = {"name": device, "seen": time.time(), "tls": self.server.tls, "battery": None}
        secure = "; Secure" if self.server.tls else ""
        self.reply(data={"paired": True}, headers=[
            ("Set-Cookie", "iron_session=" + token + "; Path=/; HttpOnly; SameSite=Strict" + secure)])

    def local_admin(self):
        return not self.server.tls and ipaddress.ip_address(self.client_address[0]).is_loopback

    def do_GET(self):
        if not self.guard():
            return
        path = urlsplit(self.path).path
        if path == "/":
            return self.reply(body=HTML, mime="text/html; charset=utf-8")
        token, session = self.session()
        if not session:
            return self.fail(401, "Pair this device first.")
        if path == "/api/state":
            with self.state.lock:
                now = time.time()
                data = {"version": VERSION, "device": session["name"],
                        "devices": [{"name": v["name"], "active": now-v["seen"] < 20, "battery": v.get("battery")}
                                    for v in self.state.sessions.values()],
                        "files": list(self.state.files.values()), "note": self.state.note,
                        "limit": MAX_FILE, "totalLimit": MAX_TOTAL,
                        "used": sum(f["size"] for f in self.state.files.values()),
                        "tls": self.server.tls}
                if self.local_admin():
                    scheme = "https" if self.server.tls else "http"
                    data["pairing"] = {"code": self.state.code, "pin": self.state.pin, "nativePort": self.state.native_port,
                                       "urls": [f"https://{ip}:{self.state.native_port}" for ip in self.state.addresses] if self.state.native_port else []}
            return self.reply(data=data)
        if path.startswith("/api/file/"):
            file_id = path.removeprefix("/api/file/")
            with self.state.lock:
                item = self.state.files.get(file_id)
                if not item:
                    return self.fail(404, "File no longer available.")
                try:
                    stream = (self.state.directory/file_id).open("rb")
                except OSError:
                    return self.fail(404, "File unavailable.")
            with stream:
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(item["size"]))
                self.send_header("Content-Disposition",
                                 "attachment; filename=\"download.bin\"; filename*=UTF-8''" + quote(item["name"], safe=""))
                self.common_headers()
                self.end_headers()
                shutil.copyfileobj(stream, self.wfile, 256*1024)
            return
        self.fail(404, "Not found.")

    def do_POST(self):
        if not self.guard(mutation=True):
            return
        path = urlsplit(self.path).path
        if path == "/api/pair":
            return self.pair()
        token, session = self.session()
        if not session:
            return self.fail(401, "Pair this device first.")
        if path == "/api/desktop":
            if not self.local_admin():
                return self.fail(403, "Desktop actions are PC-only.")
            data = self.json_body(4096)
            if data is None: return
            try: return self.reply(data=desktop.action(data))
            except (ValueError, OSError, RuntimeError, desktop.subprocess.SubprocessError) as exc:
                return self.fail(400, str(exc)[:300])
        if path == "/api/battery":
            data = self.json_body(256)
            if data is None: return
            value = data.get("percent")
            if type(value) is not int or not 0 <= value <= 100: return self.fail(400, "Invalid battery value.")
            with self.state.lock:
                if token in self.state.sessions: self.state.sessions[token]["battery"] = value
            return self.reply(data={"ok": True})
        if path == "/api/logout":
            with self.state.lock:
                self.state.sessions.pop(token, None)
            return self.reply(data={"ok": True}, headers=[
                ("Set-Cookie", "iron_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0" +
                 ("; Secure" if self.server.tls else ""))])
        if path == "/api/note":
            data = self.json_body(MAX_TEXT * 6 + 1024)
            if data is None:
                return
            value = data.get("text")
            try:
                valid = isinstance(value, str) and len(value.encode("utf-8")) <= MAX_TEXT
            except UnicodeError:
                valid = False
            if not valid:
                return self.fail(400, "Text must be no more than 64 KiB.")
            with self.state.lock:
                self.state.note = {"text": value, "device": session["name"], "updated": time.time()}
            return self.reply(data={"ok": True})
        if path == "/api/upload":
            return self.upload(session)
        if path == "/api/delete":
            data = self.json_body(512)
            if data is None:
                return
            file_id = data.get("id")
            if not isinstance(file_id, str):
                return self.fail(400, "Invalid file ID.")
            with self.state.lock:
                if file_id not in self.state.files:
                    return self.fail(404, "File no longer available.")
                try:
                    (self.state.directory/file_id).unlink(missing_ok=True)
                except OSError:
                    return self.fail(409, "File is busy. Try again later.")
                del self.state.files[file_id]
            return self.reply(data={"ok": True})
        self.fail(404, "Not found.")

    def upload(self, session):
        if self.headers.get("Content-Type", "").strip() != "application/octet-stream":
            return self.fail(415, "Binary upload required.")
        size = self.body_length(MAX_FILE)
        if size is None:
            return
        name = safe_name(self.headers.get("X-File-Name", "unnamed-file"))
        with self.state.lock:
            used = sum(f["size"] for f in self.state.files.values())
            if (size + used + self.state.reserved > MAX_TOTAL or
                len(self.state.files) + self.state.pending >= MAX_FILES or
                shutil.disk_usage(self.state.directory).free < size + self.state.reserved + 512*1024**2):
                return self.fail(507, "Session storage is full. Delete some files.")
            self.state.reserved += size
            self.state.pending += 1
        file_id = secrets.token_hex(16)
        target = self.state.directory / file_id
        done = False
        try:
            remaining = size
            deadline = time.monotonic() + 24*3600
            digest = hashlib.sha256()
            with target.open("xb") as stream:
                while remaining:
                    if time.monotonic() > deadline:
                        raise TimeoutError("Upload timed out")
                    chunk = self.rfile.read(min(256*1024, remaining))
                    if not chunk:
                        raise OSError("Incomplete upload")
                    stream.write(chunk)
                    digest.update(chunk)
                    remaining -= len(chunk)
            with self.state.lock:
                self.state.files[file_id] = {"id": file_id, "name": name, "size": size,
                                             "device": session["name"], "updated": time.time(), "sha256": digest.hexdigest()}
                done = True
        except OSError:
            pass
        finally:
            with self.state.lock:
                self.state.reserved -= size
                self.state.pending -= 1
                if not done:
                    try:
                        target.unlink(missing_ok=True)
                    except OSError:
                        pass
        if not done:
            return self.fail(400, "Upload interrupted or unable to save.")
        self.reply(201, {"ok": True, "id": file_id, "sha256": digest.hexdigest()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--native-port", type=int, default=8766)
    parser.add_argument("--storage-dir", help="Directory for session files; choose a drive with enough free space")
    parser.add_argument("--cert", help="Optional TLS certificate (PEM)")
    parser.add_argument("--key", help="TLS private key (PEM)")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if bool(args.cert) != bool(args.key):
        parser.error("--cert and --key must be provided together")
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be 1024–65535")
    if not 1024 <= args.native_port <= 65535 or args.native_port == args.port:
        parser.error("Native port must be different, 1024–65535")
    addresses = interfaces()
    with tempfile.TemporaryDirectory(prefix="iron-connect-", dir=args.storage_dir, ignore_cleanup_errors=True) as directory:
        state = State(directory, False, addresses)
        state.native_port = args.native_port
        try:
            cert, key = (args.cert,args.key) if args.cert else generate_certificate(directory)
            context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version=ssl.TLSVersion.TLSv1_2
            context.load_cert_chain(cert,key)
            der=ssl.PEM_cert_to_DER_cert(Path(cert).read_text())
            state.pin=hashlib.sha256(der).hexdigest().upper()
            with LinkServer(("127.0.0.1",args.port),state,tls=False) as server, LinkServer(("0.0.0.0",args.native_port),state,tls=True,context=context) as native:
                worker=threading.Thread(target=native.serve_forever,daemon=True)
                worker.start()
                pc_url=f"http://127.0.0.1:{args.port}"
                print(f"IRON CONNECT | {VERSION}\nPC: {pc_url}")
                print("Android APK: "+(", ".join(f"{ip}:{args.native_port}" for ip in addresses) or "Find PC private IPv4 address with ipconfig."))
                print("Pairing code: "+state.code)
                print("Certificate fingerprint: "+state.pin)
                print("Keep this window open. Ctrl+C stops the bridge.",flush=True)
                if not args.no_browser: webbrowser.open(pc_url+"/#"+state.local_code)
                try: server.serve_forever(poll_interval=.5)
                except KeyboardInterrupt: pass
                finally:
                    native.shutdown()
                    worker.join(timeout=3)
        except (OSError,ValueError,ImportError) as exc:
            print(f"Could not start Iron Connect: {exc}",flush=True)
            if os.name=="nt" and not args.no_browser: input("Press Enter to close.")
            return 1
    return 0

def generate_certificate(directory):
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    private=ec.generate_private_key(ec.SECP256R1())
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"Iron Connect local session")])
    now=datetime.datetime.now(datetime.timezone.utc)
    certificate=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
        .public_key(private.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now-datetime.timedelta(minutes=5))
        .not_valid_after(now+datetime.timedelta(days=2)).sign(private,hashes.SHA256()))
    cert=Path(directory)/"link-cert.pem";key=Path(directory)/"link-key.pem"
    cert.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key.write_bytes(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    return cert,key


if __name__ == "__main__":
    raise SystemExit(main())
