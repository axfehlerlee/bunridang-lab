# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Frozen fixture-based retrieval checks. Split both phrasings of each intent together."""
from bunri import corpus
from local_ai import retrieve

SD, SP = "서대문구", "송파구"


def intents():
    for size, key in zip((2, 3, 5, 10, 20, 50, 75),
                         "3e10740d 58e4f6b1 3666cfef ec23953a a04704de e61b0670 62c50bcb".split()):
        yield SD, f"가정용 종량제봉투 {size}L 가격", key
        if size >= 10:
            yield SD, f"사업장 생활폐기물용 일반규격봉투 {size}L 가격", key
    for kind, size, key in (("특수", 20, "d75ab5c2"), ("특수", 50, "fa32e1b1"),
                            ("일반 생활폐기물용", 50, "af7ab393"), ("일반 사업장용", 75, "c63f0503")):
        yield SP, f"{kind} 규격봉투 {size}L 가격", key
    for item in ("캔", "유리병", "종이팩", "PET병", "플라스틱", "비닐"):
        yield SD, f"공동주택 일반용기 {item} 색상", "267d3d89"
    for area, key in zip(("삼전", "석촌", "오륜", "주요 가로변"),
                         ("9f95a249", "82e5884c", "7d431d38", "4082cac8")):
        yield SP, f"{area} 쓰레기 배출 시간", key
    for area, key in (("66㎡형 미만", "4cf5b5f4"), ("66㎡형 이상", "11e08678"), ("264㎡형 이상", "b713f03f")):
        yield SD, f"에어컨 {area} 수수료", key
    for size in (1, 4, 7, 15, 30, 90, 100, 125):
        yield SD, f"일반규격봉투 {size}L 가격", None
    for size in (2, 3, 5):
        yield SD, f"사업장용 규격봉투 {size}L 가격", None
    for item in ("유리병", "종이팩", "플라스틱", "비닐"):
        yield SD, f"단독주택 {item} 용기 색상", None
    for area in ("10㎡형 이상", "66㎡형 초과", "264㎡형 이하"):
        yield SD, f"에어컨 {area} 수수료", None
    for kind in ("음식물", "특수"):
        yield SD, f"{kind} 규격봉투 20L 가격", None
    yield SP, "일반규격봉투 20L 가격", None
    yield SP, "특수규격봉투 75L 가격", None


def questions(split):
    for i, (district, subject, key) in enumerate(intents()):
        if i % 2 == split:
            yield district, subject, key
            variant = subject.replace("L", " 리터").replace("가격", "한 장에 얼마").replace("㎡", " m2")
            yield district, f"{district}에서 {variant} 알려 주세요", key


def score(split, search=retrieve, verbose=False):
    ids = [r["chunk_id"] for r in corpus()]
    hit = first = abstain = answerable = unsupported = 0
    for d, q, key in questions(split):
        rows = search(q, d)
        if key:
            answerable += 1
            matches = [k for k in ids if k.startswith("chunk-" + key)]
            assert len(matches) == 1
            ranked = [r["chunk_id"] for r in rows[:5]]
            ok = matches[0] in ranked
            hit += ok
            first += ranked[:1] == matches
        else:
            unsupported += 1
            ok = not rows
            abstain += ok
        if verbose and not ok:
            print(d, q)
    return dict(hit5=hit, hit1=first, answerable=answerable, abstain=abstain, unsupported=unsupported)


if __name__ == "__main__":
    for split in (0, 1):
        print(split, score(split))
