// © axfehlerlee
// 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
use std::{cell::RefCell, collections::BTreeSet, fmt::Write};

struct Doc(
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static str,
);
include!(env!("DATA_RS"));

fn terms(query: &str) -> BTreeSet<String> {
    let normalized = query
        .to_lowercase()
        .replace("송파구", "")
        .replace("서대문구", "");
    let mut iter = normalized.chars().peekable();
    let mut keys = BTreeSet::new();
    let hangul = |c: char| ('가'..='힣').contains(&c);
    while let Some(c) = iter.next() {
        if c.is_ascii_digit() {
            let mut n = c.to_string();
            while iter.peek().is_some_and(char::is_ascii_digit) {
                n.push(iter.next().unwrap());
            }
            while iter.peek().is_some_and(|x| x.is_whitespace()) {
                iter.next();
            }
            if iter.clone().take(2).eq("m2".chars()) {
                n.push_str("m2");
                iter.next();
                iter.next();
            } else {
                if iter.peek() == Some(&'l') {
                    n.push('l');
                    iter.next();
                } else if iter.clone().take(2).eq("리터".chars()) {
                    n.push('l');
                    iter.next();
                    iter.next();
                }
            }
            keys.insert(n);
        } else if hangul(c) {
            if let Some(&next) = iter.peek().filter(|&&x| hangul(x)) {
                keys.insert(format!("{c}{next}"));
            }
        }
    }
    keys
}

fn esc(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
}

fn matches_scope(q: &str, text: &str, tags: &str) -> bool {
    // Browser input is NFKC normalized. Never use the fractional tail as a size.
    for (i, _) in q.match_indices('.') {
        if !q[..i].ends_with(|c: char| c.is_ascii_digit()) {
            continue;
        }
        let fraction = &q[i + 1..];
        let unit = fraction.trim_start_matches(|c: char| c.is_ascii_digit());
        if fraction.len() != unit.len() && ["l", "리터", "m2"].iter().any(|u| unit.starts_with(u)) {
            return false;
        }
    }
    if q.contains("단독주택") && q.contains("색상") && !text.contains("단독주택") {
        return false;
    }
    if !q.contains("봉투") || !["가격", "얼마", "금액", "비용"].iter().any(|k| q.contains(k)) {
        return true;
    }
    if tags.is_empty() || q.contains("음식물") || q.contains("특수") != tags.contains("special") {
        return false;
    }
    if q.contains("사업장") {
        return tags.contains("business");
    }
    !(q.contains("가정") || q.contains("생활폐기물용")) || tags.contains("home")
}

fn matches_conditions(query: &str, keys: &BTreeSet<String>, text: &str, tokens: &str) -> bool {
    if query.contains("봉투") || text.starts_with("일반규격봉투 가격") {
        if keys.iter().any(|k| k.ends_with('l') && !tokens.split_whitespace().any(|t| t == k)) {
            return false;
        }
    }
    let mut areas = keys.iter().filter(|k| k.ends_with("m2")).peekable();
    if !query.contains("에어컨") || areas.peek().is_none() {
        return true;
    }
    let Some((_, tail)) = text.split_once("에어컨 | ") else { return false };
    let condition = tail.split(" | ").next().unwrap_or("").replace('㎡', "m2");
    let row = terms(&condition);
    let mut qualifiers = ["이상", "미만", "초과", "이하"]
        .into_iter().filter(|k| keys.contains(*k)).peekable();
    areas.all(|a| row.contains(a)) && if qualifiers.peek().is_some() {
        qualifiers.all(|k| row.contains(k))
    } else {
        !row.contains("미만") && !row.contains("초과")
    }
}

fn render(query: &str, songpa: bool) -> String {
    let (district, other) = if songpa {
        ("송파구", "서대문구")
    } else {
        ("서대문구", "송파구")
    };
    if query.contains(other) {
        return format!(
            "<div class=empty>선택한 지역은 {district}입니다. 질문과 지역을 맞춰 주세요.</div>"
        );
    }
    let keys = terms(query);
    let compact: String = query.to_lowercase().split_whitespace().collect();
    let mut hits: Vec<_> = DOCS
        .iter()
        .filter(|d| d.1 == district && matches_scope(&compact, d.3, d.8) && matches_conditions(query, &keys, d.3, d.6))
        .filter_map(|d| {
            let score: usize =
                d.6.split_whitespace()
                    .filter(|k| keys.contains(*k))
                    .map(|k| {
                        if k.as_bytes()[0].is_ascii_digit() {
                            12
                        } else {
                            4
                        }
                    })
                    .sum::<usize>()
                    + d.7.split_whitespace().filter(|k| keys.contains(*k)).count();
            (score > 0).then_some((std::cmp::Reverse(score), d))
        })
        .collect();
    hits.sort_by_key(|item| item.0);
    hits.truncate(5);
    if hits.is_empty() {
        return format!("<div class=empty><b>{district} 표본에서 근거를 찾지 못했습니다.</b><br>두 글자 이상의 품목명으로 검색하거나 지역을 바꿔 보세요.</div>");
    }
    let mut html = format!(
        "<div class=summary><h2>검색 결과 <em>{}</em></h2><span>{district} · 관련도순</span></div>",
        hits.len()
    );
    for (i, (_, d)) in hits.iter().enumerate() {
        let open = if i == 0 { "open" } else { "" };
        let lines = esc(d.3);
        let text = if query.chars().count() >= 2 && query.chars().all(char::is_alphanumeric) {
            lines.replace(&esc(query), &format!("<mark>{}</mark>", esc(query)))
        } else {
            lines
        };
        write!(html,r#"<details {} data-id="{}"><summary><span class=num>0{}</span><span>{}</span><i></i></summary>
        <div class=excerpt><p>{}</p><div class=links><small>{} · {}</small><a href="{}" target="_blank" rel="noreferrer">법령 원문 ↗</a></div></div></details>"#,
        open,esc(d.0),i+1,esc(d.2),text,district,esc(d.4),esc(d.5)).unwrap();
    }
    html
}

// Single-threaded browser ABI. The browser copies output before the next call.
thread_local! {
    static INPUT: RefCell<[u8;4096]> = const {RefCell::new([0;4096])};
    static OUTPUT: RefCell<String> = const {RefCell::new(String::new())};
}
#[no_mangle]
pub extern "C" fn input() -> *mut u8 {
    INPUT.with(|b| b.as_ptr().cast())
}
#[no_mangle]
pub extern "C" fn search(len: usize, district: u32) -> usize {
    let result = INPUT.with(|b| {
        let b = b.borrow();
        let query = std::str::from_utf8(&b[..len.min(b.len())])
            .unwrap_or("")
            .trim();
        render(query, district == 1)
    });
    OUTPUT.with(|out| out.replace(result));
    OUTPUT.with(|out| out.borrow().len())
}
#[no_mangle]
pub extern "C" fn output() -> *const u8 {
    OUTPUT.with(|s| s.borrow().as_ptr())
}
