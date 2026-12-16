# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import unittest
from pairs import compare

def sample(k='A',model='fixture-L',**options):
    cfg=dict(num_predict=512,think=False,num_ctx=4096,temperature=0,format='text',tools=[])
    cfg.update(options)
    return dict(case_id=k,model=model,stage='base',success=True,ms=11,
                input=dict(q='합성 질문',messages=[{'role':'user','content':'가상 문장'}],
                           evidence=['가','나'],gold=0),settings=cfg)

class Regression(unittest.TestCase):
    def test_only_matching(self):
        a,b=sample(),sample(model='fixture-R')
        b['ms']=8
        group=compare([a],[b])['groups'][0]
        self.assertEqual(group['median_paired_delta_ms'],-3)
    def test_multi(self):
        result=compare([sample()],[sample(think='default',num_predict=2048)])
        self.assertFalse(result['groups'])
        self.assertIn('복수 설정 변경으로 효과 귀속 불가',result['excluded']['A']['reasons'])
    def test_single(self):
        for cfg in [dict(think=True),dict(num_predict=2048),dict(format='schema'),dict(tools=['mock']),dict(seed=7)]:
            self.assertFalse(compare([sample()],[sample(**cfg)])['groups'])
    def test_inputs(self):
        for k,v in [('q','다른 질문'),('messages',['changed']),('evidence',['나','가']),('gold',1)]:
            b=sample()
            b['input'][k]=v
            self.assertFalse(compare([sample()],[b])['groups'])
    def test_unknown(self):
        for v in [None,'default',0]:
            self.assertFalse(compare([sample(think=v)],[sample(think=v)])['groups'])
    def test_missing_and_duplicate(self):
        self.assertIn('A',compare([sample()],[])['excluded'])
        with self.assertRaises(ValueError):compare([sample(),sample()],[])
    def test_failed_latency(self):
        b=sample()
        b.update(success=False,ms=0)
        g=compare([sample()],[b])['groups'][0]
        self.assertEqual(g['right_success'],0)
        self.assertIsNone(g['median_paired_delta_ms'])
    def test_groups(self):
        a=[sample(),sample('B',think=True)]
        self.assertEqual(len(compare(a,a[::-1])['groups']),2)
    def test_stages(self):
        b=sample()
        b['stage']='repair'
        self.assertFalse(compare([sample()],[b])['groups'])
