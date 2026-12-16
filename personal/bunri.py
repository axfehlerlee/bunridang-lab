# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Offline personal search over the team's archived development candidates."""
import argparse
import csv
import json
import re
import statistics
import unicodedata
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "fixtures"
DISTRICTS = {"송파구": "songpa-", "서대문구": "seodaemun-"}


def read(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def corpus(extended=True):
    rows = {r["chunk_id"]: r for r in read("candidates")}
    if extended:
        # Songpa rules, annex 4, table 1 gives the unit only in the header.
        for row in rows.values():
            if (row["document_id"] == "songpa-rules:attachment:121237861"
                    and row["source_location"].startswith("table-1/row[")):
                size, sep, uses = body(row).partition(" | ")
                if sep and size.isdecimal():
                    row["text"] = json.dumps({"text": f"규격봉투 용량 {size}ℓ | 용도 {uses}"})
        annex = json.loads((DATA / "annex.json").read_text(encoding="utf8"))
        rows.update((r["chunk_id"], r) for r in annex["rows"])
    return [rows[k] for k in sorted(rows)]


def body(row):
    item = json.loads(row["text"])
    if "text" in item:
        return item["text"]
    cells = item["row"]["cells"]
    return " | ".join(c["text"].strip() for c in cells if c["text"].strip())


def terms(text):
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"(\d)\s+m2", r"\1m2", text)
    text = re.sub(r"(송파구|서대문구)", "", text)
    text = re.sub(r"(\d+)\s*(리터|ℓ|l)", r"\1l", text)
    return set(re.findall(r"(?=([가-힣]{2}))", text)) | set(re.findall(r"\d+(?:m2|l)?", text))


def rank(question, district, candidates):
    if district not in DISTRICTS or any(d in question and d != district for d in DISTRICTS):
        raise ValueError("질문과 선택한 지역을 확인해 주세요.")
    words = terms(question)
    scored = {}
    for row in candidates:
        if row["district"] != district or not row["document_id"].startswith(DISTRICTS[district]):
            continue
        key = row["chunk_id"]
        if key in scored:
            continue
        hits = words & terms(body(row))
        title_hits = words & terms(row["title"])
        score = sum(3 if t[0].isdigit() else 1 for t in hits) + 0.25 * len(title_hits)
        scored[key] = (score, row)
    return sorted(scored.values(), key=lambda pair: -pair[0])


def price_tags(text):
    """Only priced cells qualify. A dash is not a free or quoted price."""
    cells = [re.sub(r"\s", "", c) for c in text.split("|")]
    def amount(value):
        return bool(re.fullmatch(r"[0-9]+(?:,[0-9]{3})*", value))
    tags = []
    if len(cells) == 4 and cells[0] == "일반규격봉투가격(원)":
        if amount(cells[2].removeprefix("생활폐기물용")):
            tags.append("home")
        if amount(cells[3].removeprefix("사업장생활폐기물용")):
            tags.append("business")
    elif len(cells) == 4 and cells[0] == "일반규격봉투" and amount(cells[-1]):
        if cells[1] == "생활폐기물용":
            tags.append("home")
        if cells[1] == "사업장용":
            tags.append("business")
    elif len(cells) == 3 and cells[0] == "특수규격봉투" and amount(cells[-1]):
        # Songpa classifies special bags as household waste, with one price column.
        tags.extend(("special", "home"))
    return tags


def matches_scope(question, text):
    q = "".join(question.split())
    if re.search(r"\d\.\d+(?:l|리터|m2)", unicodedata.normalize("NFKC", q).lower()):
        return False
    if "단독주택" in q and "색상" in q and "단독주택" not in text:
        return False
    if "봉투" not in q or not any(k in q for k in ("가격", "얼마", "금액", "비용")):
        return True
    tags = price_tags(text)
    if not tags or "음식물" in q or ("특수" in q) != ("special" in tags):
        return False
    if "사업장" in q:
        return "business" in tags
    return not ("가정" in q or "생활폐기물용" in q) or "home" in tags


def matches_conditions(question, text, *, extended=True):
    if extended and not matches_scope(question, text):
        return False
    if extended and ("봉투" in question or text.startswith("일반규격봉투 가격")):
        volumes = {t for t in terms(question) if t.endswith("l")}
        if volumes and not volumes <= terms(text):
            return False
    # The same table row can hold fees for two independent items.
    if "에어컨" not in question:
        return True
    query = terms(question)
    areas = {token for token in query if token.endswith("m2")}
    if not areas:
        return True
    condition = text.partition("에어컨 | ")[2].partition(" | ")[0]
    keys = terms(condition)
    qualifiers = query & {"이상", "미만", "초과", "이하"}
    return areas <= keys and (qualifiers <= keys if qualifiers else not (keys & {"미만", "초과"}))


def search(question, district):
    # Never use evaluation labels or saved answers for retrieval.
    candidates = corpus()
    return [row for score, row in rank(question, district, candidates) if score > 0 and matches_conditions(question, body(row))][:5]


def measure(cases, runs, candidates, variant, rerank=False):
    by_run = defaultdict(list)
    for row in candidates:
        by_run[row["run_id"]].append(row)
    selected = [r for r in runs if r["configuration"] == variant]
    if len(selected) != len(cases) or {r["case_id"] for r in selected} != set(cases):
        raise ValueError("평가 문항 중복 또는 누락")
    ranks = {}
    for run in selected:
        case = cases[run["case_id"]]
        rows = sorted(by_run[run["run_id"]], key=lambda r: int(r["rank"]))
        if ([int(r["rank"]) for r in rows] != list(range(1, 6))
                or run["original_question"] != case["question"]
                or any(r["case_id"] != case["case_id"] or r["configuration"] != variant
                       or r["dataset_id"] != case["dataset_id"] for r in rows)):
            raise ValueError("저장된 입력 또는 후보 순위가 일치하지 않습니다.")
        if case["expected_status"] != "answered":
            continue
        if rerank:
            rows = [r for _, r in rank(case["question"], case["district"], rows)]
        gold = set(json.loads(case["allowed_chunk_ids_json"]))
        ranks[case["case_id"]] = next((i for i,r in enumerate(rows,1)
                                       if r["chunk_id"] in gold), None)
    return ranks


def benchmark():
    cases = {r["case_id"]:r for r in read("cases")}
    runs, candidates = read("runs"), read("candidates")
    for variant in "ABC":
        old = measure(cases, runs, candidates, variant)
        new = measure(cases, runs, candidates, variant, True)
        for name, ranks in [("저장 순위",old), ("로컬 재정렬",new)]:
            hit = sum(bool(v) for v in ranks.values())
            mrr = statistics.mean(1/v if v else 0 for v in ranks.values())
            print(f"{variant} {name}  Hit@5 {hit}/{len(ranks)}  MRR@5 {mrr:.4f}")
        for key in old:
            if old[key] != new[key]:
                print(f"  {key}  {old[key]} → {new[key]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?")
    parser.add_argument("--district", choices=DISTRICTS)
    args = parser.parse_args()
    if not args.question:
        benchmark()
    elif not args.district:
        parser.error("--district로 지역을 선택해 주세요.")
    else:
        results = search(args.question, args.district)
        print("개발 표본의 검색 후보입니다. 현행 배출 기준은 관할 구청에서 확인하세요.")
        if not results:
            print("일치하는 근거를 찾지 못했습니다.")
        for n, row in enumerate(results, 1):
            print(n, row["title"], row["source_location"], body(row), row["source_url"], sep="\n")
