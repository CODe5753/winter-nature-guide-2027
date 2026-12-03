"""Turn archived cost evidence into display rows, without treating missing quotes as zero."""
import re

def subtotal(parts):
    sums = {}
    for unit, low, high in parts:
        assert 0 <= low <= high
        a, b = sums.get(unit, (0, 0)); sums[unit] = a + low, b + high
    return ' + '.join((f'{a:,}' if a == b else f'{a:,}~{b:,}') + unit for unit, (a,b) in sums.items()) + ' + @'

def attach(raw, code):
    out = {}
    for date in raw['dates']:
        opts = out[date['id']] = {}
        for st in date['stays']:
            sid, n = st['id'], int(date['nights']); combined = st['cost']+' '+st['transport']; items=[]
            def add(category, value, note):items.append([category,value,note])
            fare = re.search(r'[\d,]+원',date['fare'])
            assert fare, '새 운임 자료에는 표시가 또는 미확인 처리가 필요합니다.'
            add('항공 / 두 사람 왕복', fare[0],date['fare'])
            krw = int(fare[0][:-1].replace(',', '')); base = [('원',krw,krw)]; extra=[]; scenario=''; counted='왕복 항공 표시가'; missing='해당 날짜 객실료, 수하물 추가금, 식비, 나머지 교통비와 체험비'
            add('위탁수하물 / 두 사람 합산 15kg', '추가금 미확인', '첫 위탁 무료 표시. 허용 중량은 미확인입니다.' if code=='khh' and date['id']=='khh-feb12' else '선택 운임의 왕복 수하물 합산액을 확인하지 못했습니다.')
            room='해당 날짜 객실료 미확인'; room_amt='미확인'; room_note=f'성인 2명, {n}박 세금 포함 객실 견적 없음.'; transport=[]; experiences=[]; meal='미확인'; meal_note='두 사람의 전체 여행 식비.'; highlight='2인 항공 '+items[0][1];room_cond='';
            if code=='khh' and sid=='chengqing-lake':
                scenario='숙박권을 확보하고 객실이 배정된다면'; extra=[('대만달러',15670,15670)]
                room_amt='15,670대만달러'; assert 4890*3+1000==15670 and room_amt in combined
                room='숙박권 3박 '+room_amt; room_cond='조건부 / 객실 미확정';room_note='숙박권 1박 4,890대만달러 × 3장 + 토요일 추가금 1,000대만달러. 숙박권 확보와 연속 3박 배정이 전제이며 세금 포함 여부도 미확인입니다.';meal='조식과 석식 포함 조건';meal_note='숙박권 이용 시에만 해당합니다. 별도 식사와 귀국일 조식 이용 여부는 미확인입니다.'
            if code=='pqc':
                town=sid=='town';rate=3024000 if town else 420;unit='동' if town else '달러';room_amt=f'{n*rate:,}'+unit;assert room_amt in combined
                scenario='비교용 객실 시작가를 전 일정에 적용하면 (여행 날짜 견적 아님)';extra=[('동' if town else '미국달러',rate*n,rate*n)]
                room=f'객실 예시 {room_amt}부터';room_cond='여행 날짜 견적 아님';room_note=(f'날짜 미지정 시작가 3,024,000동 × {n}박. 해당 날짜 적용 및 세금 미확인.' if town else f'12월 상품의 1박 미화 420달러 × {n}박. 1월 견적이 아니며 세금과 봉사료는 별도입니다.');
                if town:meal='조식 포함 조건';meal_note='객실 상품 안내 기준. 남은 식사비는 미확인입니다.'
                transport=[('공항 차량', '왕복 약 360,000~440,000동' if town else '셔틀 포함 조건','시내행 편도 약 180,000~220,000동. 셔틀을 못 쓸 때의 예산이며 사오 해변 택시는 별도입니다.' if town else '공용 셔틀 06:00~22:00. 이외 시간과 사오 해변 택시 요금 미확인.')]
            if code=='cts':
                basic=4920 if n==3 else 8120;airport=sid=='airport-night';amount=basic+5040+(0 if airport else 4920);assert f'{basic:,}엔' in combined and '5,040엔' in combined
                base.append(('엔',amount,amount));counted+='와 시코쓰호 방문 시 두 사람 열차 및 버스비'
                if airport:scenario='공항에서 짐 1개를 보관하면';extra=[('엔',400,1000)]
                highlight=f'열차와 버스 {amount:,}엔';transport=[('열차와 버스 / 2인',f'{amount:,}엔',f'기본 열차 {basic:,}엔 + 호수 왕복 버스 5,040엔'+('' if airport else ' + 공항 왕복 열차 4,920엔')+'. 시코쓰호에 가는 경우의 교통 소계입니다.')];
                if airport:transport.append(('공항 짐 보관','400~1,000엔','짐 1개 기준, 교통 소계에 미포함.'));experiences=[('공항 온천','객실 포함 조건','공항 호텔 투숙객 기준. 그 밖의 체험비는 미확인입니다.')]
            if code=='sin':
                if sid=='city-base':base.append(('싱가포르달러',25,45));counted+='와 공항에서 시내까지 편도 택시 1대'
                scenario='두 사람이 국립 난초원도 관람하면';extra=[('싱가포르달러',30,30)]
                transport=[('공항 → 시내 택시','25~45싱가포르달러','편도 차량 1대 안내가. 공항 출발 및 시간대별 할증이 별도일 수 있습니다. 귀국 택시와 나머지 교통비 미확인.')] if sid=='city-base' else [('터미널 간 셔틀','무료','공항 안에서만 무료입니다. 시내에서 공항까지의 교통비는 별도입니다.')];experiences=[('국립 난초원 / 선택','30싱가포르달러','비거주 성인 2명 기준. 전체 체험비는 미확인입니다.')];highlight='공항 택시 25~45싱가포르달러' if sid=='city-base' else '선택 관람 2인 30싱가포르달러'
            if code=='hkt':
                amt=1000 if sid=='kata' else 650;assert f'{amt:,}바트' in combined;highlight=f'공항 차량 {amt:,}바트';transport=[('공항 출발 리무진',f'{amt:,}바트','편도 게시 요금. 올드타운 이동과 공항 복귀 차량은 별도입니다.')];
                base.append(('바트',amt,amt));counted+='와 공항 출발 편도 차량'
                if '3,950바트' in combined:scenario='팡아만 투어를 공개 최저 요금으로 추가하면';extra=[('바트',3950*2,3950*2)]
                if '3,950바트' in combined:experiences=[('팡아만 투어 / 선택',f'{3950*2:,}바트부터','공개 시작가 1인 3,950바트 × 2명. 날짜별 판매가 미확인.')]
            add('숙박 / 두 사람',room_amt,room_note);add('식사',meal,meal_note)
            for row in transport or [('현지 교통','미확인','지하철, 페리 또는 택시를 포함한 일정 전체의 요금은 미확인입니다.')]:add(*row)
            for row in experiences or [('입장과 체험','미확인','일정 전체의 두 사람 입장료와 체험비.')]:add(*row)
            opts[sid]=dict(head=room,sub=room_cond or highlight,items=items,total=subtotal(base),counted=counted,missing=missing,scenario=scenario,scenarioSum=subtotal(base+extra) if extra else '')
    return out
