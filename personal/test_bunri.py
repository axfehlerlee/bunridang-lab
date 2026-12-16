# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import unittest
from bunri import read, search, measure, terms, body
from web import page


class Personal(unittest.TestCase):
    def test_archive(self):
        self.assertEqual(len({r['chunk_id'] for r in read('candidates')}), 60)

    def test_district(self):
        rows = search('대형폐기물','송파구')
        self.assertTrue(rows)
        self.assertTrue(all(r['document_id'].startswith('songpa-') for r in rows))

    def test_reference(self):
        row = search('신문지','서대문구')[0]
        self.assertIn('묶어서',body(row))
        self.assertTrue(row['source_url'])

    def test_units(self):
        self.assertEqual(terms('20리터'),terms('20L'))
        self.assertNotIn('10l',terms('110L'))

    def test_empty(self):
        self.assertEqual(search('???','송파구'), [])

    def test_conflict(self):
        with self.assertRaises(ValueError):
            search('송파구 종이','서대문구')

    def test_html(self):
        self.assertNotIn('<script>',page('<script>'))
        self.assertIn('원문 보기',page('신문지'))

    def test_metrics(self):
        cases={r['case_id']:r for r in read('cases')}
        args=cases,read('runs'),read('candidates')
        for v,n in zip('ABC',[3,5,6]):
            ranks=measure(*args,v,True)
            self.assertEqual(len(ranks),8)
            self.assertEqual(sum(bool(x) for x in ranks.values()),n)
        with self.assertRaises(ValueError):
            measure(cases,args[1],[], 'A')

class DevelopmentVersion(unittest.TestCase):
    def test_package_version(self):
        import plistlib
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from zipfile import ZipFile
        from app_version import BUILD, LABEL, VERSION
        from package_mac import package, ROOT
        self.assertIn("개발 버전 " + LABEL, page())
        with TemporaryDirectory() as tmp:
            html = Path(tmp) / "index.html"
            output = Path(tmp) / "app.zip"
            html.write_text('<meta name="app-version" content="old">')
            with self.assertRaises(ValueError):
                package(html, output)
            html.write_text(f'<meta name="app-version" content="{LABEL}">')
            package(html, output)
            with ZipFile(output) as bundle:
                info = plistlib.loads(bundle.read(ROOT + "Info.plist"))
                self.assertEqual(info["CFBundleVersion"], BUILD)
                self.assertEqual(info["CFBundleShortVersionString"], VERSION)
                self.assertIn(LABEL, bundle.read("README.txt").decode())
