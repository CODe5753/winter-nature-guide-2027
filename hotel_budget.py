"""Build an alternative trip budget from hotel segments plus non-overlapping expense groups."""
from pathlib import Path
from datetime import date
import json,math,re
P=Path(__file__).resolve().parent/'lodgings'
def get(name):return json.loads((P/(name+'.json')).read_text())
def hotels_for(code,raw):
 src=get(code); fx=get('fx');rates=fx['rates']; live=get('live');offers=get('offers');hotels={h['id']:h for h in src['hotels']};result={}
 for plan in src['plans']:
  did,sid=plan['dateId'],plan['stayId'];t=next(d for d in raw['dates'] if (d.get('id') or d.get('start'))==did);stay=next(s for s in t['stays'] if s['id']==sid);fare=t['flight']['fare'] if code=='oka' else int(re.search(r'[\d,]+원',t['fare'])[0][:-1].replace(',',''));lo=hi=fare;segs=[];costs=[]
  def kr(v,c):return v*rates['KRW']/rates[c]
  for seg in plan['segments']:
   hotel=hotels[seg['hotelId']];key='|'.join([code,seg['hotelId'],seg['in'],seg['out']]);o=offers.get(key,{});l=live.get(key,{});q=o if o.get('price') else (l if l.get('price') and not o.get('status','').startswith('해당 날짜 판매 완료') else {});n=(date.fromisoformat(seg['out'])-date.fromisoformat(seg['in'])).days;assert n>0
   if q:
    a=z=q['price']*n;name=q['property'].split(' 실제 이용후기')[0] if q.get('alternate') else hotel['name'];status='예약 선택 가능 객실 표시' if o.get('price') else '날짜별 객실 표시 / 예약 버튼 미확인';note=f"조회 {q['checked']}. 1박 {q['price']:,}원 × {n}박. {q['tax']}. {q['breakfast']}.";room=q['room'];cancel=q['cancel'];u=q['url']
   else:
    a,z=[kr(float(hotel[k])*n,hotel['currency']) for k in ['nightLow','nightHigh']];name=hotel['name'];status=o.get('status','두 사람 객실 재고 미확인');note=f"참고 1박 {hotel['nightLow']:,}~{hotel['nightHigh']:,} {hotel['currency']} × {n}박. {hotel['rateNote']}";room=seg['room'];cancel=seg['cancel'];u=l.get('url',seg['datedURL'])
   lo+=a;hi+=z;alt=q.get('alternate',False);segs.append(dict(name=name,url=u,dates=seg['in']+' ~ '+seg['out'],n=n,status=status,range=f'{round(a):,}~{round(z):,}원' if round(a)!=round(z) else f'{round(a):,}원',note=note,room=room,cancel=cancel,review=q['review'] if alt else hotel['review'],drawback='원래 숙소 대신 같은 날짜에 조회한 대안입니다. 기존 숙소 기준 이동 시간과 차이가 날 수 있습니다.' if alt else hotel['drawback'],reviewSource=u if alt else hotel['reviewSource'],priceSource=u if q else hotel['priceSource']))
   if alt:
    special = [('portom-international','포르톰 인터내셔널 홋카이도','국제선 터미널과 연결되고 객실이 조용하다는 후기가 있습니다. 국내선 쪽 식당가까지는 걸어야 합니다.','https://www.ikyu.com/ko-kr/00002726/review/'),('paradox-singapore','파라독스 싱가포르','클라크 키 MRT와 강변 식당가를 걸어서 이용하기 편하다는 후기가 반복됩니다. 이른 귀국편이라면 시내에서 공항으로 이동할 시간을 따로 두세요.',u),('salinda-resort','살린다 리조트 푸꾸옥','조식과 해변, 잘 가꾼 정원에 대한 좋은 평가가 많습니다. 즈엉동 야시장까지는 걸어서 다니는 안이 아니라 차량을 이용하는 대안입니다.','https://www.hotels.com/ho454126/salinda-resort-phu-quoc-vietnam/')]
    for slug,short,review,source in special:
     if slug in u:segs[-1].update(name=short,review=review,reviewSource=source)
  for item in plan['costs']:
   cur=item['currency'];a,z=item['low'],item['high'];assert isinstance(a,(int,float)) and isinstance(z,(int,float)) and 0<=a<=z;(costs.append(dict(label=item['label'],amount=(f'{a:,}~{z:,}' if a!=z else f'{a:,}')+' '+cur,note=item['note'],source=item['source'])));lo+=kr(a,cur);hi+=kr(z,cur)
  # Some city-base research excludes the inbound taxi priced in the existing guide.
  if code=='sin' and sid=='city-base' and not any('도착' in c['label'] or '공항에서' in c['label'] for c in costs):
   lo+=kr(25,'SGD');hi+=kr(45,'SGD');costs.append(dict(label='공항에서 시내 숙소 / 편도 택시',amount='25~45 SGD',note='기존 교통 예산에 기록된 도착일 차량 한 대.',source=next(x['url'] for x in raw['sources'] if '택시 예상' in x['label'])))
  result.setdefault(did,{})[sid]=dict(segments=segs,items=costs,fare=f'{fare:,}원',low=math.floor(lo/10000),high=math.ceil(hi/10000),fx=fx['asOf'],fxSource=fx['source']);
 assert sum(map(len,result.values()))==sum(len(d['stays']) for d in raw['dates']);return result
