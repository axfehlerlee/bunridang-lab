# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import json,statistics,sys,math,re,csv
from pathlib import Path
docs=['가구 공동주택 종이 수거함은 파란색이다.','나구 공동주택 종이 수거함은 녹색이다.','가구 단독주택 종이 배출일은 목요일이다.','나구 대형폐기물은 온라인 신고 후 배출한다.','가구 대형폐기물은 방문 신고 후 배출한다.','나구 단독주택 종이 배출일은 화요일이다.']
for mode in sys.argv[1:]:
 rows=list(map(json.loads,open(mode+'.jsonl')))
 assert [r['i'] for r in rows]==list(range(12))
 ref=list(map(json.loads,open(('fix' if 'fix' in mode else 'base')+'.jsonl')))
 out=[]
 for r,b in zip(rows,ref):
  assert all(r[k]==b[k] for k in ['q','g','d','p'])
  d,g=r['d'],r['g']
  gold=docs[g] if g>=0 else ''
  raw=r['raw'].strip()
  try:
   if 'fix' in mode:
    assert re.fullmatch('-1|[0-4]',raw)
    j=int(raw)
    a=d[j] if j>=0 else ''
   else:
    obj=json.loads(raw)
    assert set(obj)=={'id','answer'}
    j,a=obj['id'],obj['answer']
    assert type(j)==int and -1<=j<5 and isinstance(a,str) and (j==-1)==(not a.strip())
  except (AssertionError,ValueError,TypeError):
   j,a=None,''
  cited=j!=None and j>=0
  exact=cited and a==d[j]
  ok=(exact and a==gold) or (g==-1 and j==-1)
  out.append(dict(i=r['i'],ms=r['ms'],hit=int(gold in d) if gold else '',format_error=int(j==None),id=j,answer=a,cited=int(cited),exact=int(exact),success=int(ok),abstain_ok=int(g==-1 and ok),wrong_doc=int(cited and d[j]!=gold)))
 with open(mode+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
 times=sorted(x['ms'] for x in out)
 print(mode,statistics.median(times),times[math.ceil(.95*len(times))-1],{k:sum(x[k] or 0 for x in out) for k in ['hit','format_error','cited','exact','success','abstain_ok','wrong_doc']})
