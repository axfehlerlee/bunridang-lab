# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Python 3.9+. Local by default. --frontier MODEL runs only paid OpenAI calls.
Synthetic fixture from the prior pilot. Never executes model-supplied tools."""
import argparse,json,os,platform,statistics,time,urllib.request,urllib.error,math
from pathlib import Path
MODELS={'qwen3.8:27b-q8_0':'8f5fb6b71ea0','qwen4:35b-a3b':'c5c1a473cc3a','qwen3.5-122b:iq3-s':'bdb0416eed22'}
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
HOST='http://127.0.0.1:11434'
tool={'type':'function','function':{'name':'lookup','description':'가상 자료에서 질문 검색','parameters':{'type':'object','properties':{'query':{'type':'string'}},'required':['query'],'additionalProperties':False}}}
def http(url,data=None,headers=None):
 req=urllib.request.Request(url,None if data is None else dump(data).encode(),{'Content-Type':'application/json',**(headers or {})})
 with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=600) as r:
  return json.load(r)
def call(m,p,remote,use_tool=False):
 args=dict(model=m,messages=[dict(role='user',content=p)],stream=False)
 if use_tool:args['tools']=[tool]
 start=time.monotonic()
 if remote:
  result=http('https://api.openai.com/v1/chat/completions',dict(**args,max_completion_tokens=512,temperature=0,store=False),{'Authorization':'Bearer '+os.environ['OPENAI_API_KEY']})
  c=result['choices'][0]
  msg,stop=c['message'],c['finish_reason']
 else:
  result=http(HOST+'/api/chat',dict(**args,options=dict(temperature=0,num_predict=512,num_ctx=4096)))
  msg,stop=result['message'],result.get('done_reason')
 return dict(ms=round((time.monotonic()-start)*1000,2),text=msg.get('content') or '',calls=msg.get('tool_calls') or [],stop=stop,load_ns=result.get('load_duration'),tokens=result.get('eval_count'),served=result.get('model'))
def grade(row):
 raw=row['text'].strip()
 if row['stage']=='tool':
  try:
   calls=row['calls']
   if len(calls)!=1:raise ValueError()
   f=calls[0]['function']
   a=f['arguments']
   if isinstance(a,str):a=json.loads(a)
   ok=f['name']=='lookup' and a=={'query':row['q']}
  except (ValueError,KeyError,TypeError):ok=False
  return dict(success=ok,tool_error=not ok)
 try:
  obj=json.loads(raw)
  if not isinstance(obj,dict) or set(obj)!={'id','answer'}:raise ValueError()
  j,a=obj['id'],obj['answer']
  if type(j)!=int or not -1<=j<5 or not isinstance(a,str) or (j==-1)!=(not a.strip()):raise ValueError()
 except (ValueError,TypeError):return dict(success=False,format_error=True)
 match=j>=0 and a==row['d'][j]
 return dict(format_error=False,cited=j>=0,exact=match,success=(j==-1 and row['g']==-1) or (match and row['g']>=0 and a==docs[row['g']]))
def summary(rows):
 times=sorted(r['ms'] for r in rows if 'ms' in r)
 s=dict(attempts=len(rows),request_errors=len(rows)-len(times))
 for key in ['success','format_error','tool_error','cited','exact']:
  if any(key in r for r in rows):s[key]=sum(bool(r.get(key)) for r in rows)
 if times:s.update(p50_ms=statistics.median(times),p95_ms=times[math.ceil(.95*len(times))-1])
 return s
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--frontier',help='Paid OpenAI model ID, runs separately')
 parser.add_argument('--check',action='store_true')
 args=parser.parse_args()
 remote=bool(args.frontier)
 if remote:
  if not os.getenv('OPENAI_API_KEY'):raise SystemExit('OPENAI_API_KEY required')
  models={args.frontier:None}
 else:
  tags={x['name']:x['digest'] for x in http(HOST+'/api/tags')['models']}
  models={}
  for m,prefix in MODELS.items():
   digest=tags.get(m,'').removeprefix('sha256:')
   if not digest.startswith(prefix):raise SystemExit('태그 또는 ID 불일치 '+m)
   show=http(HOST+'/api/show',{'model':m})
   if show.get('remote_model') or show.get('remote_host'):raise SystemExit('외부 모델 '+m)
   print(m,digest[:12],show.get('capabilities'),show.get('details',{}).get('quantization_level'))
   models[m]=digest
 if args.check:return
 out=Path('bunri-'+time.strftime('%Y%m%d-%H%M%S'))
 out.mkdir()
 print(out,flush=True)
 (out/'info.json').write_text(dump(dict(models=models,platform=platform.platform(),docs=docs)),encoding='utf8')
 with (out/'runs.jsonl').open('x',encoding='utf8') as log:
  def save(r):
   print(dump(r),file=log,flush=True)
  for m in models:
   print('준비',m,flush=True)
   try:save(dict(model=m,stage='warmup',**call(m,'안녕 한 단어로 답해',remote)))
   except Exception as e:
    print(m,str(e));save(dict(model=m,stage='warmup',error=str(e)));continue
   for stage in ['base','repair','tool']:
    rows=[]
    for i,(q,g) in enumerate(cases):
     d=prepare(q)
     p=prompt(q,d,False)
     if stage=='repair':p+='\n지역·주택·품목·질문 조건을 모두 확인하세요. 아파트는 공동주택, 폐지는 종이입니다. 일치하지 않으면 id -1과 빈 문자열로 답하세요. 일치하면 번호를 제외한 문장을 마침표까지 그대로 복사하세요. JSON 밖에는 쓰지 마세요.'
     if stage=='tool':p='lookup을 정확히 한 번 호출하세요. query에 다음 질문 원문을 그대로 넣으세요.\n'+q
     r=dict(model=m,stage=stage,i=i,q=q,g=g,d=d,p=p)
     try:
      r.update(call(m,p,remote,stage=='tool'))
      r.update(grade(r))
     except Exception as e:r.update(error=str(e),success=False)
     rows.append(r);save(r)
     print(m,stage,i+1,r.get('error',''),flush=True)
     if len(rows)>=2 and all('error' in x for x in rows[-2:]):break
    s=dict(model=m,stage=stage,**summary(rows))
    print(s)
    with (out/'summary.jsonl').open('a',encoding='utf8') as f:print(dump(s),file=f)
if __name__=='__main__':main()
