# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import unittest,tempfile,json,hashlib
from pathlib import Path
import bunri_check as b
class Synthetic(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        x=self.root/'bunri-20261214-172536'
        y=self.root/'bunri-followup-172536'
        x.mkdir();y.mkdir()
        (x/'info.json').write_text(json.dumps(dict(models=b.MODELS,docs=b.docs)))
        self.r=x/'runs.jsonl'
        self.e=y/'execute.jsonl'
        self.rows=[dict(model=b.C,stage='warmup',error='mock')]
        for m in [b.A,b.B]:
            for s in ('base','repair','tool'):
                for i in range(12):
                    f=b.fixture(i,s)
                    self.assertIn(f['q'],f['p'])
                    self.rows.append(dict(f,model=m,text='',calls=[],stop='length',ms=35,success=False))
        self.events=[]
        for m in (b.A,b.B):
            for i in ([0,4,6] if m==b.A else [6]):
                f=b.fixture(i,'base')
                a=b.docs[f['g']] if f['g']>=0 else ''
                j=f['d'].index(a) if a else -1
                k=f'{m}/off512/base/{i}'
                res=dict(success=True,text=json.dumps(dict(id=j,answer=a)),ms=12 if m==b.A else 15)
                self.events.extend([dict(event='start',key=k),dict(event='finish',key=k,result=res)])
    def check(self):
        self.r.write_text(''.join(json.dumps(r)+'\n' for r in self.rows))
        h=hashlib.sha256(self.r.read_bytes()).hexdigest()
        self.e.write_text(''.join(json.dumps(dict({'tag':'#execute','source':h},**r))+'\n' for r in self.events))
        return b.audit(self.root,h)
    def test_intersection(self):
        r=self.check()
        self.assertEqual(r['matched_off512']['base']['ids'],[6])
        self.assertEqual(r['matched_off512']['base']['median_122_minus_27_ms'],-3)
        self.assertIsNone(r['groups'][b.C+'/original/base']['success'])
        self.assertEqual(len(r['pilot_missing']),16)
    def test_modes(self):
        for r in self.events[:6]:r['key']=r['key'].replace('off512','default2048')
        self.assertFalse(self.check()['matched_off512']['base']['ids'])
    def test_pending(self):
        self.events.pop()
        self.assertEqual(len(self.check()['pending']),1)
    def test_duplicate(self):
        self.events.append(self.events[0])
        with self.assertRaises(ValueError):self.check()
    def test_digest(self):
        self.events[-1]['source']='bad'
        with self.assertRaises(ValueError):self.check()
    def test_input(self):
        self.rows[1]['d'].reverse()
        with self.assertRaises(ValueError):self.check()
    def test_failure(self):
        self.events[-1]['result']=dict(success=False,text='',stop='length',ms=999)
        self.assertIsNone(self.check()['matched_off512']['base']['median_122_minus_27_ms'])
    def test_wrong_verdict(self):
        self.events[-1]['result']['success']=False
        with self.assertRaises(ValueError):self.check()
    def test_summary_ignored(self):
        self.events.append(dict(event='summary',report={'success':99}))
        self.assertEqual(self.check()['groups'][b.A+'/off512/base']['success'],3)
