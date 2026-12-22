"""Optional real-browser smoke against synthetic loopback servers, not a model test.

From repo root: python -m tests.smoke_mind_r29 (if tests resolves as a namespace)
or python tests/smoke_mind_r29.py. Requires Playwright and Chromium.
"""
import os
from pathlib import Path
import sys
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tests"))

from playwright.sync_api import sync_playwright, expect
from ruiki.companion_r28 import Companion
from ruiki.mind_r29 import CommunicationProfile
from ruiki.mind_web_r29 import MindServer
from test_companion_r28 import Fixture


def main():
    model=Fixture("<img src=x onerror=alert(1)> DEMO")
    client=Companion(model.endpoint("fixture"),profile=CommunicationProfile())
    server=MindServer(client,0)
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None,
                                      headless=True)
            page=browser.new_page(viewport={"width":1366,"height":768})
            errors=[]
            page.on("pageerror",lambda exc:errors.append(str(exc)))
            page.goto(server.origin)
            expect(page.locator("#settings")).to_be_enabled()
            page.select_option("#tone","casual")
            page.select_option("#register","toi-ong")
            page.select_option("#emotion","semi")
            page.locator("#apply").click()
            expect(page.locator("#status")).to_have_text("Control Center sẵn sàng")
            page.fill("#message","Xin chào")
            page.locator("#send").click()
            expect(page.locator(".bubble.assistant")).to_contain_text("<img src=x onerror=alert(1)> DEMO")
            assert page.locator(".bubble.assistant img").count()==0
            expect(page.locator("#meter")).to_contain_text("không thực thi")
            assert "Xưng tôi, gọi người dùng là ông" in model.requests[-1]["messages"][0]["content"]
            expect(page.locator("#mood")).to_have_text("Bình tĩnh")
            screenshot=os.environ.get("MIND_SCREENSHOT")
            if screenshot: page.screenshot(path=screenshot,full_page=True)
            page.reload()
            expect(page.locator("#tone")).to_have_value("casual")
            page.on("dialog",lambda d:d.accept())
            page.locator("#reset").click()
            expect(page.locator("#meter")).to_contain_text("Đã xóa phiên")
            assert client.session.history==[]
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if screenshot: page.screenshot(path=str(Path(screenshot).with_name("mind-mobile.png")),full_page=True)
            assert not errors,errors
            browser.close()
        print("PASS: live settings, visible mock reply, safe text rendering, reset, reload, mobile width, no page errors.")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        model.close()


if __name__=="__main__":
    main()
