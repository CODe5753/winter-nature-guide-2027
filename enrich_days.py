"""Maintain researched walking and meal blocks independently of vehicle routing."""
import json
from pathlib import Path
from urllib.parse import urlencode
p=Path(__file__).resolve().parent/'oka-assets/travel-data.json';d=json.loads(p.read_text());src={'나하 시내 공식 산책 코스':'https://www.naha-navi.or.jp/en/course/stroll-through-the-heart-of-naha/','나하 도착일 여행기와 단축 코스':'https://thejapanode.com/guides/naha-one-day-itinerary','공항에서 시내까지, 첫날 동선 비교':'https://todolist-japan.com/en/naha-airport-to-kokusai-dori/','마키시 시장 식당 주문 마감':'https://www.makishi-public-market.jp/about/guide/','만자모 방문센터와 식당':'https://goto-onna.com/facility/manzamo/','에메랄드 해변과 해안 산책로':'https://oki-park.jp/sp/kaiyohaku/inst/75','해양박공원 운영 공지':'https://oki-park.jp/sp/kaiyohaku/en/info/31','나하 해안과 후쿠슈엔 도보 코스':'https://www.okinawa.com/plan/cruise-port-guide/'};d['sources']=[x for x in d['sources'] if x['label'] not in src]+[dict(label=k,url=v) for k,v in src.items()];market='First Makishi Public Market, Naha';tsub='Tsuboya Yachimun Street, Naha';beach='Emerald Beach, Motobu';
def row(t,title,text,origin='',dest=''):
 return dict(time=t,title=title,text=text,walk=('https://www.google.com/maps/dir/?'+urlencode(dict(api=1,origin=origin,destination=dest,travelmode='walking'))) if dest else '')
for date in d['dates']:
 early=date['flight']['out'][1]=='14:25'
 for stay in date['stays']:
  for i,day in enumerate(stay['days']):
   stops=day['stops'];a=[]; hotel='26.2133,127.6791'
   if i==0:
    a=[row('16:40 목표' if early else '18:05 목표','차는 나하 숙소에 두고 걸어서 출발','착륙 뒤 입국과 렌터카 인수에 90분, 숙소까지 차량 약 15분, 주차와 체크인에 30분을 잡았습니다. 숙소는 아직 정해지지 않아 아래 길찾기는 나하 시내 기준점에서 시작합니다.')];
    if early:a.extend([row('17:10~17:45 목표','쓰보야 도자기 골목 산책','숙소에서 걸어가는 데 약 30분을 잡고, 상점에 들어가기보다 도자기 공방이 모인 골목을 한 바퀴 걷습니다. 가게 영업은 보장되지 않습니다.',hotel,tsub),row('18:00~19:15 목표','마키시 시장에서 저녁','골목에서 시장까지 이동 여유 15분. 1층 생선가게를 구경하고 2층 식당에서 저녁을 먹습니다.',tsub,market)])
    else:a.append(row('18:30~19:40 목표','마키시 시장에서 저녁','오늘은 도자기 골목을 빼고 시장으로 바로 갑니다. 2층에서 식사할 시간을 먼저 확보하세요.',hotel,market))
    a.append(row('저녁 식사 후','국제거리로 돌아 숙소까지','쇼핑 대신 거리 분위기만 20~30분 즐기는 선택 코스입니다. 시장 2층 주문은 20:00까지입니다. 입국이 늦어 19:30까지 시장에 닿기 어렵다면 숙소 근처에서 저녁만 먹으세요.',market,'Kokusai Dori, Naha'))
   elif i==len(stay['days'])-1:a=[row('체크아웃 전','아침 식사와 짐 정리','새 관광지는 넣지 않았습니다. 주유, 차량 반납, 셔틀 대기는 운전 시간과 별도입니다. 렌터카 업체의 반납 장소와 셔틀 첫차를 전날 확인하세요.'),row('10:40 목표' if early else '11:35 목표','나하공항 터미널 도착','실제 항공 출발 2시간 전을 기준으로 한 목표입니다. 아침 식사가 늦어지면 공항에서 드세요.')]
   elif 2 in stops:a=[row('절벽 산책 뒤','만자모에서 해안 전망을 보며 점심','방문센터 2층 식당과 바깥 데크에 60~75분을 둡니다. 바람이 세면 절벽에 오래 머무르지 말고 실내 식당에서 쉬세요.'),row('오후 선택','해안에서 더 쉴지, 숙소로 갈지','북부 숙박이면 다음 숙소까지 가는 날이라 따로 전망대를 더 넣지 않았습니다. 나하 연박이면 돌아온 뒤 저녁은 숙소 근처에서 여유 있게 드세요.')]
   elif 4 in stops:a=[row('공원에서 점심','식사와 휴식 60분','북문에서 수족관까지 걷는 시간과 주차 시간을 따로 남기세요. 식사는 수족관 방문 전후로 조정해도 됩니다.'),row('관람 뒤 선택','에메랄드 해변에서 30~45분 걷기','수영 일정이 아닙니다. 해변 이용 공지를 확인한 뒤 맑은 날만 걷고, 비가 오거나 나하 복귀가 늦어지면 이 산책을 먼저 빼세요. 비세가 같은 날이면 비세와 해변 중 한 곳만 길게 걷는 편을 추천합니다.','Okinawa Churaumi Aquarium',beach)]
   elif 5 in stops:a=[row('오전 산책 뒤','비세 해변 쪽으로 걸어 점심','가로수길 입구로 바로 돌아가는 대신 날씨가 좋으면 해변까지 둘러봅니다. 점심 60분, 바닷가 휴식 30분을 잡으세요. 다음 날에 수족관을 보기 때문에 오늘 미리 들르지 않습니다.', 'Bise Fukugi Tree Road',beach)]
   elif 6 in stops:a=[row('정원 관람 후','나미노우에 해변까지 산책','후쿠슈엔에서 해안 쪽으로 걸어 절벽 위 신사와 해변을 봅니다. 이동과 산책을 합쳐 약 60~90분을 남기고 나하에서 점심을 드세요. 바람이 세면 해변을 빼고 정원과 점심까지만 즐기세요.','Fukushuen Garden Naha','Naminoue Beach Naha')]
   day['localProgram']=a
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
