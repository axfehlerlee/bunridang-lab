# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Build using rustc and its wasm32-unknown-unknown standard library."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bunri import DISTRICTS, corpus, body, terms, price_tags
from replay import report
from app_version import LABEL


def source():
    rows = {}
    for row in corpus():
        district = row["district"]
        if not row["document_id"].startswith(DISTRICTS[district]):
            raise ValueError("district mismatch")
        if not row["source_url"].startswith(("http://www.law.go.kr/", "https://www.law.go.kr/")):
            raise ValueError("untrusted source")
        title, text = row["title"], body(row)
        fields = [row["chunk_id"], district, title, text, row["source_location"],
                  row["source_url"], " ".join(sorted(terms(text))), " ".join(sorted(terms(title))), " ".join(price_tags(text))]
        rows[fields[0]] = 'Doc(' + ','.join(json.dumps(v, ensure_ascii=False) for v in fields) + ')'
    return 'static DOCS: &[Doc] = &[\n' + ',\n'.join(rows[k] for k in sorted(rows)) + '\n];'


def build(path):
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data.rs"
        data.write_text(source(), encoding="utf8")
        wasm = Path(tmp) / "app.wasm"
        subprocess.run([os.environ.get("RUSTC","rustc"), str(HERE / "main.rs"),
                        "--edition=2021","--crate-type=cdylib","--target=wasm32-unknown-unknown",
                        "-Copt-level=z","-Cpanic=abort","-Cstrip=symbols","-Clto=yes",
                        "-o",str(wasm)],env=dict(os.environ, DATA_RS=str(data)),check=True)
        html = (HERE / "index.html").read_text(encoding="utf8")
        html = html.replace("__ASSIST__", (HERE / "assist.js").read_text(encoding="utf8"))
        html = html.replace("__VERSION__", LABEL)
        stats = report()
        html = html.replace("__COUNT__", str(len(corpus())))
        html = html.replace("__HIT__","{hit}/{n}".format(**stats)).replace("__MRR__", str(round(stats["mrr"],4)))
        with path.open("x",encoding="utf8") as out:
            out.write(html.replace("__WASM__",base64.b64encode(wasm.read_bytes()).decode()))


if __name__=="__main__":
    build(Path(sys.argv[1]) if len(sys.argv)>1 else Path("bunridang-rust.html"))
