// © axfehlerlee
// 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
const sessionToken='__LOCAL_TOKEN__';
const connected=location.hostname==='127.0.0.1' && !sessionToken.startsWith('__');
const ai=byId('ai'), answer=byId('answer'), model=byId('model'), dev=byId('dev');
let version=0, attempts=0, successes=0, busy=false;
function items(){
  return q.value.split(/[,，、\n]|(?:이랑|랑)\s+|\s+및\s+/u).map(s=>s.trim()).filter(Boolean);
}
function node(tag,text,parent){
  const el=document.createElement(tag);
  el.textContent=text; parent.append(el); return el;
}
function clearAnswer(){
  version++;
  answer.replaceChildren();
  if(!busy)ai.disabled=!q.value.trim();
}
q.addEventListener('input',clearAnswer);
model.onchange=clearAnswer;
const messages={
  insufficient:'이 표본만으로는 답을 확인할 수 없습니다.',
  invalid_input:'품목을 두 글자 이상 입력하세요.',
  district_conflict:'선택한 구와 질문의 지역이 다릅니다.',
  context_limit:'자료가 길어 원문 확인이 필요합니다.',
  model_id:'등록된 모델 또는 버전이 일치하지 않습니다.',
  other_model_loaded:'다른 모델이 메모리에 있어 요청을 보류했습니다.',
  unavailable:'Ollama에 연결하지 못했습니다.',
  invalid_source:'후보에 없는 출처를 선택해 답변을 차단했습니다.',
  unsupported_architecture:'실행기가 지원하지 않는 모델입니다.',
  incompatible:'로컬 답변에 사용할 수 없는 모델입니다.',
  length:'생성 한도에 도달했습니다. 검색 근거를 확인하세요.',
  busy:'다른 요청을 처리하고 있습니다.'
};
if(connected){
  byId('controls').hidden=false;
  const quit=node("button","이 앱 종료",byId('controls'));
  quit.style.cssText="font-size:13px;color:#52655c;text-decoration:underline";
  quit.onclick=async()=>{
    if(busy || !confirm("분리당 로컬 서버를 종료할까요? Ollama는 그대로 둡니다."))return;
    await fetch('/shutdown',{method:'POST',headers:{'Content-Type':'application/json','X-Bunri':sessionToken},body:'{}'});
    byId('controls').hidden=true; clearAnswer(); byId('status').textContent="로컬 서버 종료 · 검색 가능";
  };
  ai.onclick=async()=>{
    if(busy)return;
    byId("form").requestSubmit();
    const current=version, parts=items(), label=model.value;
    if(!parts.length || parts.length>4){answer.textContent='한 번에 1~4개 품목을 입력하세요.';return}
    if(q.value.includes(district.selectedIndex?'서대문구':'송파구')){
      answer.textContent=messages.district_conflict;return;
    }
    busy=true; ai.disabled=true;
    try{
      for(const part of parts){
        if(version!==current)break;
        const card=node('article','',answer);
        node('strong',part,card);
        const state=node('p','근거를 찾고 있습니다…',card);
        let data;
        try{
          const r=await fetch('/select',{method:'POST',headers:{'Content-Type':'application/json','X-Bunri':sessionToken},
            body:JSON.stringify({q:part,district:district.value,label})});
          data=r.ok?await r.json():{reason:r.status===409?'busy':'unavailable'};
        }catch{data={reason:'unavailable'}}
        if(version!==current)break;
        attempts++;
        const ok=['selected','direct'].includes(data.reason);
        if(ok){
          successes++;
          state.textContent=data.text;
          node('small',(data.reason==='direct'?'직접 발췌':label+' 선택 원문')+' · '+data.location+'　',card);
          const link=node('a','법령 원문 ↗',card);link.href=data.url;link.target='_blank';link.rel='noreferrer';
        }else state.textContent=messages[data.reason]||'출력을 검증하지 못했습니다. 아래 검색 후보를 확인하세요.';
        node('small',data.reason+' · '+(data.elapsed_ms??'—')+' ms · '+(data.trace||[]).map(t=>t.model+' '+t.tokens+'/'+t.limit+' 토큰 '+t.stop).join(' → '),dev);
        byId('stats').textContent='이 화면에서 근거 반환 '+successes+' / 요청 '+attempts+'건 · 정답률은 별도 평가';
      }
    }finally{busy=false;ai.disabled=!q.value.trim()}
  };
}
