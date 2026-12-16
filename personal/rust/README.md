© axfehlerlee
상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
#execute · 개인 브랜치에서 단일 HTML의 검색과 렌더링을 Rust/Wasm으로 전환. 팀 앱과 기존 HTML은 보존.

## Rust로 만든 분리당 오프라인 검색

브라우저에서 개인 개발 표본을 조회한다. Rust가 질의 분해, 지역 검증, 상위 5건 재정렬, 본문 강조와 결과 카드 렌더링을 맡는다. 브라우저는 JavaScript를 통해 유니코드 NFKC 정규화, 입력 이벤트, WebAssembly 메모리 복사와 DOM 갱신을 처리한다. 빌드할 때 Python으로 기존 개인 코드의 문서 토큰을 추출한다. 검색 중 서버 요청은 없으며 원문 링크를 선택할 때 국가법령정보센터로 이동한다.

rustc 1.85.1과 wasm32-unknown-unknown 표준 라이브러리로 확인했다. 외부 Rust 크레이트가 필요 없다. 저장소 루트에서 다음 명령으로 재현한다.

```sh
python3 personal/rust/build.py bunridang-rust.html
python3 personal/rust/check.py bunridang-rust.html
```

검증에는 Playwright와 /usr/bin/chromium이 필요하다. 네트워크를 차단한 상태에서 HTML 문자열을 로드해 Python 결과와 문서 ID 순위를 대조한다. 브라우저 관리 정책으로 file URL 직접 열기는 검증하지 못했다. 60개 조례 발췌 표본에 한정하며 모델 추론과 운영 데이터는 사용하지 않는다. 상단 표시는 개인 추가 코드에 적용된다.
