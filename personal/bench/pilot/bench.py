# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import json,time,sys,statistics,os,urllib.request,hashlib
docs=['가구 공동주택 종이 수거함은 파란색이다.','나구 공동주택 종이 수거함은 녹색이다.','가구 단독주택 종이 배출일은 목요일이다.','나구 대형폐기물은 온라인 신고 후 배출한다.','가구 대형폐기물은 방문 신고 후 배출한다.','나구 단독주택 종이 배출일은 화요일이다.']
cases=[('가구 공동주택 종이 수거함 색은?',0),('나구 아파트 폐지함 색깔은?',1),('가구 단독주택 종이 언제 버려?',2),('나구 대형폐기물 신고 방법은?',3),('가구 종이 수거함 가격은?',-1),('다구 대형폐기물 신고 방법은?',-1),('가구 큰 쓰레기 신고 방법은?',4),('나구 단독주택 폐지 내놓는 요일은?',5),('나구 공동주택 종이함 색은?',1),('가구 아파트 종이함은 녹색이야?',0),('나구 대형폐기물 수수료는?',-1),('가구 단독주택 유리 배출일은?',-1)]
def pairs(s):
 s=''.join(s.split())
 return set(zip(s,s[1:]))
def prepare(q):
 ids=sorted(range(len(docs)),key=lambda i:-len(pairs(q)&pairs(docs[i])))[:5]
 return [docs[i] for i in ids]
def prompt(q,d,fix):
 if fix:
  return '질문과 지역, 주택 유형, 품목, 묻는 정보가 모두 일치하는 문장 하나를 고르세요. 아파트=공동주택, 폐지=종이, 큰 쓰레기=대형폐기물. 가격과 색은 다릅니다. 답이 없으면 -1. 숫자 하나만 출력하세요.\n'+'\n'.join(f'{i}. {s}' for i,s in enumerate(d))+'\n질문: '+q+'\n번호:'
 return '가상 자료만 사용한다. 질문에 답하는 근거 한 개의 번호와 원문을 JSON으로만 출력한다. 답이 없으면 {"id":-1,"answer":""}. 형식 {"id":0,"answer":"원문"}\n'+'\n'.join(f'{i}. {s}' for i,s in enumerate(d))+'\n질문: '+q
def dump(x):return json.dumps(x,ensure_ascii=False)
mode=sys.argv[1]
fix='fix' in mode
remote='api' in mode
if remote:model=os.environ['FRONTIER_MODEL']
else:
 from llama_cpp import Llama
 model='Qwen2.5-0.5B-Instruct-Q4_K_M'
 llm=Llama(model_path='q.gguf',n_ctx=2048,n_threads=4,n_threads_batch=4,verbose=False,seed=42)
def call(p):
 args=dict(messages=[dict(role='user',content=p)],temperature=0,max_tokens=90)
 if remote:
  req=urllib.request.Request('https://api.openai.com/v1/chat/completions',json.dumps(dict(args,model=model,store=False)).encode(),{'Authorization':'Bearer '+os.environ['OPENAI_API_KEY'],'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=60) as r:res=json.load(r)
 else:
  if 'bound' in mode:
   from llama_cpp import LlamaGrammar
   args['grammar']=LlamaGrammar.from_string('root ::= "-1" | [0-4]',verbose=False)
  llm.reset()
  res=llm.create_chat_completion(**args)
 c=res['choices'][0]
 return c['message']['content'],c['finish_reason']
call('안녕 한 단어로 답해')
with open(mode+'.jsonl','x') as out:
 for i,(q,g) in enumerate(cases):
  d=prepare(q)
  p=prompt(q,d,fix)
  start=time.perf_counter()
  raw,finish=call(p)
  ms=round((time.perf_counter()-start)*1000,1)
  row=dict(i=i,q=q,g=g,d=d,p=p,model=model,ms=ms,raw=raw,finish=finish)
  print(dump(row),file=out,flush=True)
  print(i,ms,raw[:100],flush=True)
