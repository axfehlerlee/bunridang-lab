© axfehlerlee
상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com

위 표시는 개인 추가 코드에만 적용한다. 팀 원본과 조례 자료의 권리는 기존 권리자에게 있다.

# 분리당 개인 연구실

팀 저장소 kssk3/best-driver-rag-project의 4a05761을 기반으로 개인 포크에서 개발했다.
서대문구·송파구 조례와 시행규칙의 검색 후보를 조회하고 출처를 확인한다. 개발 표본에 없는 근거는 찾을 수 없다. 특히 금액·시간은 원문 표의 헤더와 시행일을 확인해야 한다.

## #execute 2026-12-15 KST

results/dev10-abc-2026-11-26에서 GPT 실행 30건과 후보 150건을 읽었다. 개인 검색 화면은 중복 제거한 60개 청크에 별표 11행을 추가하고 빈 색상표 1행을 복원한 71건을 조회한다. 평가에서는 각 실행의 상위 5개 안에서만 순서를 바꾼다. 한글 2음절과 단위 정규화 숫자를 비교하고 숫자 일치에 3점, 일반 일치에 1점, 제목에 0.25점을 준다. 동점은 기존 순서를 유지한다. 정답 ID는 순위 산출 후 채점에만 사용한다.

|저장 구성|Hit@5 전후|저장 MRR@5|개인 재정렬 MRR@5|
|---|---|---|---|
|A|3/8|0.1917|0.3125|
|B|5/8|0.3125|0.4688|
|C|6/8|0.7500|0.6250|

근거 없음 2건을 제외한 개발 문항 8건 기준이다. A의 대형폐기물 신고는 3위에서 1위로 개선됐다. B의 에어컨은 3위에서 4위로 하락했다. C는 에어컨과 특수규격봉투가 모두 1위에서 2위로 하락해 기존 C를 유지한다. 개발 데이터에서 나온 결과로 별도 테스트셋 일반화, 답변 정확도, 추론 지연시간을 입증하지 않는다. 신규 모델과 외부 API를 호출하지 않았다.

## 재현

저장소 루트에서 표준 라이브러리로 실행한다. HTML 생성은 기존 파일을 덮어쓰지 않는다.

```sh
python3 personal/bunri.py
python3 personal/export_html.py
python3 -m unittest discover -s personal -v
```

HTML은 로컬 검색만 수행하며 원문 링크를 선택하면 국가법령정보센터로 이동한다. 선택적 로컬 웹 서버는 personal/web.py를 사용한다. 팀 앱과 운영 설정은 변경하지 않는다.

## 개인 실험 자료와 실행 범위

[모델 평가 기록](bench/README.md) · [로컬 AI 검증](EXECUTE.md) · [Rust 빌드](rust/README.md)

이 포크에서는 [팀 개발 평가 4a05761](https://github.com/kssk3/best-driver-rag-project/tree/4a05761bfeab6ef14a59976b78c4d272787cfaa4/results/dev10-abc-2026-11-26)의 검색 재현용 필드만 fixtures/에 둔다. 실행 ID를 순번으로 치환하고 조례 JSON은 본문과 해당 표 행의 셀 텍스트만 보존했다. 원문 출처는 각 후보의 source_url이다. 각 방식의 5개 후보를 재정렬하는 실험과 60개 후보 풀을 조회하는 실험은 별개다.

Rust 화면 및 모의 로컬 연결은 아래 순서로 확인한다. 빌드에는 Rust와 Wasm 표준 라이브러리, 화면 검사에는 Playwright와 Chromium을 사용한다. 서버는 로컬 루프백에만 바인딩된다.

```sh
python3 -B personal/rust/build.py personal/bunridang.html
python3 -B personal/rust/check.py personal/bunridang.html
python3 -B personal/check_flow.py personal/bunridang.html
python3 -B personal/package_mac.py personal/bunridang.html Bunridang-Mac.zip
```

로컬 모델 연결은 personal/serve.py 실행 후 사용자가 버튼을 누를 때만 시도한다. 개인 앱에서 사용하는 Ollama 태그와 버전은 local_ai.py에 고정되어 있다. 맥용 패키지는 미서명 시험판이다.
