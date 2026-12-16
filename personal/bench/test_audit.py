# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import json, unittest
from audit import audit,reason

def fixture():
    for m in ('synthetic-A','synthetic-B','synthetic-C'):
        yield dict(model=m,stage='warmup',ms=888)
        if m=='synthetic-B': continue
        for stage in ('base','repair','tool'):
            for i in range(12):
                fail=stage!='tool' and (m=='synthetic-C' or stage=='repair' and i==5)
                yield dict(model=m,stage=stage,i=i,q=str(i),g=0,d=['sample'],ms=9999 if fail else 10,
                           success=not fail,format_error=fail,text='broken' if fail else '{}')

class TestAudit(unittest.TestCase):
    def test_summary(self):
        data=audit(map(json.dumps,fixture()))
        a,b,c=data.values()
        self.assertEqual(a['repair']['success'],11)
        self.assertEqual(a['paired']['regressions'],[5])
        self.assertEqual(a['repair']['success_p95_ms'],10)
        self.assertIsNone(b['base']['success'])
        self.assertEqual(len(b['tool']['missing']),12)
        self.assertIsNone(c['base']['success_p50_ms'])
        self.assertEqual(c['tool']['success'],12)
    def test_invalid(self):
        r=json.dumps(next(fixture()))
        for rows in ([r,r],['{'],[]):
            with self.assertRaises(ValueError):audit(rows)
    def test_format(self):
        for text,label in [('', 'empty'),('x','invalid_json'),('[]','keys_or_type'),('{"id":false,"answer":"x"}','invalid_id')]:
            self.assertEqual(reason(dict(stage='base',success=False,format_error=True,text=text)),label)
    def test_tool(self):
        self.assertEqual(reason(dict(stage='tool',success=False,calls=[])),'missing_call')
    def test_warmup(self):
        self.assertEqual(audit([json.dumps(dict(model='case',stage='warmup',error='test'))])['case']['warmup'],'error')
if __name__=='__main__':unittest.main()
