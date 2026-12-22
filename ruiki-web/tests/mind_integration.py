"""Browser integration against running Next.js 3090 + synthetic Mind/model.

Run from ruiki-web with Next.js already started, Playwright and Chromium
installed. Launches only temporary loopback Mind 3091 and fixture model.
"""
import json
import os
from pathlib import Path
import sys
from threading import Thread
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tests"))
from playwright.sync_api import sync_playwright,expect
from ruiki.companion_r28 import Companion
from ruiki.mind_r29 import CommunicationProfile
from ruiki.mind_web_r29 import MindServer
from test_companion_r28 import Fixture

URL="http://127.0.0.1:3090"

def main():
    # Worker runs python -m ruiki.chat in the repository root, just as the owner starts Mind.
    os.chdir(ROOT)
    model=Fixture("Chào ông! MOCK")
    client=Companion(model.endpoint("fixture"),profile=CommunicationProfile(),
                     wall_clock=lambda:datetime(2026,12,22,18,30,tzinfo=timezone.utc))
    server=MindServer(client,3091)
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        def proxy(action,payload,origin=URL):
            req=Request(URL+"/api/mind",data=json.dumps({"action":action,"payload":payload}).encode(),
                        headers={"Origin":origin,"Content-Type":"application/json"})
            try:
                with urlopen(req,timeout=40) as response:return response.status,json.load(response)
            except HTTPError as e:return e.code,json.load(e)
        assert proxy("state",{},origin="http://untrusted.example")[0]==403
        assert proxy("action",{"command":"run"})[0]==400
        status,state=proxy("state",{})
        assert status==200 and state["profile"]["tone"]=="adaptive"
        assert "token" not in state
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,executable_path=os.environ.get("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1366,"height":768})
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(URL+"/?utm_source=chatgpt.com")
            expect(page.get_by_role("heading",name="Hôm nay bạn muốn làm gì?")).to_be_visible()
            expect(page.locator("aside").get_by_text("Mind đã kết nối")).to_be_visible()
            page.get_by_role("button",name="Cài đặt",exact=True).click()
            page.get_by_label("Xưng hô",exact=True).select_option("toi-ong")
            page.get_by_label("Cá tính",exact=True).select_option("casual")
            page.get_by_role("button",name="Áp dụng cấu hình").click()
            expect(page.get_by_text("Đã áp dụng.",exact=True)).to_be_visible()
            page.get_by_role("button",name="Giao diện & Glass").click()
            expect(page.get_by_role("heading",name="Chủ đề",exact=True)).to_be_visible()
            page.get_by_role("button",name="Trò chuyện",exact=True).click()
            def send(text,answer):
                page.get_by_role("textbox",name="Nhập yêu cầu").fill(text)
                page.get_by_role("button",name="Gửi",exact=True).click()
                expect(page.get_by_test_id("chat-message-assistant").last).to_contain_text(answer,timeout=25000)
                expect(page.get_by_role("button",name="Gửi",exact=True)).to_be_disabled()
            send("Tên mã là R29_A","Chào ông! MOCK")
            assert "Xưng tôi, gọi người dùng là ông" in model.requests[-1]["messages"][0]["content"]
            assert model.requests[-1]["chat_template_kwargs"]=={"enable_thinking":False}
            screenshot=os.getenv("R29_SCREENSHOT")
            if screenshot:page.screenshot(path=screenshot,full_page=True)
            send("nay ngày mấy","22/12/2026")
            assert len(model.requests)==1
            page.get_by_role("button",name="Phiên mới").click()
            send("Chào phiên mới R29_B","Chào ông! MOCK")
            assert "R29_A" not in json.dumps(model.requests[-1],ensure_ascii=False)
            page.get_by_role("combobox",name="Chế độ trò chuyện").select_option("agent")
            send("thử agent","không thực thi tác vụ")
            assert len(model.requests)==2
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if screenshot:page.screenshot(path=str(Path(screenshot).with_name("r29-mobile.png")),full_page=True)
            assert not errors,errors
            browser.close()
        print("PASS: real Next proxy, old workspace/layout, live profile, mock model output, clock, session isolation, agent blocked, mobile, origin checks")
    finally:
        server.shutdown();server.server_close();thread.join();model.close()

if __name__=="__main__":main()
