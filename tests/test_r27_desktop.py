import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from ruiki.desktop import App, Library, Server, calculate, model_chat

class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(Path(self.tmp.name)/"data")
    def tearDown(self):
        self.app.close()
        self.tmp.cleanup()
    def test_tools(self):
        self.assertEqual(calculate(dict(tool="rpm",a=12,b=3,confirm=True))["value"],240)
        self.assertEqual(calculate(dict(tool="scale",a=8,b=4,confirm=True))["value"],32)
        self.assertEqual(calculate(dict(tool="power",a=12,b=2,confirm=False))["value"],24)
        self.assertEqual(calculate(dict(tool="current",a=12,b=6,confirm=False))["value"],2)
        self.assertEqual(calculate(dict(tool="transfer",a=1,b=100,confirm=False))["value"],80)
        for tool,a,b,c in [("rpm",12,0,True),("rpm",12,3,False),("current",12,0,False),("scale",True,4,True),("shell",1,2,True)]:
            with self.assertRaises(ValueError): calculate(dict(tool=tool,a=a,b=b,confirm=c))
    def test_network(self):
        r=calculate(dict(tool="subnet",a="192.168.1.10/24",b=0,confirm=False))
        self.assertEqual((r["network"],r["broadcast"],r["usable"]),("192.168.1.0","192.168.1.255",254))
        self.assertEqual(calculate(dict(tool="subnet",a="10.0.0.0/31",b=0,confirm=False))["usable"],2)
        self.assertEqual(calculate(dict(tool="subnet",a="10.0.0.1/32",b=0,confirm=False))["usable"],1)
    def test_library_revision(self):
        lib=self.app.lib
        lib.save("device",0,"Thiết bị","ALPHA 01","note")
        self.assertEqual(len(lib.search("ALPHA")),1)
        lib.save("device",1,"Thiết bị","BETA 02","note")
        self.assertEqual(lib.search("ALPHA"),[])
        self.assertEqual(lib.revision("device",1)["body"],"ALPHA 01")
        with self.assertRaisesRegex(ValueError,"STALE"): lib.context("device",1)
        with self.assertRaisesRegex(ValueError,"STALE"): lib.save("device",1,"X","wrong","note")
        lib.save("device",2,"Thiết bị","","note",True)
        self.assertEqual(lib.search("BETA"),[])
        self.assertEqual(len(lib.history("device")),3)
        with self.assertRaises(ValueError): lib.context("device",3)
        other=Library(self.app.data/"library.sqlite3")
        try: self.assertTrue(other.head("device")["deleted"])
        finally: other.close()
    def test_no_model_and_actions(self):
        with self.assertRaisesRegex(ValueError,"MODEL_OFFLINE"): self.app.dispatch("chat",{"text":"Hello","context":None})
        with self.assertRaises(ValueError): self.app.dispatch("shell",{})
        with self.assertRaises(ValueError): self.app.dispatch("open",{"app":"notepad","confirm":False})
    def test_context_explicit_and_not_retained(self):
        self.app.model_port=8080
        self.app.lib.save("a",0,"Title","hidden data","document")
        reply={"text":"done","verified":False,"usage":None,"truncated":False}
        with patch("ruiki.desktop.model_chat",return_value=reply.copy()) as m:
            self.app.dispatch("chat",{"text":"hello","context":None})
            self.assertNotIn("hidden data",str(m.call_args))
            self.app.dispatch("chat",{"text":"read","context":{"id":"a","rev":1}})
            self.assertIn("hidden data",str(m.call_args))
            self.assertNotIn("hidden data",str(self.app.history))
            self.app.lib.save("a",1,"Title","updated","document")
            with self.assertRaisesRegex(ValueError,"STALE"): self.app.dispatch("chat",{"text":"read","context":{"id":"a","rev":1}})
            self.assertEqual(m.call_count,2)
    def test_http_boundary(self):
        # SQLite is owned by this test thread; server uses only status-independent reset here.
        srv=Server(self.app,0)
        t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        try:
            def request(path,headers,body="{}"):
                c=http.client.HTTPConnection("127.0.0.1",srv.server_port,timeout=5)
                try:
                    c.request("POST",path,body,headers)
                    r=c.getresponse(); return r.status,r.read()
                finally:c.close()
            h={"Origin":srv.origin,"X-Ruiki-Token":self.app.token,"Content-Type":"application/json"}
            self.assertEqual(request("/api/reset",h)[0],200)
            self.assertEqual(request("/api/reset",{**h,"Origin":"https://example.invalid"})[0],403)
            self.assertEqual(request("/api/reset",{**h,"Host":"evil.invalid"})[0],403)
            self.assertEqual(request("/api/reset",{**h,"X-Ruiki-Token":"bad"})[0],403)
            self.assertEqual(request("/api/reset",h,'{"x":1,"x":2}')[0],400)
            c=http.client.HTTPConnection("127.0.0.1",srv.server_port,timeout=5)
            try:
                c.request("GET","/"); r=c.getresponse(); self.assertEqual(r.status,200)
                self.assertIn(self.app.token.encode(),r.read())
                self.assertIn("frame-ancestors 'none'",r.getheader("Content-Security-Policy"))
            finally:c.close()
        finally:srv.shutdown();t.join(5);srv.server_close()

if __name__=="__main__": unittest.main()
