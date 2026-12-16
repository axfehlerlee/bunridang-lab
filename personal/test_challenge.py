# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import unittest

from bunri import price_tags, read, search
from challenge import questions, score
from local_ai import retrieve, select


class Challenge(unittest.TestCase):
    def test_split(self):
        prompts = [(d, q) for split in (0, 1) for d, q, _ in questions(split)]
        self.assertEqual(len(set(prompts)), 100)
        self.assertTrue(set(prompts).isdisjoint((c["district"], c["question"]) for c in read("cases")))

    def test_ranking(self):
        for method in (retrieve, search):
            for split in (0, 1):
                with self.subTest(method=method.__name__, split=split):
                    self.assertEqual(score(split, method), dict(hit5=28, hit1=28, answerable=28,
                                                               abstain=22, unsupported=22))

    def test_songpa_table_headers(self):
        from bunri import body
        for method in (search, retrieve):
            rows = method("가정용 특수규격봉투 20L 가격", "송파구")
            self.assertIn("2,040", body(rows[0]))
            rows = method("20L 봉투 용도", "송파구")
            self.assertIn("가락시장용", body(rows[0]))

    def test_fractional_dimensions(self):
        for q in ("2.5L 봉투 가격", "종량제봉투 1.20리터", "에어컨 1.66㎡ 이상"):
            for method in (search, retrieve):
                self.assertEqual(method(q, "서대문구"), [])

    def test_no_model_on_missing_price(self):
        for q, d in [("사업장용 종량제봉투 3L 금액", "서대문구"),
                     ("특수규격봉투 75L 비용", "송파구")]:
            self.assertEqual(select(q, d, "122B", None)["reason"], "insufficient")
        self.assertFalse(price_tags("특수규격봉투 | 20ℓ | -"))
