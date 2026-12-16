# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Loopback browser test against injected, synthetic Ollama responses."""
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright
from serve import server
from local_ai import select
from test_local_ai import Fake

fake=Fake("",'{"id":0}','{"id":999}')
def resolve(**args):
    return select(**args,api=fake)

with server(Path(sys.argv[1]).read_text(),resolve) as app:
    threading.Thread(target=app.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium")
        page=browser.new_page()
        page.set_default_timeout(5000)
        url="http://127.0.0.1:"+str(app.server_port)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url+"/") else route.abort())
        page.goto(url)
        page.wait_for_selector("#hits details")
        assert page.request.post(url+"/select",data={}).status==403
        assert not fake.calls
        page.fill("#query","신문지, 스티로폼, 에어컨")
        page.click("#ai")
        page.wait_for_selector("#answer article:nth-child(3) a")
        assert len(fake.calls)==2
        assert "직접 발췌" in page.inner_text("#answer")
        assert "확인할 수 없습니다" in page.inner_text("#answer")
        assert "122B 선택 원문" in page.inner_text("#answer")
        assert "1024" in page.locator("#dev").text_content()
        page.select_option("#model","27B")
        page.fill("#query","에어컨")
        page.click("#ai")
        page.get_by_text("후보에 없는 출처",exact=False).wait_for()
        assert not page.locator("#answer a").count()
        assert fake.calls[-1]["model"].startswith("qwen3.8")
        browser.close()
    app.shutdown()
print('PASS: loopback access, compound, direct, abstain, retry, invalid citation, model switch')
