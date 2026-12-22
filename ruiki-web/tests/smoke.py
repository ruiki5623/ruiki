"""Run against npm run start; Python Playwright + Chromium required."""
import os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
import struct, zlib
URL="http://127.0.0.1:3090"
# A synthetic 2x2 quadrant image enables crop checks without user files.
def chunk(typ, data):
    return struct.pack(">I", len(data)) + typ + data + struct.pack(">I", zlib.crc32(typ + data))
w,h=600,400
rows=[]
for y in range(h):
    left,right=((105,53,126),(37,111,156)) if y<h//2 else ((21,112,86),(180,103,64))
    rows.append(b"\x00"+bytes(left)*(w//2)+bytes(right)*(w//2))
PNG=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b"")
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None,headless=True,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1366,"height":768})
    errors=[]; page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(URL);page.get_by_role("heading",name="Hôm nay bạn muốn làm gì?").wait_for()
    # Runtime no longer has a separate workspace destination or duplicate panel.
    assert page.locator("aside").get_by_role("button",name="Runtime",exact=True).count()==0
    assert page.locator("aside").get_by_role("button",name="Phiên dịch",exact=True).count()==0
    page.get_by_role("button",name="Mở Runtime trong cài đặt chung").click()
    page.get_by_test_id("runtime-settings").wait_for()
    assert page.get_by_test_id("runtime-settings").get_by_text("Core offline",exact=True).is_visible()
    assert page.get_by_test_id("settings-navigation").get_by_role("button",name="Chung",exact=True).get_attribute("aria-current")=="page"
    page.get_by_role("button",name="Trò chuyện",exact=True).click()
    # Agent is now a composer mode, not a separate sidebar page.
    assert page.locator("aside").get_by_role("button",name="Agent",exact=True).count()==0
    mode=page.get_by_role("combobox",name="Chế độ trò chuyện")
    assert mode.input_value()=="chat"
    mode.select_option("agent")
    page.get_by_role("heading",name="Bạn muốn thực hiện tác vụ gì?").wait_for()
    assert page.get_by_role("button",name="Micro — chưa kết nối").is_disabled()
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button",name="Đính kèm tệp preview").click()
    chooser.value.set_files([{"name":"demo.txt","mimeType":"text/plain","buffer":b"synthetic attachment"}])
    page.get_by_text("demo.txt",exact=True).wait_for()
    page.get_by_role("button",name="Bỏ tệp demo.txt").click()
    assert page.get_by_text("demo.txt",exact=True).count()==0
    page.locator('input[aria-label="Chọn tệp preview"]').set_input_files([{"name":"check.txt","mimeType":"text/plain","buffer":b"synthetic attachment"}])
    page.get_by_role("textbox",name="Nhập yêu cầu").fill("Agent test")
    page.get_by_role("button",name="Gửi",exact=True).click()
    page.get_by_text("Ruiki · Agent · UI demo",exact=True).wait_for()
    assert page.get_by_test_id("chat-message-user").last.get_by_text("check.txt",exact=True).is_visible()
    mode.select_option("chat")
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-composer.png"),full_page=True)
    page.get_by_role("textbox",name="Nhập yêu cầu").fill("Kiểm tra UI")
    page.get_by_role("button",name="Gửi",exact=True).click();page.get_by_text("Chưa kết nối Mind ở 3091.",exact=False).last.wait_for()
    page.get_by_role("button",name="Cài đặt",exact=True).click();page.get_by_role("button",name="Giao diện & Glass",exact=True).click();page.get_by_role("heading",name="Chủ đề",exact=True).wait_for()
    nav=page.get_by_test_id("settings-navigation")
    assert nav.evaluate("(e)=>getComputedStyle(e).flexDirection")=="column"
    # Lab.IoT layout: transparent, unframed navigation, full-width content.
    assert nav.evaluate("(e)=>getComputedStyle(e).backgroundColor")=="rgba(0, 0, 0, 0)"
    assert nav.evaluate("(e)=>getComputedStyle(e).borderTopWidth")=="0px"
    assert nav.get_by_role("button",name="Giao diện & Glass").get_attribute("aria-current")=="page"
    page.set_viewport_size({"width":1920,"height":1080})
    page.wait_for_function("document.querySelector('[data-testid=settings-content]').getBoundingClientRect().right > innerWidth-40")
    assert abs(nav.bounding_box()["width"]-208)<2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-wide-settings.png"))
    page.set_viewport_size({"width":1366,"height":768})

    assert nav.bounding_box()["x"] < page.get_by_test_id("settings-content").bounding_box()["x"]
    # Scroll the document, not a fake inner panel. Both header and settings nav
    # must remain positioned in the viewport while long content moves.
    page.evaluate("window.scrollTo(0, 1000)")
    page.wait_for_function("window.scrollY >= 900")
    page.wait_for_function("""()=>{const n=document.querySelector('[data-testid=settings-navigation]').getBoundingClientRect();const h=document.querySelector('.iot-topbar').getBoundingClientRect();return h.top>=-1 && h.top<=1 && n.top>=h.bottom && n.top<=100 && n.bottom<=innerHeight}""")
    before=nav.bounding_box()["y"]
    page.evaluate("window.scrollTo(0, 1500)")
    page.wait_for_function("window.scrollY >= 1400")
    assert abs(nav.bounding_box()["y"]-before)<2
    assert nav.get_by_role("button",name="Chat",exact=True).is_visible()
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-sticky-settings.png"))
    nav.get_by_role("button",name="Chat",exact=True).click()
    page.get_by_test_id("chat-style-preview").wait_for()
    assert page.evaluate("window.scrollY")<10
    nav.get_by_role("button",name="Giao diện & Glass",exact=True).click()
    page.get_by_role("heading",name="Chủ đề",exact=True).wait_for()

    assert page.get_by_role("button",name="Bảng màu & độ đục",exact=True).count()==0
    page.get_by_role("heading",name="Glass & độ đục").wait_for()
    # Red must win over legacy purple, including hover, glow and generated tokens.
    page.get_by_role("button",name="Tím",exact=True).click()
    page.wait_for_function("document.documentElement.style.getPropertyValue('--primary') === '#7C3AED'")
    page.get_by_role("button",name="Đỏ",exact=True).click()
    page.wait_for_function("document.documentElement.style.getPropertyValue('--primary') === '#EF4444'")
    def assert_accent(expected):
        page.wait_for_function("(color)=>getComputedStyle(document.documentElement).getPropertyValue('--primary').trim()===color",arg=expected)
        aliases=page.evaluate("""()=>{const s=getComputedStyle(document.documentElement);return ['--primary','--ring','--sidebar-primary','--sidebar-ring','--glow-blue','--glow-purple','--color-primary-500','--color-accent-500'].map(k=>s.getPropertyValue(k).trim().toUpperCase())}""")
        assert aliases==[expected]*len(aliases),aliases
        # Computed ghost hover uses the new accent tint, not the old purple constant.
        assert page.evaluate("""()=>{const e=document.createElement('div'); e.style.color='var(--accent)'; document.body.append(e); const color=getComputedStyle(e).color; const c=document.createElement('canvas').getContext('2d'); c.fillStyle=color; c.fillRect(0,0,1,1); const [r,g,b]=c.getImageData(0,0,1,1).data;e.remove();return r>b && r>g}""")
    assert_accent("#EF4444")
    page.get_by_role("slider",name="Độ đục thanh bên").press("Home")
    page.wait_for_function("getComputedStyle(document.documentElement).getPropertyValue('--opacity-sidebar').trim()==='0'")
    assert_accent("#EF4444")
    page.get_by_role("slider",name="Độ đục thanh bên").press("End")
    page.get_by_role("button",name="Sáng",exact=False).first.click();page.wait_for_function("!document.documentElement.classList.contains('dark')");assert_accent("#DC2626")
    page.get_by_role("button",name="Tối",exact=False).first.click();page.wait_for_function("document.documentElement.classList.contains('dark')");assert_accent("#EF4444")
    page.get_by_role("textbox",name="Custom accent hex").fill("#E19C7B")
    page.get_by_role("button",name="Áp dụng màu này").click()
    page.wait_for_function("document.documentElement.style.getPropertyValue('--primary') === '#E19C7B'")
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"test.png";f.write_bytes(PNG)
        page.locator("#bg-upload").set_input_files(str(f))
        page.wait_for_function("document.documentElement.dataset.wallpaper === '1'")
    # Translation is nested in Appearance, with saved preferences and a mock result.
    page.get_by_role("button",name="Đến cài đặt phiên dịch").click()
    preview=page.get_by_test_id("translation-preview")
    preview.wait_for()
    assert page.get_by_test_id("translation-wallpaper").evaluate("(e)=>getComputedStyle(e).backgroundImage.includes('data:image/')")
    t_switch=page.get_by_role("switch",name="Bật hoặc tắt phiên dịch preview")
    assert t_switch.get_attribute("aria-checked")=="false"
    t_switch.click()
    page.get_by_test_id("translation-result").get_by_text("Chào mừng đến với Ruiki.",exact=True).wait_for()
    page.get_by_role("button",name="Vùng màn hình",exact=False).click()
    assert page.get_by_test_id("translation-source").evaluate("(e)=>getComputedStyle(e).outlineStyle")=="dashed"
    page.get_by_role("combobox",name="Ngôn ngữ nguồn").select_option("ja")
    page.get_by_role("combobox",name="Ngôn ngữ đích").select_option("ko")
    page.get_by_test_id("translation-result").get_by_text("Ruiki에 오신 것을 환영합니다.",exact=True).wait_for()
    page.get_by_role("checkbox",name="Ưu tiên gói 한국어").check()
    opacity=page.get_by_role("slider",name="Độ đục khung dịch")
    opacity.press("End");opacity.press("PageDown")
    assert opacity.get_attribute("aria-valuenow")=="90"
    if os.environ.get("RUIKI_SCREENSHOTS"): page.locator("#translation-settings").screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-translation.png"))
    page.get_by_role("button",name="Nhập văn bản",exact=False).click()
    page.get_by_role("textbox",name="Văn bản cần dịch").fill("Test")
    page.get_by_role("button",name="Dịch",exact=True).click()
    page.get_by_text("Chưa thể dịch: Ruiki Core chưa kết nối.",exact=True).wait_for()
    t_switch.click()
    assert page.get_by_test_id("translation-result").count()==0
    assert page.get_by_role("button",name="Dịch",exact=True).is_disabled()
    # Replacement translates the mock slot itself, with no duplicate bubble.
    page.get_by_role("button",name="Thay thế văn bản",exact=False).click()
    original=page.get_by_test_id("translation-original")
    original.wait_for()
    assert original.inner_text()=="Ruikiへようこそ。"
    original_pos=original.bounding_box()
    t_switch.click()
    replacement=page.get_by_test_id("translation-replacement")
    replacement.wait_for()
    assert replacement.inner_text()=="Ruiki에 오신 것을 환영합니다."
    assert page.get_by_test_id("translation-result").count()==0
    assert original.count()==0
    assert abs(replacement.bounding_box()["x"]-original_pos["x"])<2
    assert abs(replacement.bounding_box()["y"]-original_pos["y"])<2
    if os.environ.get("RUIKI_SCREENSHOTS"): page.locator("#translation-settings").screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-translation-replacement.png"))
    t_switch.click()
    original.wait_for()
    assert original.inner_text()=="Ruikiへようこそ。"

    page.get_by_role("slider",name="Độ mờ kính giao diện").focus()
    page.keyboard.press("End")
    page.wait_for_function("document.documentElement.style.getPropertyValue('--surface-blur-dark') === '32px'")
    page.get_by_role("button",name="Thu gọn thanh bên").click()
    page.wait_for_function("document.documentElement.dataset.sidebarCollapsed === '1'")
    page.reload()
    page.wait_for_function("document.documentElement.dataset.sidebarCollapsed === '1' && document.documentElement.dataset.wallpaper === '1'")
    assert page.evaluate("document.documentElement.style.getPropertyValue('--primary')")=="#E19C7B"
    page.get_by_role("button",name="Thu gọn thanh bên").click()
    page.get_by_role("button",name="Cài đặt",exact=True).click();page.get_by_role("button",name="Giao diện & Glass",exact=True).click()
    # Retained across reload: preferences don't imply a downloaded pack.
    assert page.get_by_role("switch",name="Bật hoặc tắt phiên dịch preview").get_attribute("aria-checked")=="false"
    assert page.get_by_role("button",name="Thay thế văn bản",exact=False).get_attribute("aria-pressed")=="true"
    assert page.get_by_role("combobox",name="Ngôn ngữ nguồn").input_value()=="ja"
    assert page.get_by_role("combobox",name="Ngôn ngữ đích").input_value()=="ko"
    assert page.get_by_role("checkbox",name="Ưu tiên gói 한국어").is_checked()
    assert page.get_by_role("slider",name="Độ đục khung dịch").get_attribute("aria-valuenow")=="90"
    page.locator("canvas").wait_for()
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-appearance.png"),full_page=True)
    # Chat settings are nested and have three independent actual surfaces.
    page.get_by_role("button",name="Chat",exact=True).click()
    page.get_by_role("textbox",name="HEX Tin nhắn Ruiki").fill("#112233")
    page.get_by_role("textbox",name="HEX Tin nhắn của bạn").fill("#AA1122")
    page.get_by_role("textbox",name="HEX Khung nhập chat").fill("#224466")
    assistant_slider=page.get_by_role("slider",name="Độ đục Tin nhắn Ruiki")
    assistant_slider.press("Home")
    assert page.get_by_test_id("preview-assistant").evaluate("(e)=>getComputedStyle(e).opacity")=="1"
    assistant_slider.press("End")
    for _ in range(4): assistant_slider.press("PageDown")
    page.get_by_role("slider",name="Độ đục Tin nhắn của bạn").press("End")
    page.get_by_role("slider",name="Độ đục Khung nhập chat").press("Home")
    previews={kind:page.get_by_test_id("preview-"+kind).evaluate("(e)=>getComputedStyle(e).backgroundColor") for kind in ("assistant","user","composer")}
    assert len(set(previews.values()))==3,previews
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-chat-settings.png"),full_page=True)
    page.get_by_role("button",name="Trò chuyện",exact=True).click()
    page.get_by_role("textbox",name="Nhập yêu cầu").fill("Kiểm tra màu chat");page.get_by_role("button",name="Gửi",exact=True).click()
    for kind in ("assistant","user"):
        assert page.get_by_test_id("chat-message-"+kind).last.evaluate("(e)=>getComputedStyle(e).backgroundColor")==previews[kind]
    assert page.get_by_test_id("chat-composer").evaluate("(e)=>getComputedStyle(e).backgroundColor")==previews["composer"]
    # Overlay uses full track, clipped wallpaper and a dedicated ON/OFF switch.
    page.get_by_role("button",name="Cài đặt",exact=True).click();page.get_by_role("button",name="Overlay",exact=True).click()
    page.get_by_test_id("overlay-bubble").wait_for()
    wallpaper=page.get_by_test_id("overlay-wallpaper")
    assert wallpaper.evaluate("(e)=>getComputedStyle(e).backgroundImage.includes('data:image/')")
    box=page.get_by_test_id("overlay-preview").bounding_box()
    wall=wallpaper.bounding_box()
    assert wall["width"]>box["width"] and abs(wall["x"]+wall["width"]-(box["x"]+box["width"]))<3
    track=page.locator('[data-slot="slider-track"]').bounding_box()
    assert track["width"]>=box["width"]*.96,(track,box)
    overlay_switch=page.get_by_role("switch",name="Bật hoặc tắt overlay preview")
    overlay_switch.click();assert page.get_by_test_id("overlay-bubble").count()==0
    page.get_by_role("slider",name="Độ đục overlay").press("Home")
    page.get_by_role("slider",name="Độ đục overlay").press("End")
    page.get_by_role("slider",name="Độ đục overlay").press("PageDown")
    page.reload()
    page.get_by_role("button",name="Cài đặt",exact=True).click();page.get_by_role("button",name="Overlay",exact=True).click()
    assert page.get_by_role("switch",name="Bật hoặc tắt overlay preview").get_attribute("aria-checked")=="false"
    assert page.get_by_role("slider",name="Độ đục overlay").get_attribute("aria-valuenow")=="90"
    page.get_by_role("switch",name="Bật hoặc tắt overlay preview").click()
    page.get_by_test_id("overlay-bubble").wait_for()
    assert page.get_by_test_id("overlay-bubble").evaluate("(e)=>getComputedStyle(e).opacity")=="1"
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-overlay-settings.png"),full_page=True)
    page.get_by_role("button",name="Giao diện & Glass",exact=True).click();page.get_by_role("button",name="Chat",exact=True).click()
    for kind in ("assistant","user","composer"):
        assert page.get_by_test_id("preview-"+kind).evaluate("(e)=>getComputedStyle(e).backgroundColor")==previews[kind]
    page.get_by_role("button",name="Phiên mới").click()
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-home.png"),full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.get_by_role("button",name="Mở menu").click();page.get_by_role("button",name="Cài đặt",exact=True).click()
    page.get_by_role("button",name="Giao diện & Glass",exact=True).click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-settings-mobile.png"),full_page=True)
    page.get_by_role("button",name="Chat",exact=True).click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button",name="Overlay",exact=True).click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-overlay-mobile.png"),full_page=True)
    page.get_by_role("button",name="Mở menu").click()
    page.get_by_role("button",name="Trò chuyện",exact=True).click()
    page.get_by_role("combobox",name="Chế độ trò chuyện").select_option("agent")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if os.environ.get("RUIKI_SCREENSHOTS"): page.screenshot(path=str(Path(os.environ["RUIKI_SCREENSHOTS"])/"ruiki-composer-mobile.png"),full_page=True)
    # Seed genuine v0.4.2 keys with a purple palette and explicit red accent.
    legacy=browser.new_page(viewport={"width":1366,"height":768})
    legacy.add_init_script("""if(!sessionStorage.getItem('seeded')) {
      localStorage.setItem('ruiki-ui-theme-config',JSON.stringify({palette:'purple',mode:'dark',opacity:{sidebar:.51,header:.72,modal:.83,card:.64}}));
      localStorage.setItem('ruiki-ui-accent','#D92335');localStorage.setItem('ruiki-ui-mode','dark');
      sessionStorage.setItem('seeded','1');}""")
    legacy.goto(URL)
    legacy.wait_for_function("document.documentElement.style.getPropertyValue('--primary') === '#D92335'")
    legacy.get_by_role("button",name="Cài đặt",exact=True).click()
    legacy.get_by_role("button",name="Giao diện & Glass",exact=True).click()
    assert legacy.get_by_role("textbox",name="Custom accent hex").input_value()=="#D92335"
    assert legacy.get_by_role("slider",name="Độ đục thanh bên").get_attribute("aria-valuenow")=="51"
    assert legacy.get_by_role("slider",name="Độ đục thẻ").get_attribute("aria-valuenow")=="64"
    assert legacy.get_by_role("switch",name="Bật hoặc tắt phiên dịch preview").get_attribute("aria-checked")=="false"
    legacy.get_by_role("button",name="Chat",exact=True).click()
    assert legacy.get_by_role("textbox",name="HEX Tin nhắn của bạn").input_value()=="#D92335"
    legacy.reload()
    legacy.wait_for_function("document.documentElement.style.getPropertyValue('--primary') === '#D92335'")
    legacy.evaluate("localStorage.removeItem('ruiki-ui-accent')")
    legacy.reload()
    legacy.wait_for_function("document.documentElement.style.getPropertyValue('--primary') && document.documentElement.style.getPropertyValue('--primary') !== '#D92335'")
    legacy.get_by_role("button",name="Cài đặt",exact=True).click()
    legacy.get_by_role("button",name="Giao diện & Glass",exact=True).click()
    assert legacy.get_by_role("button",name="Tím",exact=True).get_attribute("aria-pressed")=="true"
    legacy.close()
    assert not errors, errors
    print("PASS: sticky navigation during scrolling, Runtime consolidation, translation preview/in-place replacement/settings/persistence, vertical settings, merged glass, red/purple accent tokens, legacy settings migration, chat/agent mode switching, attachment metadata preview, disabled offline mic, chat preview, navigation, light/dark, accent, wallpaper upload/persistence, glass blur, sidebar collapse/persistence, independent chat/composer colors and alpha, overlay toggle/alpha/crop/persistence, full-width slider, mobile overflow, no page errors")
    browser.close()
