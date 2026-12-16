# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Private loopback-only preview. No external scripts or model calls."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from app_version import LABEL
from bunri import DISTRICTS, body, corpus, search


def page(query="", district="서대문구"):
    cards = []
    try:
        rows = search(query, district) if query.strip() else []
        message = "검색어와 일치하는 근거가 없습니다." if query and not rows else ""
    except ValueError:
        rows = []
        message = "질문에 적힌 구와 선택한 지역을 확인해 주세요."
    for i, row in enumerate(rows, 1):
        url = urlsplit(row["source_url"])
        link = ""
        if url.scheme in ("https", "http") and url.hostname:
            link = f'<a href="{escape(row["source_url"])}" rel="noreferrer">원문 보기 ↗</a>'
        cards.append(f"""<article><small>0{i} · {escape(row['district'])} · {escape(row['source_location'])}</small>
        <h2>{escape(row['title'])}</h2><p>{escape(body(row))}</p>{link}</article>""")
    options = "".join(f'<option {"selected" if d==district else ""}>{d}</option>' for d in DISTRICTS)
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>분리당 개인 연구실 {LABEL}</title>
    <style>
    body{{background:#f4f6ee;color:#163c30;font:17px/1.7 system-ui;margin:6vh auto;padding:0 5%;max-width:780px;overflow-wrap:anywhere}}
    h1{{letter-spacing:-.06em;font-size:clamp(32px,6vw,52px);margin:12px 0}}h2{{font-size:19px}}
    small,footer{{font-size:14px;color:#47645a}}article{{padding:24px;background:white;border-radius:16px;margin:18px 0}}
    p{{white-space:pre-line}}form{{display:flex;gap:8px;flex-wrap:wrap;margin:24px 0}}
    input,select,button{{font:inherit;border:1px solid #abc4b4;padding:11px;border-radius:10px;background:white;color:inherit}}
    input{{flex:1;min-width:150px}}button{{background:#155542;color:white;cursor:pointer;padding-inline:24px}}
    a{{color:#09604b}}footer{{margin-top:36px}}
    </style><main><small>분리당　/　개인 연구실　·　개발 버전 {LABEL}</small>
    <h1>우리 동네 분리배출 근거 찾기</h1>
    두 구의 저장된 검색 후보 {len(corpus())}건에서 관련 조문과 표를 찾습니다.
    <form><select name="district" aria-label="지역">{options}</select>
    <input name="q" aria-label="검색어" required maxlength="160" value="{escape(query)}" placeholder="예: 신문지, 종량제 봉투">
    <button>검색</button></form>
    <a href="/?district=서대문구&amp;q=신문지">서대문구 신문지</a>　<a href="/?district=송파구&amp;q=대형폐기물">송파구 대형폐기물</a>
    <p>{message}</p>{''.join(cards)}
    <footer>관련 후보만 표시합니다. 최신 기준과 표의 열 제목은 원문에서 확인하세요.<br>
    © axfehlerlee · 개인 추가 코드에 한함<br>
    상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com</footer></main></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.headers.get("Host") not in ("127.0.0.1:8766", "localhost:8766"):
            return self.send_error(403)
        url = urlsplit(self.path)
        if url.path != "/":
            return self.send_error(404)
        args = parse_qs(url.query)
        data = page(args.get("q", [""])[0][:160], args.get("district", ["서대문구"])[0]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8766), Handler) as httpd:
        httpd.serve_forever()
