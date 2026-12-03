"""Final Korean editorial and mobile reading pass, after itinerary calculation."""
from lxml import html, etree
from pathlib import Path
import re

def finish(raw):
 doc=html.document_fromstring(raw); css=etree.SubElement(doc.find('head'),'style');css.text='main{max-width:1080px}.hero{padding:32px 0 12px}.hero h1{font-size:clamp(34px,5vw,62px)}.grid:has(.combo){grid-template-columns:repeat(2,minmax(0,1fr))}.combo{border:0;border-top:3px solid #286652;border-radius:0;padding:15px 12px;background:transparent}.combo h3{font-size:24px}.combo b{font-variant-numeric:tabular-nums}.combo .button,summary,select{min-height:44px}.plan{scroll-margin-top:12px}.day h3{font-size:21px}.leaflet-control-zoom a{min-width:40px;min-height:40px}.research{max-width:72ch}.research a{display:inline-block;padding:5px}.plan h2{font-size:clamp(24px,4vw,36px)}@media(max-width:650px){.grid:has(.combo){grid-template-columns:1fr}.hero{padding-top:18px}main{padding-inline:16px}.plan .day{padding-inline:10px}.rmap{height:55svh}}'; h=doc.xpath('//h1')[0];h.clear();h.text='오키나와, 어디에서 잘까?';doc.xpath('//div[@class="hero"]/p')[0].text='나하에 짐을 두면 숙소를 옮길 일이 없습니다. 모토부에서 자면 북부 해안을 보러 같은 길을 되돌아가지 않아도 됩니다.'
 names=['2월 25~28일, 나하에서 3박','2월 25~28일, 모토부에서 1박','1월 20~24일, 나하에서 4박','1월 20~24일, 모토부에서 2박']; titles=['숙소를 옮기지 않는 짧은 여행','만자모를 거쳐 북부에서 하룻밤','북부를 하루에 보고 나하에서 쉬는 여행','비세 마을에서 아침을 보내는 여행'];combos=doc.xpath('//article[@class="combo"]');plans=doc.xpath('//section[@class="plan"]');
 for i,(c,p) in enumerate(zip(combos,plans)):
  c.find('small').text=names[i];c.find('h3').text=titles[i];p.find('small').text=names[i];p.find('h2').text=titles[i];c.find('a').text='날짜별 동선과 지도 보기 ↓';
  for day in p.xpath('.//article[@class="day"]'):
   title=day.find('h3').text;v=day.find('p');
   if '후쿠슈엔' in title:v.text='09:00 숙소 출발을 기준으로 잡았습니다. 오늘은 북부로 다시 가지 않고 나하에 머뭅니다. 후쿠슈엔의 연못과 정자를 1시간 정도 걸은 뒤 근처에서 점심을 드세요. 숙소가 가까우면 차를 두고 가도 좋습니다. 지도는 차량 이동 기준입니다.'
   elif '비세' in title and '해양박' in title:v.text='09:00 숙소 출발을 기준으로 잡았습니다. 지도 순서대로 수족관 관람에 2~3시간, 비세 가로수길에 30~60분을 둡니다. 비세는 주민이 사는 마을이니 입구에 차를 두고 걸으세요. 비가 세면 산책을 줄이고 수족관에 더 머무세요.'
 for i,b in enumerate(doc.xpath('//article[@class="flight"]/b')):b.text=['2월 25일 출국','1월 20일 출국'][i]+' / '+b.text.split('　')[-1]
 block=html.fragment_fromstring('''<details class="research"><summary>왜 이 장소를 같은 날에 묶었나요?</summary><p>츄라우미 수족관과 비세 가로수길은 차로 몇 분 거리입니다. 나하에서 출발한다면 두 곳을 하루에 보는 편이 북부를 두 번 왕복하는 것보다 낫습니다. 모토부에서 이틀 묵는 안은 반대로 두 곳을 나눴습니다. 먼 길을 다시 운전하지 않고도 비세에서 조용한 아침을 보낼 수 있기 때문입니다.</p><p>나하에서 4박 하는 안은 토요일을 후쿠슈엔 정원에 남겼습니다. 수요일에 쉬는 정원이어서 도착 당일보다 이 날이 알맞습니다. 코우리섬도 검토했지만, 3박 일정에는 다리를 더 건너기보다 비세에서 걸을 시간을 남겼습니다.</p><p>장소를 고를 때 참고한 자료: <a href="https://www.okinawa-labo.com/en/Morning-activity-68902">오키나와 라보 아침 산책기</a> / <a href="https://u-mui.com/en/north-2days-churaumi-kouri-en/">현지 렌터카의 북부 이틀 코스</a> / <a href="https://www.jeepe.jp/en/articles/churaumi-northern-okinawa-course-2137">JeePe 북부 당일 코스</a> / <a href="https://oki-park.jp/sp/userfiles/files/oep_amphlet_en.pdf">해양박공원 공식 안내도</a> / <a href="https://www.fksn-okinawa.jp/about/">후쿠슈엔 공식 운영 안내</a></p></details>''');combos[0].getparent().addnext(block)
 for e in doc.iter():
  if e.tag in ['style','script']:continue
  for attr in ['text','tail']:
   s=getattr(e,attr,None)
   if s:setattr(e,attr,s.replace('유류·통행·주차','기름값, 통행료와 주차비').replace('입장·체험','입장료와 체험비').replace('온전한 2일','현지에서 온전히 쓰는 날 2일').replace('온전한 3일','현지에서 온전히 쓰는 날 3일').replace('위탁 추가금 예비비','위탁수하물 예비비').replace('총액은 예산 시뮬레이션입니다.','총액은 숙박비와 렌터카 비용 등을 가정한 예상 금액입니다.'))
 return '<!doctype html>'+html.tostring(doc,encoding='unicode',method='html')
