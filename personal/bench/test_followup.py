# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import unittest,tempfile,contextlib,io
from unittest.mock import patch
import bunri_followup as x
from bunri_followup import A,B,C,P,json
class Test(unittest.TestCase):
 def setUp(self):
    tmp=tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.root=P(tmp.name)/'synthetic'
    self.root.mkdir()
    self.docs=list('abcde')
    (self.root/'info.json').write_text(json.dumps(dict(models=x.ids,docs=self.docs)))
    data=[dict(model=C,stage='warmup',error='HTTP 500')]
    for m in (A,B):
     for s in ('base','repair'):
      for i in range(12):
       ok=m==B and (s!='repair' or i!=6)
       data.append(dict(model=m,stage=s,i=i,q=str(i),p='test'+str(i),g=0,d=self.docs,text='{"id":0,"answer":"a"}' if ok else '',stop='stop' if ok else 'length',success=ok,ms=10))
    (self.root/'runs.jsonl').write_text('\n'.join(map(json.dumps,data)))
    self.calls=[]
 def fake(self,path,data=None):
    if path=='tags':return dict(models=[dict(name=m,digest=h) for m,h in x.ids.items()])
    if path=='ps':return dict(models=[])
    if path=='show':return {}
    self.assertEqual(path,'chat')
    self.calls.append(data)
    return dict(model=data['model'],message=dict(content='{"id":0,"answer":"a"}',thinking='private'),done_reason='stop')
 def run_cli(self,*a):
    now=x.datetime.datetime.fromisoformat('2026-12-15T04:00:00+09:00')
    with patch.object(x,'stamp',return_value=now),patch.object(x,'api',self.fake),patch.object(x.sys,'platform','darwin'),patch.object(x.signal,'alarm'),patch.object(x.sys,'argv',['test',str(self.root),'--log',str(self.root/'none'),*a]),contextlib.redirect_stdout(io.StringIO()):
        x.main()
 def test_default(self):
    self.run_cli()
    self.assertFalse(self.calls)
 def test_order_resume_full(self):
    self.run_cli('--run-local')
    self.assertEqual([v['model'] for v in self.calls],[A]*19+[B]*3)
    self.run_cli('--run-local')
    self.assertEqual(len(self.calls),22)
    self.run_cli('--run-local','--full')
    self.assertEqual(len(self.calls),64)
    report=(self.root.parent/'bunri-followup-172536/execute.jsonl').read_text()
    self.assertNotIn('private',report)
    self.assertIn('thinking_chars',report)
 def test_inputs(self):
    r=x.read(self.root)[0][A,'base',0]
    a,b,c=[x.payload(r,k) for k in x.configs]
    self.assertEqual(a['messages'],b['messages'])
    self.assertNotIn('think',b)
    self.assertEqual(b['options']['num_predict'],2048)
    self.assertFalse(a['think'])
    c.pop('format')
    self.assertEqual(a,c)
 def test_failures(self):
    r=x.read(self.root)[0][A,'base',0]
    a=x.grade(r,dict(message=dict(content=''),done_reason='length'),self.docs,200)
    self.assertTrue(a['empty_length'])
    self.assertIsNone(x.metrics([a])['success_p50_ms'])
    b=x.grade(r,dict(message=dict(content='{"id":1,"answer":"b"}')),self.docs,5)
    self.assertTrue(b['exact'])
    self.assertFalse(b['success'])
 def test_pair(self):
    a={0:dict(ms=10,success=True),1:dict(ms=9999,success=False)}
    b={0:dict(ms=7,success=True),1:dict(ms=99,success=True)}
    self.assertEqual(x.compare(a,b)['median_paired_delta_ms'],-3)
    self.assertEqual(x.compare(a,b)['recovered'],[1])
 def test_mlx(self):
    self.assertEqual(len(x.log35(['context canceled','mlx runner failed: Error: unsupported architecture: Qwen4MoeForConditionalGeneration'])),1)
