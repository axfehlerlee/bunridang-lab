# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
"""Offline development retrieval replay. No answer generation."""
import json
from bunri import read
from local_ai import retrieve


def replay(extended=True, rules=True):
    result=[]
    for c in read('cases'):
        candidates=retrieve(c['question'], c['district'], extended=extended, rules=rules)
        gold=json.loads(c['allowed_chunk_ids_json'])
        first=next((i for i,r in enumerate(candidates,1) if r['chunk_id'] in gold),None)
        result.append(dict(case=c['case_id'],answerable=c['expected_status']=='answered',
                           first=first,candidates=len(candidates)))
    return result


def report(extended=True, rules=True):
    rows=replay(extended, rules)
    eligible=[r for r in rows if r['answerable']]
    hit=sum(bool(r['first']) for r in eligible)
    mrr=sum(1/r['first'] for r in eligible if r['first'])/len(eligible)
    return dict(hit=hit,n=len(eligible),mrr=mrr,rows=rows)


if __name__=="__main__":
    print(json.dumps(dict(baseline=report(False, False), data_only=report(True, False),
                          rules_only=report(False, True), current=report()), indent=2))
