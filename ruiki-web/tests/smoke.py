"""Run against npm run start; Python Playwright + Chromium required."""
import os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64
URL="http://127.0.0.1:3090"
PNG=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a6a8AAAAASUVORK5CYII=")
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None,headless=True,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1366,"height":768})
    errors=[]; page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(URL);page.get_by_role("heading",name="Hôm nay bạn muốn làm gì?").wait_for()
    page.get_by_role("textbox",name="Nhập yêu cầu").fill("Kiểm tra UI")
    page.get_by_role("button",name="Gửi",exact=True).click();page.get_by_text("Yêu cầu được ghi nhận",exact=False).wait_for()
    page.get_by_role("button",name="Giao diện",exact=True).click();page.get_by_role("heading",name="Appearance Studio").wait_for()
    page.get_by_role("button",name="Sáng",exact=False).first.click();page.wait_for_function("!document.documentElement.classList.contains('dark')")
    page.get_by_role("button",name="Tối",exact=False).first.click();page.wait_for_function("document.documentElement.classList.contains('dark')")
    page.get_by_role("textbox",name="Custom accent hex").fill("#E19C7B")
    page.get_by_role("button",name="Áp dụng màu này").click()
    page.wait_for_function("document.documentElement.style.getPropertyValue('--primary') === '#E19C7B'")
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"test.png";f.write_bytes(PNG)
        page.locator("#bg-upload").set_input_files(str(f))
        page.wait_for_function("document.documentElement.dataset.wallpaper === '1'")
    page.get_by_role("slider",name="Độ mờ kính giao diện").focus()
    page.keyboard.press("End")
    page.wait_for_function("document.documentElement.style.getPropertyValue('--surface-blur-dark') === '32px'")
    page.get_by_role("button",name="Thu gọn thanh bên").click()
    page.wait_for_function("document.documentElement.dataset.sidebarCollapsed === '1'")
    page.reload()
    page.wait_for_function("document.documentElement.dataset.sidebarCollapsed === '1' && document.documentElement.dataset.wallpaper === '1'")
    assert page.evaluate("document.documentElement.style.getPropertyValue('--primary')")=="#E19C7B"
    page.get_by_role("button",name="Thu gọn thanh bên").click()
    page.get_by_role("button",name="Giao diện",exact=True).click()
    page.locator("canvas").wait_for()
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-appearance.png"),full_page=True)
    page.get_by_role("button",name="Phiên mới").click()
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-home.png"),full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.get_by_role("button",name="Mở menu").click();page.get_by_role("button",name="Giao diện",exact=True).click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    print("PASS: chat preview, navigation, light/dark, accent, wallpaper upload/persistence, glass blur, sidebar collapse/persistence, mobile overflow, no page errors")
    browser.close()
