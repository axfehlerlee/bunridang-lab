# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Compare two normalized JSON lists. No model calls or log reconstruction."""
import json
import math
import statistics
import sys

NOTICE = """© axfehlerlee
상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com"""
REQUIRED = {'num_predict', 'think', 'num_ctx', 'temperature', 'format', 'tools'}
INPUT = {'q', 'messages', 'evidence', 'gold'}

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)

def index(rows):
    if not isinstance(rows, list):
        raise ValueError('Expected a list of normalized case records')
    result = {}
    for row in rows:
        key = row['case_id']
        if not isinstance(key, str) or not key.strip() or key in result:
            raise ValueError('Invalid or duplicate case_id')
        result[key] = row
    return result

def valid(row):
    data, cfg = row.get('input'), row.get('settings')
    if not isinstance(data, dict) or not INPUT <= data.keys():
        return False
    if not isinstance(cfg, dict) or not REQUIRED <= cfg.keys():
        return False
    if any(v is None for v in [*data.values(), *cfg.values()]):
        return False
    return (isinstance(data['q'], str) and bool(data['q'].strip())
            and isinstance(data['messages'], list) and bool(data['messages'])
            and isinstance(data['evidence'], list)
            and all(type(cfg[k]) is int and cfg[k] > 0 for k in ('num_predict', 'num_ctx'))
            and type(cfg['temperature']) in (float, int) and math.isfinite(cfg['temperature'])
            and isinstance(cfg['tools'], list) and bool(cfg['format'])
            and all(isinstance(row.get(k), str) and row[k].strip() for k in ('model','stage'))
            and type(row.get('success')) is bool
            and not (row.get('error') and row['success']))

def compare(left, right):
    a,b = index(left), index(right)
    report = dict(notice=NOTICE, excluded={}, groups=[])
    groups = {}
    for key in sorted(a.keys() | b.keys()):
        x,y = a.get(key),b.get(key)
        if x is None or y is None:
            report['excluded'][key] = '한쪽 기록 누락'
            continue
        if not valid(x) or not valid(y):
            report['excluded'][key] = '필수값 누락 또는 오류'
            continue
        p,q = x['settings'], y['settings']
        diff = sorted(k for k in p.keys() | q.keys()
                      if k not in p or k not in q or canonical(p[k]) != canonical(q[k]))
        reasons = []
        if x['stage'] != y['stage'] or canonical(x['input']) != canonical(y['input']):
            reasons.append('입력 또는 단계 불일치')
        if len(diff)>=2:
            reasons.append('복수 설정 변경으로 효과 귀속 불가')
        elif diff:
            reasons.append('설정 불일치')
        if any(type(cfg['think']) is not bool for cfg in (p,q)):
            reasons.append('Thinking 활성 여부 미확인')
        if reasons:
            report['excluded'][key] = dict(reasons=reasons, changed=diff)
            continue
        group = (x['model'], y['model'], x['stage'], canonical(p))
        groups.setdefault(group, []).append((key,x,y))
    for (m,n,s,cfg), pairs in groups.items():
        deltas = []
        for _,x,y in pairs:
            if x['success'] and y['success'] and all(
                type(r.get('ms')) in (float,int) and math.isfinite(r['ms']) and r['ms']>=0
                for r in (x,y)):
                deltas.append(y['ms']-x['ms'])
        report['groups'].append(dict(left=m,right=n,stage=s,settings=json.loads(cfg),
            cases=[k for k,_,_ in pairs],left_success=sum(x['success'] for _,x,_ in pairs),
            right_success=sum(y['success'] for _,_,y in pairs),timed_pairs=len(deltas),
            median_paired_delta_ms=statistics.median(deltas) if deltas else None))
    return report

if __name__=='__main__':
    with open(sys.argv[1],encoding='utf8') as a, open(sys.argv[2],encoding='utf8') as b:
        print(json.dumps(compare(json.load(a),json.load(b)),ensure_ascii=False,indent=2,allow_nan=False))
