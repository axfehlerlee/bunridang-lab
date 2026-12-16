# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Offline only. python3 audit.py /path/to/runs.jsonl > new-report.json"""
import json, math, statistics, sys
from collections import Counter

def reason(r):
    if 'error' in r:
        return 'exception_after_response' if 'ms' in r else 'request_exception'
    if r['success']:
        return 'success'
    if r['stage']=='tool':
        calls=r.get('calls') or []
        if len(calls)!=1:
            return 'missing_call' if not calls else 'multiple_calls'
        try:
            return 'wrong_name' if calls[0]['function']['name']!='lookup' else 'invalid_arguments'
        except (KeyError,TypeError):
            return 'invalid_call'
    if not r.get('format_error'):
        return 'answer_mismatch'
    text=r.get('text','').strip()
    if not text:
        return 'empty'
    if text.startswith('```'):
        return 'code_fence'
    try:
        obj=json.loads(text)
    except ValueError:
        return 'invalid_json'
    if not isinstance(obj,dict) or set(obj)!={'id','answer'}:
        return 'keys_or_type'
    if type(obj['id'])!=int or not 0<=obj['id']+1<=5:
        return 'invalid_id'
    if not isinstance(obj['answer'],str):
        return 'invalid_answer_type'
    return 'inconsistent_abstention'

def audit(lines):
    groups={}
    for line_no,line in enumerate(lines,1):
        try:
            r=json.loads(line)
            m,s=r['model'],r['stage']
            group=groups.setdefault(m,dict(warmup={},base={},repair={},tool={}))
            i=0 if s=='warmup' else r['i']
            if type(i)!=int or not 0<=i<12 or i in group[s]:
                raise ValueError('duplicate or invalid index')
            if s!='warmup' and type(r['success'])!=bool:
                raise ValueError('missing verdict')
            group[s][i]=r
        except (ValueError,KeyError,TypeError) as e:
            raise ValueError(f'invalid log line {line_no}: {e}') from e
    if not groups:
        raise ValueError('empty log')
    result={}
    for m,g in groups.items():
        warm=g['warmup'].get(0)
        out=result[m]={'warmup':'missing' if not warm else 'error' if 'error' in warm else 'recorded'}
        for stage in ('base','repair','tool'):
            rows=g[stage]
            labels={i:reason(r) for i,r in rows.items()}
            times=sorted(rows[i]['ms'] for i,v in labels.items() if v=='success')
            if any(type(t) not in (int,float) or not math.isfinite(t) or t<0 for t in times):
                raise ValueError('invalid successful latency')
            out[stage]=dict(attempts=len(rows),missing=sorted(set(range(12))-rows.keys()),
                success=len(times) if rows else None,failures={i:v for i,v in labels.items() if v!='success'},
                counts=dict(Counter(labels.values())),success_p50_ms=statistics.median(times) if times else None,
                success_p95_ms=times[math.ceil(.95*len(times))-1] if times else None)
        paired=[i for i in sorted(g['base'].keys() & g['repair'].keys())
                if all(k in g['base'][i] and g['base'][i][k]==g['repair'][i].get(k) for k in ('q','d','g'))]
        out['paired']=dict(n=len(paired),regressions=[i for i in paired if g['base'][i]['success'] and not g['repair'][i]['success']],
                           recoveries=[i for i in paired if not g['base'][i]['success'] and g['repair'][i]['success']])
    return result

if __name__=='__main__':
    with open(sys.argv[1],encoding='utf8') as f:
        print(json.dumps(audit(f),indent=2,allow_nan=False))
