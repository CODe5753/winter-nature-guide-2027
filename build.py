from pathlib import Path
from datetime import date,timedelta
import json,calendar,html
P=Path(__file__).resolve().parent; trips=json.loads((P/'trips.json').read_text()); holidays={6:'설 연휴',7:'설날',8:'설 연휴',9:'대체휴일'}
def calc(t):
 a,b=map(date.fromisoformat,(t['start'],t['end']));ds=[a+timedelta(days=i) for i in range((b-a).days+1)];return ds,[d for d in ds if d.weekday()<5 and not(d.year==2027 and d.month==2 and d.day in holidays)]
def summary(t):
 ds,lv=calc(t);return f"{len(ds)-1}박 · 현지 온전한 날 {len(ds)-2}일 · 연차 {len(lv)}일"
def make(t):
 ds,lv=calc(t); a,b=ds[0],ds[-1];city=t['city'];code=t['airport'].lower();cards='';
 for x in trips:
  cards+=f'''<a class="card" href="{x['id']}.html#choice"><small>{x['start'][5:].replace('-','/')} → {x['end'][5:].replace('-','/')}</small><strong>{x['city']}</strong><span>{summary(x)}</span><b>2인 항공 {x['fare']:,}원</b><span>{x['loss']}</span><u>이 날짜로 비교하기 →</u></a>'''
 cells=''.join('<b>'+w+'</b>' for w in '월화수목금토일');
 for week in calendar.monthcalendar(a.year,a.month):
  for k in week:
   if not k:cells+='<span></span>';continue
   d=date(a.year,a.month,k);label='출국' if d==a else '한국 도착' if d==b else '체류' if d in ds else ''; holiday=holidays.get(k,'') if (a.year,a.month)==(2027,2) else '';cells+=f'<span class="{"selected" if d in ds else ""}">{k}<small>{label or holiday}</small><small>{"연차" if d in lv else ""}</small></span>'
 air='';
 for key,dt,origin,dest in [('out',a,'ICN',t['airport']),('back',b,t['airport'],'ICN')]:
  dep,arr,m=t[key];air+=f'<article><small>{dt}　직항</small><br><b>{origin} {dep} → {dest} {arr}</b><br>{m//60}시간 {m%60}분 · 당일 도착</article>'
 days=''.join(f'<article id="day-{i}"><small>{d} / {i}일차</small><br><b>{text}</b>　<a href="{t["id"]}.html#day-{i}">이 날짜 링크</a></article>' for i,(d,text) in enumerate(zip(ds,t['days']),1));archive=' '.join(f'<a class="button" href="{s}.html">{n}</a>' for s,n in [('oka','오키나와'),('cts','홋카이도'),('khh','가오슝'),('pqc','푸꾸옥'),('hkt','푸껫'),('sin','싱가포르')]);return f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{city} 날짜 비교 | 겨울 자연 여행</title><link rel="stylesheet" href="design.css"><style>.month{{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:2px;text-align:center}}.month span{{background:#eee;padding:4px 0;min-height:55px}}.month small{{display:block;font-size:11px;line-height:1.3}}.month .selected{{background:#cee7d6;color:#123c28}}article{{padding:12px 0;border-bottom:1px solid #ccd}}.card u{{color:#185f51}}.hero{{padding-bottom:4px}}.grid{{grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr))}}.map img{{width:100%}}</style><header><a href="index.html">겨울 자연 여행</a><span>인천 출발 / 성인 2명</span></header><main><div class="hero"><small>2027년 1월과 2월 / 날짜 비교</small><h1>연차 이틀로 떠나는<br>두 가지 해안 여행</h1><p>두 후보 중 항공 표시가가 낮고 귀국 아침에 여유가 있는 쪽은 오키나와입니다. 가오슝은 배를 타고 섬에 들어가 걸어서 항구를 둘러보는 일정입니다.</p></div><div class="grid">{cards}</div><section id="choice"><small>선택한 후보 / {a} ~ {b}</small><h2>{city}는 왜 이 날짜인가요?</h2><b>{summary(t)}</b><p>{t['why']}</p><div class="note">{t['loss']}</div><nav><a href="#air">항공</a><a href="#cost">비용과 숙소</a><a href="#days">날짜별 동선</a></nav></section><section><h2>{a.month}월 한국 달력</h2><div class="month">{cells}</div><p class="muted">출국일부터 실제 인천 도착일까지 계산했습니다. 회사 휴무와 개인 일정은 반영하지 않았습니다. <a href="https://www.kasa.go.kr/prog/bbsArticle/BBSMSTR_000000000018/view.do?nttId=B000000003234Li6nD2">한국 공휴일 기준</a></p></section><section id="air"><h2>오가는 항공편</h2>{air}<p>모든 시각은 각 공항 현지 기준입니다. 현지 시간대: {t['zone']}. {t['bag']}</p><a href="{html.escape(t['url'])}">Google 항공편에서 같은 날짜 다시 조회 ↗</a></section><section id="cost"><h2>두 사람의 비용과 숙소</h2><p><strong>왕복 선택 화면에서 확인한 항공 소계 {t['fare']:,}원</strong> (1인 환산 {t['fare']//2:,}원). 조회: {t['seen']}. 판매처 결제 견적이 아닙니다.</p><p>{t['stay']}</p><div class="note">날짜가 일치하는 숙소의 세금 포함 가격, 15kg 적용 총액, 현지 교통비와 식사비, 체험비는 미확인입니다. 400만 원 미만이라고 판정할 수 없습니다.</div></section><section id="days"><h2>하루씩 보는 동선</h2><p>선택을 돕는 예시입니다. 걷는 시간에 상한을 두지 않았습니다. 숙소와 날짜가 정해지면 이동 시간을 검증해야 합니다.</p>{days}<a href="{code}.html#map">{city} 확대 지도 열기 →</a></section><section><h2>다른 여행지도 살펴보기</h2><nav>{archive}</nav><details><summary>조사 범위와 빠진 가격</summary><p>1~2월 후보 990건을 조회해 199건에서 출발 목록 가격을 읽었습니다. 791건은 가격 미확인이며 매진을 뜻하지 않습니다. 위 두 후보는 왕복 선택 화면과 시각을 대조한 예입니다. 전체 날짜의 최저가나 최소 연차 순위가 아닙니다.</p></details></section></main></html>'''
for t in trips:(P/(t['id']+'.html')).write_text(make(t))
(P/'index.html').write_text(make(trips[0]))
