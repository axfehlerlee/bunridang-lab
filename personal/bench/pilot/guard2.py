# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
# Post-hoc prototype. Fail closed unless one row meets every requested condition.
import json,re,sys,time,statistics
def terms(s):
 for a,b in [('아파트','공동주택'),('폐지','종이'),('큰 쓰레기','대형폐기물'),('언제','요일'),('가격','수수료')]:
  s=s.replace(a,b)
 return set(re.findall(r'^[가-힣]구|공동주택|단독주택|종이|유리|대형폐기물|요일|색|신고|수수료',s))
def guard(q,d,raw):
 if re.search("아닌|위치|비용",q):return "-1"
 required=terms(q)
 matches=[i for i,s in enumerate(d) if required and required<=terms(s)]
 if len(matches)!=1:return '-1'
 return raw if raw.strip()==str(matches[0]) else str(matches[0])
if __name__=="__main__":
 source=sys.argv[1]
 with open(source+'guard.jsonl','x') as f:
  for r in map(json.loads,open(source+'.jsonl')):
   r['original']=r['raw']
   start=time.perf_counter()
   r['raw']=guard(r['q'],r['d'],r['raw'])
   r['guard_ms']=(time.perf_counter()-start)*1000
   print(json.dumps(r,ensure_ascii=False),file=f)
