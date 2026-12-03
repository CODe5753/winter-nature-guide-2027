"""Generate the destination index and static, offline-readable destination views."""
import json,html
from pathlib import Path
from urllib.parse import quote
P=Path(__file__).resolve().parent
ESC=lambda x:html.escape(str(x if x is not None else '미확인'),quote=True)
REGIONS={'oka':('오키나와','일본','해안 드라이브와 비세 마을 산책'),'cts':('홋카이도','일본','시코쓰호 설경과 삿포로'),'khh':('가오슝','대만','항구와 치진 해안 산책'),'pqc':('푸꾸옥','베트남','섬 해변과 바닷가 휴식'),'hkt':('푸껫','태국','팡아만과 섬 여행'),'sin':('싱가포르','싱가포르','열대 정원과 저수지 숲길')}
def header(title):return '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+ESC(title)+'</title><link rel="stylesheet" href="travel-ui.css"><link rel="stylesheet" href="regions.css"><link rel="stylesheet" href="oka-assets/leaflet.css"></head><body><header class="site-header"><div class="site-header-inner"><a href="index.html">겨울 자연 여행</a><span>2027년 1월과 2월 / 인천 출발</span></div></header><main>'
def link(url,label):
 assert url.startswith(('https://','http://')),(url,label)
 return f'<a href="{ESC(url)}">{ESC(label)} ↗</a>'
def region(code):
 g=json.loads((P/'guides'/f'{code}.json').read_text()); e=ESC; page=header(g['city']);page+=f'<header class="page-intro"><small>{e(g["country"])}</small><h1>{e(g["city"])}</h1><p>{e(g["intro"])}</p></header><aside class="recommendation">{e(g["recommendation"])}</aside>'; dates='';body=''
 for i,d in enumerate(g['dates']):
  key=f'date-{i+1}';dates+=f'<a class="date-option" href="#{key}"><strong>{e(d["label"])}</strong><span>{e(d["nights"])}박 / 연차 {e(d["leave"])} / 온전한 날 {e(d["fullDays"])}</span></a>';stays='';daily=''
  for j,s in enumerate(d['stays']):
   sk=f'{key}-stay-{j+1}';stays+=f'<article class="choice"><h3>{e(s["name"])}</h3><dl>'+''.join('<dt>'+t+'</dt><dd>'+e(s[k])+'</dd>' for t,k in [('두 사람 비용','cost'),('이동 부담','transport'),('숙소 이동 횟수','moves'),('선택할 때','tradeoff')])+f'</dl><a class="stay-action" href="#{sk}-day-1">첫날부터 보기</a></article>';daynav=''.join(f'<a href="#{sk}-day-{k}">{k}일차</a>' for k in range(1,len(s['days'])+1))
   for k,day in enumerate(s['days'],1):
    dk=f'{sk}-day-{k}';legs=day['legs'];assert legs and day['timeline'];daily+=f'<section class="detail panel" id="{dk}" data-parent="{key}"><a href="#{key}">← {e(d["label"])} 숙박 비교</a><p class="quiet">{e(s["name"])}</p><nav aria-label="날짜별 일정">{daynav}</nav><small>{e(day["date"])} / {k}일차</small><h2>{e(day["title"])}</h2><div class="departure-card"><strong>{e(day["target"])}</strong><p>일정상 첫 이동: {e(day["first"])}</p><p>{e(legs[0]["mode"])} / {e(legs[0]["time"])}</p>{link(legs[0]["url"],"첫 구간 길찾기")}</div>'
    pins=day.get('pins',[]);daily+=('<div class="fieldmap" data-pins="'+e(json.dumps(pins,ensure_ascii=False))+'"></div><p class="quiet">OpenStreetMap 위치 지도. 번호는 방문지 순서이며 실제 경로는 구간별 길찾기에서 확인하세요.</p>') if pins else '<p>지도 좌표 미확인. 아래 구간별 길찾기를 이용하세요.</p>';daily+='<h3>오늘의 시간표</h3><ol>'+''.join(f'<li><small>{e(r["time"])}</small><br><strong>{e(r["title"])}</strong><p>{e(r["note"])}</p></li>' for r in day['timeline'])+'</ol><h3>구간별 이동</h3><ol>'+''.join(f'<li><b>{e(r["from"])} → {e(r["to"])}</b><p>{e(r["mode"])} / {e(r["time"])}</p>{link(r["url"],"Google 지도에서 열기")}</li>' for r in legs)+'</ol><p class="recommendation">늦거나 날씨가 나쁘면: '+e(day['alternative'])+f'</p><a href="#{key}">숙박 비교로 돌아가기</a></section>'
  body+=f'<section class="compare panel" id="{key}"><h2>{e(d["label"])} 숙박 비교</h2><p><b>2인 항공</b>　{e(d["fare"])}</p><p>{e(d["evidence"])}</p><div class="choices">{stays}</div><details><summary>항공편과 조회 근거</summary><p>{e(d["flight"])}</p>{link(d["source"],"항공 근거 다시 보기")}</details></section>'+daily
 page+='<div id="dates"><h2>날짜 고르기</h2><nav>'+dates+'</nav></div>'+body+'<details><summary>조사 출처</summary><ul>'+''.join('<li>'+link(x['url'],x['label'])+'</li>' for x in g['sources'])+'</ul></details></main><script src="oka-assets/leaflet.js"></script><script src="regions.js"></script></body></html>'; (P/(code+'.html')).write_text(page)
def main():
 for code in list(REGIONS)[1:]:region(code)
 index=header('두 사람의 겨울 자연 여행')+'<header class="page-intro"><small>인천 출발 / 성인 2명 / 연차 최대 3일</small><h1>겨울 자연 여행</h1><p>여행지를 고른 뒤 날짜와 숙소를 비교하세요. 여행 중에는 날마다 첫 이동과 길찾기를 바로 열 수 있습니다.</p></header><section class="choices">'+''.join(f'<a class="choice entry" href="{c}.html"><small>{e}</small><h2>{n}</h2><p>{v}</p><strong>날짜와 일정 보기 →</strong></a>' for c,(n,e,v) in REGIONS.items())+'</section><p class="quiet">항공 목록 가격과 판매처 견적은 다릅니다. 조건을 확인하지 못한 일정은 후보 또는 참고용으로 구분합니다.</p></main></body></html>'; (P/'index.html').write_text(index)
if __name__=='__main__':main()
