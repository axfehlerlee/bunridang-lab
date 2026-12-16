# © axfehlerlee
# 상업적 이용 금지. 이용하려면 권리자의 사전 허락을 받아야 합니다. 허락 요청: axfehlerlee@gmail.com
import json
from guard2 import guard
import ast
d=ast.literal_eval(next(line[5:] for line in open('bench.py') if line.startswith('docs=')))
for q,g in [('가구 공동주택 종이가 아닌 플라스틱 수거함 색은?',-1),('가구 공동주택 종이 수거함 위치는?',-1),('나구 아파트 종이함 무슨 색이야?',1),('가구 단독주택 폐지 언제 내놔?',2),('가구 대형폐기물 접수는 어디서 해?',4),('나구 대형폐기물 신고 비용은?',-1)]:
 j=int(guard(q,d,'-1'))
 print(q,g,j,g==j)
