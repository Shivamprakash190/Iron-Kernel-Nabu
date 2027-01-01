import hashlib,http.client,json,ssl,tempfile,threading,unittest,os
from pathlib import Path
from unittest.mock import patch
import desktop
from iron_connect import State, LinkServer, generate_certificate, MAX_FILE, MAX_TOTAL

class NextTests(unittest.TestCase):
    def test_command_isolated_display(self):
        flags=desktop.command("scrcpy.exe","USB123","com.whatsapp")
        self.assertIn("--new-display=1600x900/240",flags)
        self.assertIn("--start-app=com.whatsapp",flags)
        self.assertIn("--no-audio",flags)
        self.assertNotIn("--no-vd-destroy-content",flags)
        with self.assertRaises(ValueError):desktop.command("scrcpy.exe","USB123","com.foo; calc")
        with self.assertRaises(ValueError):desktop.private_address("8.8.8.8:5555")
        self.assertEqual(desktop.private_address("192.168.0.8:34567"),"192.168.0.8:34567")
        self.assertGreaterEqual(MAX_FILE,32*1024**3)
        self.assertGreaterEqual(MAX_TOTAL,64*1024**3)

    def test_secure_pairing_and_large_stream(self):
        with tempfile.TemporaryDirectory() as d:
            state=State(d)
            state.native_port=8766
            cert,key=generate_certificate(d)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
            # Use the actual cert as a trust anchor for this test and assert fingerprint.
            pin=hashlib.sha256(ssl.PEM_cert_to_DER_cert(Path(cert).read_text())).hexdigest()
            clientctx=ssl.create_default_context(cafile=str(cert));clientctx.check_hostname=False
            server=LinkServer(("127.0.0.1",0),state,tls=True,context=ctx)
            worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            port=server.server_port;origin=f"https://127.0.0.1:{port}"
            def conn():return http.client.HTTPSConnection("127.0.0.1",port,context=clientctx,timeout=30)
            try:
                c=conn();c.connect();self.assertEqual(hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest(),pin)
                c.request("POST","/api/pair",json.dumps({"code":state.code,"device":"Pad 5"}),{"Origin":origin,"Content-Type":"application/json"})
                r=c.getresponse();self.assertEqual(r.status,200);cookie=r.getheader("Set-Cookie").split(";",1)[0];self.assertIn("Secure",r.getheader("Set-Cookie"));r.read();c.close()
                c=conn();c.request("POST","/api/desktop","{}",{"Origin":origin,"Content-Type":"application/json","Cookie":cookie});r=c.getresponse();self.assertEqual(r.status,403);r.read();c.close()
                count=int(os.environ.get("IRON_TEST_MIB","260"));chunk=bytes(range(256))*4096;size=count*len(chunk);digest=hashlib.sha256()
                c=conn();c.putrequest("POST","/api/upload");c.putheader("Content-Length",str(size));c.putheader("Origin",origin);c.putheader("Cookie",cookie);c.putheader("Content-Type","application/octet-stream");c.putheader("X-File-Name","large.bin");c.endheaders()
                for _ in range(count):c.send(chunk);digest.update(chunk)
                r=c.getresponse();self.assertEqual(r.status,201);payload=json.loads(r.read());c.close();self.assertEqual(payload["sha256"],digest.hexdigest())
                c=conn();c.request("GET","/api/file/"+payload["id"],headers={"Cookie":cookie});r=c.getresponse();self.assertEqual(r.status,200)
                received=hashlib.sha256();total=0
                while True:
                    buf=r.read(1024*1024)
                    if not buf:break
                    total+=len(buf);received.update(buf)
                c.close();self.assertEqual(total,size);self.assertEqual(received.hexdigest(),digest.hexdigest())
            finally:server.shutdown();server.server_close();worker.join()
