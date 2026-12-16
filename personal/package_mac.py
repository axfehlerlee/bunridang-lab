# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Create an unsigned local preview bundle. Does not install dependencies."""
import csv
import io
import plistlib
import sys
import zipfile
from pathlib import Path

from bunri import read
from app_version import VERSION, BUILD, LABEL

HERE=Path(__file__).resolve().parent
NOTICE="\n".join((HERE/"EXECUTE.md").read_text(encoding="utf8").splitlines()[:2])
ROOT="Bunridang.app/Contents/"
RES=ROOT+"Resources/"


def package(html,output):
    if f'<meta name="app-version" content="{LABEL}">' not in Path(html).read_text(encoding="utf8"):
        raise ValueError(f"개발 버전 {LABEL}에 맞는 HTML을 다시 빌드하세요.")
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        z.comment=NOTICE.encode()
        z.writestr(ROOT+"Info.plist",plistlib.dumps(dict(CFBundleName="분리당",
            CFBundleIdentifier="local.axfehlerlee.bunridang",CFBundleVersion=BUILD,
            CFBundleShortVersionString=VERSION,CFBundlePackageType="APPL",
            CFBundleExecutable="Bunridang",NSHumanReadableCopyright=NOTICE)))
        launch=zipfile.ZipInfo(ROOT+"MacOS/Bunridang")
        launch.create_system=3
        launch.external_attr=0o100755<<16
        z.writestr(launch,'#!/bin/sh\n# '+NOTICE.replace('\n','\n# ')+'''
cd "$(dirname "$0")/../Resources/personal" || exit 1
for py in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if [ -x "$py" ]; then
    exec "$py" -B -E -s serve.py
  fi
done
exit 1
''')
        for file in ("serve.py","local_ai.py","bunri.py"):
            z.write(HERE/file, RES+'personal/'+file)
        z.write(html, RES+"personal/bunridang.html")
        z.write(HERE/"fixtures/annex.json", RES+"personal/fixtures/annex.json")
        fields=['district','document_id','title','text','chunk_id','source_url','source_location']
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=fields,extrasaction="ignore")
        writer.writeheader()
        for item in {r['chunk_id']:r for r in read("candidates")}.values():
            writer.writerow(item)
        z.writestr(RES+"personal/fixtures/candidates.csv",buf.getvalue())
        z.writestr("README.txt",NOTICE+f"\n\n분리당 개발 버전 {LABEL} · 개인용 미서명 시험판. macOS Python 3.9 이상이 필요합니다.\nBunridang.app을 열면 브라우저에서 로컬 검색 화면이 열립니다. 종료 시 ‘이 앱 종료’를 누르세요.\n지역과 모델을 선택하고 로컬 AI로 확인을 누를 때만 추론을 요청합니다. 공유 모델 사용 중에는 AI 버튼을 누르지 마세요.\n같은 모델의 다른 요청 여부는 확인할 수 없습니다. 보안 정책이 실행을 차단하면 오프라인 HTML을 사용하세요.\n")
        z.write(html,"분리당-오프라인.html")


if __name__=="__main__":
    package(*sys.argv[1:])
