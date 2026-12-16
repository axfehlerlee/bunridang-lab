# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Build a private, standalone HTML copy of the evidence browser."""
import json
from pathlib import Path
from bunri import corpus, body, price_tags
from web import page

SCRIPT = r"""
const form=document.querySelector("form"), box=document.getElementById("hits");
function terms(t){
  const s=t.normalize('NFKC').toLowerCase().replace(/(\d)\s+m2/g,'$1m2').replace(/송파구|서대문구/g,'').replace(/(\d+)\s*(리터|ℓ|l)/g,'$1l');
  return new Set([...Array.from(s.matchAll(/(?=([가-힣]{2}))/g),m=>m[1]),...s.matchAll(/\d+(?:m2|l)?/g)].map(x=>typeof x==='string'?x:x[0]));
}
function find(q,d){
  if(['서대문구','송파구'].some(x=>x!==d && q.includes(x)))return [];
  const words=terms(q);
  const areas=[...words].filter(w=>w.endsWith("m2"));
  const qualifiers=["이상","미만","초과","이하"].filter(k=>words.has(k));
  const compact=q.replace(/\s/g,"");
  function matchesScope({body,tags}){
    if(/\d\.\d+(?:l|리터|m2)/i.test(compact.normalize("NFKC")))return false;
    if(compact.includes("단독주택")&&compact.includes("색상")&&!body.includes("단독주택"))return false;
    if(!compact.includes("봉투")||!/가격|얼마|금액|비용/.test(compact))return true;
    if(!tags.length||compact.includes("음식물")||compact.includes("특수")!==tags.includes("special"))return false;
    if(compact.includes("사업장"))return tags.includes("business");
    return !/가정|생활폐기물용/.test(compact)||tags.includes("home");
  }
  function matchesConditions(text){
    if((q.includes("봉투")||text.startsWith("일반규격봉투 가격")) && [...words].some(w=>w.endsWith("l")&&!terms(text).has(w)))return false;
    if(!areas.length || !q.includes("에어컨"))return true;
    const keys=terms((text.split("에어컨 | ")[1]||"").split(" | ")[0]);
    return areas.every(a=>keys.has(a)) && (qualifiers.length?qualifiers.every(k=>keys.has(k)):!keys.has("미만")&&!keys.has("초과"));
  }
  return docs.filter(row=>row.district===d && matchesScope(row) && matchesConditions(row.body)).map(row=>{
    const b=terms(row.body),t=terms(row.title);
    const score=[...words].reduce((v,k)=>v+(b.has(k)?(/^\d/.test(k)?3:1):0)+(t.has(k)?.25:0),0);
    return {row,score};
  }).filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,5);
}
function render(){
  const q=form.elements.q.value,d=form.elements.district.value;
  box.replaceChildren();
  const hits=find(q,d);
  if(!hits.length)box.textContent='관련 근거가 없습니다. 지역과 검색어를 확인하세요.';
  hits.forEach(({row},i)=>{
    const card=document.createElement('article');
    for(const [tag,text] of [['small','0'+(i+1)+' · '+d+' · '+row.source_location],['h2',row.title],['p',row.body],['a','원문 보기 ↗']]){
      const el=document.createElement(tag);
      el.textContent=text;
      if(tag==='a'){el.href=row.source_url;el.rel='noreferrer';el.target='_blank';}
      card.append(el);
    }
    box.append(card);
  });
}
form.addEventListener('submit',e=>{e.preventDefault();render()});
document.querySelectorAll('main>a').forEach(a=>a.addEventListener('click',e=>{
  e.preventDefault();
  const params=new URLSearchParams(a.search);
  form.elements.q.value=params.get('q');
  form.elements.district.value=params.get('district');
  render();
}));
"""


def build():
    items = {}
    for row in corpus():
        if not row["source_url"].startswith(("https://www.law.go.kr/", "http://www.law.go.kr/")):
            raise ValueError("unexpected source")
        items[row["chunk_id"]] = dict(body=body(row), tags=price_tags(body(row)), **{k:row[k] for k in
            ("district","source_location","title","source_url")})
    data=json.dumps([items[k] for k in sorted(items)],ensure_ascii=False).replace("<","\\u003c")
    return page().replace("<footer>",'<section id="hits" aria-live="polite"></section><footer>').replace(
        "</html>", "<script>const docs="+data+";"+SCRIPT+"</script></html>")


if __name__=="__main__":
    with Path("bunridang.html").open("x",encoding="utf-8") as out:
        out.write(build())
