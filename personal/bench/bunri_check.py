"""Read-only Mac mini 172536 reconciliation. Python 3.9+."""
import json, hashlib, statistics, math, sys
from pathlib import Path
NOTICE = """© axfehlerlee
상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com"""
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
def fixture(i,stage):
     q,g=cases[i]
     d=prepare(q)
     p=prompt(q,d,False)
     if stage=='repair':p+='\n지역·주택·품목·질문 조건을 모두 확인하세요. 아파트는 공동주택, 폐지는 종이입니다. 일치하지 않으면 id -1과 빈 문자열로 답하세요. 일치하면 번호를 제외한 문장을 마침표까지 그대로 복사하세요. JSON 밖에는 쓰지 마세요.'
     if stage=='tool':p='lookup을 정확히 한 번 호출하세요. query에 다음 질문 원문을 그대로 넣으세요.\n'+q
     return dict(q=q,d=d,g=g,p=p,i=i,stage=stage)

B,C,A=MODELS
SOURCE='3df057790107307f3e1eefe51f851bcd8094dedca30840b455c02e068f5cc7ed'
def require(condition,why):
    if not condition: raise ValueError(why)

def snapshot(path):
    raw=path.read_bytes()
    require(raw and raw.endswith(b'\n'),f'Empty or partial file: {path.name}')
    return raw, [json.loads(line) for line in raw.splitlines()]

def outcome(row,base):
    if 'error' in row:
        return dict(error=True,success=False)
    require(isinstance(row.get('text'),str),'missing text')
    ms=row.get('ms')
    require(type(ms) in (int,float) and math.isfinite(ms) and ms>=0,'invalid ms')
    result=grade(dict(base,text=row['text'],calls=row.get('calls',[])))
    require(result['success'] is row.get('success'),'stored verdict disagrees with original grader')
    result.update(ms=ms,empty_length=not row['text'].strip() and row.get('stop')=='length')
    return result

def aggregate(group):
    ms=sorted(r['ms'] for r in group.values() if r['success'])
    return dict(attempts=len(group),success=len(ms) if group else None,
                missing=sorted(set(range(12))-group.keys()),
                **{f:sum(bool(r.get(f)) for r in group.values()) for f in
                   ['error','empty_length','format_error','cited','exact','tool_error']},
                p50_ms=statistics.median(ms) if ms else None,
                p95_ms=ms[math.ceil(len(ms)*.95)-1] if ms else None)

def audit(root,expected=SOURCE):
    initial=root/'bunri-20261214-172536'
    raw,rows=snapshot(initial/'runs.jsonl')
    digest=hashlib.sha256(raw).hexdigest()
    require(digest==expected,'172536 original hash mismatch')
    info=json.loads((initial/'info.json').read_text(encoding='utf8'))
    require(info['docs']==docs,'document mismatch')
    for m,h in MODELS.items():
        require(info['models'][m].removeprefix('sha256:').startswith(h),'model id mismatch')
    source={}
    warm={}
    groups={(m,'original',s):{} for m in MODELS for s in ('base','repair','tool')}
    for r in rows:
        m,s=r['model'],r['stage']
        require(m in MODELS,'unknown model')
        if s=='warmup':
            require(m not in warm,'duplicate warmup')
            warm[m]='error' if 'error' in r else 'recorded'
            continue
        i=r['i']
        require(type(i) is int and i in range(12) and (m,'original',s) in groups,'invalid case')
        k=m,s,i
        require(k not in source,'duplicate case')
        require(all(r.get(f)==v for f,v in fixture(i,s).items()),'input mismatch')
        source[k]=r
        groups[m,'original',s][i]=outcome(r,r)
    path=root/'bunri-followup-172536/execute.jsonl'
    follow,events=snapshot(path)
    pending=set()
    done=set()
    for e in events:
        require(e['source']==digest and e['tag']=='#execute','wrong source')
        action=e['event']
        if action in ('summary','complete','warmup','warmup_error','preflight'):continue
        require(action in ('start','finish'),'unknown event')
        k=e['key']
        m,mode,s,num=k.split('/')
        i=int(num)
        require(str(i)==num and (m,s,i) in source and s in ('base','repair') and
                (mode in ('off512','default2048','schema512') if m==A else m==B and mode=='off512'),
                'unexpected key')
        if action=='start':
            require(k not in pending|done,'duplicate start')
            pending.add(k)
        else:
            require(k in pending,'unmatched finish')
            pending.remove(k)
            done.add(k)
            groups.setdefault((m,mode,s),{})[i]=outcome(e['result'],source[m,s,i])
    paired={}
    for s in ('base','repair'):
        a,b=[groups.get((m,'off512',s),{}) for m in (A,B)]
        common=sorted(a.keys() & b.keys())
        good=[i for i in common if a[i]['success'] and b[i]['success']]
        delta=[a[i]['ms']-b[i]['ms'] for i in good]
        paired[s]=dict(ids=common,both_success=good,
                       success_122=sum(a[i]['success'] for i in common) if common else None,
                       success_27=sum(b[i]['success'] for i in common) if common else None,
                       median_122_minus_27_ms=statistics.median(delta) if delta else None)
    required={f'{m}/{mode}/{s}/{i}' for m in (A,B)
              for mode in (('off512','default2048','schema512') if m==A else ('off512',))
              for s in ('base','repair') for i in ((0,4,6) if m==A else (6,))}
    require(path.read_bytes()==follow,'log changed while reading')
    return dict(notice=NOTICE,source=digest,follow_sha256=hashlib.sha256(follow).hexdigest(),
                warmup=warm,last_event=events[-1]['event'],pending=sorted(pending),
                pilot_missing=sorted(required-done),groups={'/'.join(k):aggregate(v) for k,v in groups.items()},
                matched_off512=paired,
                exclusions='default2048 vs off512: 복수 설정 변경으로 효과 귀속 불가. schema512는 형식 제약 차이로 제외. 기본 Thinking은 미확인.',
                scope='원본 해시와 입력 및 후속 이벤트 키 기준. 후속 실제 요청 본문과 동시 부하는 미기록.')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path,nargs='?',default=Path.home()/'Downloads')
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args()
    try:
        data=audit(args.root)
    except (OSError,ValueError,KeyError,TypeError) as e:
        sys.exit('검증 중지: '+str(e))
    if args.json:
        print(json.dumps(data,ensure_ascii=False,indent=2))
    else:
        print(NOTICE)
        print('last:',data['last_event'],'pending:',len(data['pending']),'pilot missing:',len(data['pilot_missing']))
        for k,v in data['groups'].items():
            if '/original/' not in k:
                print(k,v['success'],'/',v['attempts'],'empty',v['empty_length'],'errors',v['error'],'p50_ms',v['p50_ms'])
        for s,g in data['matched_off512'].items():print('off512',s,g)
        print(data['exclusions'])
