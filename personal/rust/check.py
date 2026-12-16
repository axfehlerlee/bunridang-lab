# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Test the generated file in headless Chromium with no network access."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app_version import LABEL
from challenge import questions
from bunri import read,search

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=browser.new_page(offline=True)
    errors=[]
    page.on("pageerror",lambda exc: errors.append(str(exc)))
    page.set_content(Path(sys.argv[1]).read_text(encoding="utf8"))
    page.wait_for_selector("#hits details",timeout=4000)
    for width in (1280,800,390,320):
        page.set_viewport_size({"width":width,"height":900})
        assert page.locator(".version").is_visible()
        assert page.inner_text(".version") == f"개발 버전 {LABEL}"
        assert LABEL in page.title()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if len(sys.argv)>2:page.screenshot(path=f"{sys.argv[2]}-{width}.png")
    for split in (0, 1):
        for d, q, _ in questions(split):
            got = page.evaluate("""([d,q]) => {
                const district = document.querySelector("#district");
                district.selectedIndex = d === "송파구" ? 1 : 0;
                document.querySelector("#query").value = q;
                document.querySelector("#form").requestSubmit();
                return [...document.querySelectorAll("#hits details")].map(el=>el.dataset.id);
            }""", [d, q])
            assert got == [r["chunk_id"] for r in search(q, d)], (q, got)
    page.select_option("#district", label="송파구")
    for q, expected in (("가정용 특수규격봉투 20L 가격", "2,040"), ("20L 봉투 용도", "가락시장용")):
        page.fill("#query", q)
        page.press("#query", "Enter")
        assert expected in page.locator("#hits details").first.text_content()
    for row in read("cases"):
        d,q=row["district"],row["question"]
        page.select_option("#district",label=d)
        page.fill("#query",q)
        page.click(".go")
        got=page.locator("#hits details").evaluate_all("els=>els.map(el=>el.dataset.id)")
        assert got==[r["chunk_id"] for r in search(q,d)],(q,got)
    page.select_option("#district",label="서대문구")
    for volume in ("10리터", "10ℓ", "10L", "110L", "2.5L", "1.20리터"):
        q = volume + " 종량제 봉투 가격"
        page.fill("#query", q)
        page.press("#query", "Enter")
        got = page.locator("#hits details").evaluate_all("els=>els.map(el=>el.dataset.id)")
        assert got == [r["chunk_id"] for r in search(q, "서대문구")], (q, got)
    for suffix in ("이상", "미만"):
        page.fill("#query","에어컨 66 ㎡형 "+suffix)
        page.press("#query","Enter")
        assert page.locator("#hits details").count()==1
        assert suffix in page.inner_text("#hits")
    page.fill("#query","송파구 신문지")
    page.press("#query","Enter")
    assert "맞춰" in page.inner_text("#hits")
    page.fill("#query","<img src=x onerror=alert(1)>신문지")
    page.press("#query","Enter")
    assert page.locator("#hits img").count()==0
    page.fill("#query","???")
    page.press("#query","Enter")
    assert "찾지 못했습니다" in page.inner_text("#hits")
    page.click(".tips button")
    assert "묶어서" in page.inner_text("#hits")
    page.click("#hits summary")
    assert page.locator("#hits details[open]").count()==0
    assert not errors, errors
    browser.close()
    print("PASS: 100 challenge + 10 archived queries, 4 widths, district conflict, injection, empty, chips, details")
