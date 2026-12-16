# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Offline by default. Requires the original 172536 runs.jsonl and info.json.
--run-local requires an idle, authorized Mac and runs only the selected comparisons.
"""
import argparse, json, time, statistics, math, http.client, hashlib, pathlib, fcntl, datetime, signal, sys
from collections import Counter
P=pathlib.Path
A='qwen3.5-122b:iq3-s'
B='qwen3.8:27b-q8_0'
C='qwen4:35b-a3b'
ids={A:'bdb0416eed22',B:'8f5fb6b71ea0',C:'c5c1a473cc3a'}
configs={'off512':(False,512),'default2048':(None,2048),'schema512':(False,512)}
schema=dict(type='object',properties=dict(id=dict(type='integer',minimum=-1,maximum=4),answer=dict(type='string')),required=['id','answer'],additionalProperties=False)
def payload(r,mode):
    think,limit=configs[mode]
    d=dict(model=r['model'],messages=[dict(role='user',content=r['p'])],stream=False,
           options=dict(temperature=0,num_ctx=4096,num_predict=limit))
    if think is not None:d['think']=think
    if mode=='schema512':d['format']=schema
    return d
def read(root):
    info=json.loads((root/'info.json').read_text())
    docs=info['docs']
    rows={}
    warm={}
    for m,h in ids.items():
        if not info['models'][m].removeprefix('sha256:').startswith(h):raise ValueError('ID mismatch')
    for line in (root/'runs.jsonl').read_text().splitlines():
        r=json.loads(line)
        m,s=r['model'],r['stage']
        if s=='warmup':
            warm[m]=r.get('error','recorded')
            continue
        if m not in (A,B) or s not in ('base','repair'):continue
        k=(m,s,r['i'])
        if k in rows or 'error' in r or len(r['d'])!=5 or not set(r['d'])<=set(docs):raise ValueError(k)
        rows[k]=r
    for i in range(12):
        for s in ('base','repair'):
            a,b=rows[A,s,i],rows[B,s,i]
            if any(a[f]!=b[f] for f in ('q','p','d','g')):raise ValueError('input mismatch')
    if len(rows)!=48:raise ValueError('unexpected rows')
    return rows,docs,warm
def grade(r,res,docs,ms):
    msg=res['message']
    raw=msg.get('content') or ''
    empty=not raw.strip()
    stop=res.get('done_reason')
    result=dict(ms=ms,stop=stop,tokens=res.get('eval_count'),load_ns=res.get('load_duration'),
        thinking_chars=len(msg.get('thinking') or ''),text=raw,empty=empty,success=False,
        format_error=True,cited=False,exact=False,empty_length=empty and stop=='length')
    try:
        obj=json.loads(raw)
        if not isinstance(obj,dict) or set(obj)!={'id','answer'}:return result
        j,a=obj['id'],obj['answer']
        if type(j)!=int or not -1<=j<5 or not isinstance(a,str) or (j==-1)!=(not a.strip()):return result
    except ValueError:return result
    exact=j>=0 and a==r['d'][j]
    result.update(format_error=False,cited=j>=0,exact=exact,success=(j==-1 and r['g']==-1) or
                  (exact and r['g']>=0 and a==docs[r['g']]))
    return result
def metrics(rows):
    t=sorted(r['ms'] for r in rows if r.get('success'))
    return dict(n=len(rows),success=len(t),errors=sum('error' in r for r in rows),
        **{k:sum(bool(r.get(k)) for r in rows) for k in ('empty_length','format_error','cited','exact')},
        success_p50_ms=statistics.median(t) if t else None,
        success_p95_ms=t[math.ceil(.95*len(t))-1] if t else None)
def compare(old,new):
    common=[i for i in new if old[i]['success'] and new[i].get('success')]
    return dict(previous=metrics([old[i] for i in new]),current=metrics(list(new.values())),
        recovered=[i for i,r in new.items() if r.get('success') and not old[i]['success']],
        regressed=[i for i,r in new.items() if old[i]['success'] and not r.get('success')],
        matched_success=len(common),median_paired_delta_ms=statistics.median([new[i]['ms']-old[i]['ms'] for i in common]) if common else None)
def api(path,data=None):
    conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=150)
    try:
        conn.request('GET' if data is None else 'POST','/api/'+path,None if data is None else json.dumps(data),{'Content-Type':'application/json'})
        res=conn.getresponse()
        if res.status!=200:raise RuntimeError(str(res.status)+' '+res.read(600).decode(errors='replace'))
        return json.load(res)
    finally:conn.close()
def trial(m,s,i,mode,r,docs):
    p=payload(r,mode)
    start=time.monotonic()
    res=api('chat',p)
    ms=round((time.monotonic()-start)*1000,2)
    if res.get('model')!=m:raise ValueError('served model mismatch')
    return grade(r,res,docs,ms)
def log35(lines):
    return [line.strip()[:500] for line in lines if 'unsupported architecture: Qwen4MoeForConditionalGeneration' in line and 'mlx runner failed' in line]
def stamp():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
def save(f,**event):
    print(json.dumps(dict(tag='#execute',kst=stamp().isoformat(),**event),ensure_ascii=False),file=f,flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=P)
    parser.add_argument('--run-local',action='store_true')
    parser.add_argument('--full',action='store_true',help='expand off512 to all rows')
    parser.add_argument('--log',type=P,default=P.home()/'.ollama/logs/server.log')
    args=parser.parse_args()
    rows,docs,warm=read(args.root)
    old={}
    for (m,s,i),r in rows.items():
        rec=grade(r,dict(message=dict(content=r['text']),done_reason=r.get('stop')),docs,r['ms'])
        if rec['success']!=r['success']:raise ValueError('baseline mismatch')
        old.setdefault((m,s),{})[i]=rec
    for m in (A,B):
        for s in ('base','repair'):print(m,s,metrics(list(old[m,s].values())))
    print(C,warm.get(C,'missing'))
    if args.log.is_file():
        with args.log.open(errors='replace') as f:print('MLX evidence',log35(f)[-2:])
    if not args.run_local:return
    if sys.platform!='darwin':raise SystemExit('Mac only')
    end=datetime.datetime.fromisoformat('2026-12-15T08:30:00+09:00')
    left=min(2250,int((end-stamp()).total_seconds())-5)
    if left<160:raise SystemExit('Execution window closed')
    signal.alarm(left)
    fingerprint=hashlib.sha256((args.root/'runs.jsonl').read_bytes()).hexdigest()
    out=args.root.resolve().parent/'bunri-followup-172536'
    out.mkdir(exist_ok=True)
    with (out/'execute.jsonl').open('a+',encoding='utf8') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        f.seek(0)
        prior=[json.loads(x) for x in f]
        if any(x['source']!=fingerprint for x in prior):raise ValueError('source changed')
        def record(**kwargs):save(f,source=fingerprint,**kwargs)
        done={x['key']:x['result'] for x in prior if 'result' in x}
        if any(x.get('key') not in done for x in prior if x.get('event')=='start'):
            raise SystemExit('Unfinished attempt. Inspect execute.jsonl first.')
        until=time.monotonic()+left-155
        record(event='preflight')
        tags={r['name']:r for r in api('tags')['models']}
        if api('ps')['models']:raise SystemExit('Model resident. No inference started.')
        for m in (A,B):
            if not tags[m]['digest'].removeprefix('sha256:').startswith(ids[m]):raise ValueError('ID mismatch')
            meta=api('show',dict(model=m))
            if meta.get('remote_host') or meta.get('remote_model'):raise ValueError('nonlocal')
            warmed=False
            for mode in configs:
                if m==B and mode!='off512':continue
                for s in ('base','repair'):
                    indices=range(12) if args.full and mode=='off512' else ([6] if m==B else [0,4,6])
                    for i in indices:
                        k=f'{m}/{mode}/{s}/{i}'
                        if k in done:continue
                        if time.monotonic()>until:raise SystemExit('Time checkpoint')
                        if not warmed:
                            record(event='warmup',model=m)
                            try:api('chat',dict(model=m,stream=False,think=False,messages=[dict(role='user',content='안녕 한 단어로 답해')],options=dict(temperature=0,num_ctx=4096,num_predict=512)))
                            except Exception as exc:
                                record(event='warmup_error',model=m,error=str(exc)[:600])
                                raise
                            warmed=True
                        if time.monotonic()>until:raise SystemExit('Time checkpoint')
                        record(event='start',key=k)
                        print('#execute',k,flush=True)
                        try:result=trial(m,s,i,mode,rows[m,s,i],docs)
                        except Exception as exc:
                            result=dict(error=str(exc)[:600],success=False)
                        record(event='finish',key=k,result=result)
                        done[k]=result
                        if 'error' in result:raise SystemExit(result['error'])
                    group={i:done[f'{m}/{mode}/{s}/{i}'] for i in indices}
                    report=compare(old[m,s],group)
                    record(event='summary',model=m,stage=s,mode=mode,report=report)
                    print(m,s,mode,report)
        record(event='complete',excluded=C)
if __name__=='__main__':main()
