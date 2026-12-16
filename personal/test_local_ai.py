# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import json
import unittest
from local_ai import MODELS, select, retrieve, body


class Fake:
    def __init__(self,*answers):
        self.answers=list(answers)
        self.calls=[]
        self.busy=False

    def __call__(self,path,payload=None):
        if path=="tags":
            return {"models":[{"name":m,"digest":h} for m,h in MODELS.values()]}
        if path=="show":
            return {"capabilities":["completion"]}
        if path=="ps":
            return {"models":[{"name":"busy"}] if self.busy else []}
        self.calls.append(payload)
        text=self.answers.pop(0)
        return dict(model=payload["model"],done=True,done_reason="stop" if text else "length",
                    message={"content":text},eval_count=9)


class Routing(unittest.TestCase):
    def test_direct(self):
        out=select("신문지","서대문구","122B",None)
        self.assertEqual(out["reason"],"direct")
        self.assertIn("묶어서",out["text"])

    def test_no_call(self):
        for q in ["스티로폼","깨진 유리병","신문지 가격","우유팩은 우야지"]:
            self.assertEqual(select(q,"서대문구","122B",None)["reason"],"insufficient")
        self.assertEqual(select("송파구 신문지","서대문구","122B",None)["reason"],"district_conflict")
        self.assertEqual(select("신문지","서대문구","35B",None)["reason"],"invalid_input")

    def test_retry(self):
        fake=Fake("",'{"id":0}')
        out=select("신문지는 우야지","서대문구","122B",fake)
        self.assertEqual(out["reason"],"selected")
        self.assertEqual([c["options"]["num_predict"] for c in fake.calls],[512,1024])
        self.assertTrue(all(c["think"] is False for c in fake.calls))
        self.assertEqual(out["text"],body(retrieve("신문지는 우야지","서대문구")[0]))

    def test_bad_output(self):
        for value in ['{"id":true}','{"id":9}','bad','{"id":0,"text":"가짜"}','{"id":-1}']:
            out=select("에어컨","서대문구","27B",Fake(value))
            self.assertNotIn("text",out)

    def test_limit(self):
        self.assertEqual(select("에어컨","서대문구","122B",Fake("",""))["reason"],"length")

    def test_busy(self):
        fake=Fake()
        fake.busy=True
        self.assertEqual(select("에어컨","서대문구","122B",fake)["reason"],"other_model_loaded")
        self.assertFalse(fake.calls)

    def test_conditions(self):
        self.assertTrue(retrieve("66㎡형 에어컨","서대문구"))
        self.assertFalse(retrieve("555㎡형 에어컨","서대문구"))

    def test_parent_category(self):
        from replay import report
        stats=report()
        old = report(extended=False, rules=False)
        self.assertEqual(report(True, False)["hit"], 8)
        self.assertEqual(report(False, True)["hit"], 5)
        self.assertEqual((old['hit'], old['n'], old['mrr']), (5, 8, .625))
        self.assertEqual((stats['hit'], stats['n'], stats['mrr']), (8, 8, 1))
        self.assertEqual([r["candidates"] for r in stats["rows"] if not r["answerable"]], [0, 0])
        self.assertEqual(next(r['first'] for r in stats['rows'] if r['case']=='dev-sd-aircon-66'),1)

    def test_annex(self):
        from bunri import search
        for method in (search, retrieve):
            for unit in ("리터", "ℓ", "L"):
                rows = method("종량제 봉투 10"+unit+" 가격", "서대문구")
                self.assertIn("생활폐기물용 250 | 사업장 생활폐기물용 400", body(rows[0]))
                self.assertTrue(all("10ℓ" in body(r) for r in rows))
            self.assertFalse(method("110리터 봉투 가격", "서대문구"))
        self.assertIn("대로변 배출금지", body(retrieve("대로변 배출 시간", "송파구")[0]))
        for q in ("단독주택 유리병 색상", "유리병 수거시간", "공동주택 유리병 위치"):
            self.assertFalse(retrieve(q, "서대문구"))

    def test_area_boundary(self):
        from bunri import search
        for query, expected in (("66㎡형 에어컨", "이상"), ("66 ㎡형 이상 에어컨", "이상"),
                                ("66㎡형 미만 에어컨", "미만")):
            for method in (search, retrieve):
                rows = method(query, "서대문구")
                self.assertEqual(len(rows), 1)
                self.assertIn(expected, body(rows[0]))
        self.assertEqual(retrieve("1㎡ 에어컨", "서대문구"), [])

    def test_duplicate_id_is_invalid(self):
        result = select("에어컨", "서대문구", "122B", Fake('{"id":-1,"id":0}'))
        self.assertEqual(result["reason"], "invalid_output")
