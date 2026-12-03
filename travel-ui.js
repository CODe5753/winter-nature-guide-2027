const $ = (selector, root = document) => root.querySelector(selector);
const app = $('#travel-app');
const demo = document.body.dataset.demo === 'true';
const number = new Intl.NumberFormat('ko-KR');
const weekdays = '일월화수목금토';
const fareLimits = { 1000000: '100만 원 이하', 900000: '90만 원 이하' };
const pinOffsets = [[0, 0], [-48, 0], [48, 0], [0, -48], [0, 48], [-48, -48], [48, -48], [-48, 48], [48, 48]];
const defaults = { leave: '', fare: '', stay: '' };
const icons = {
  calendar: '<path d="M8 2v4m8-4v4M3 10h18"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M8 15h.01M12 15h.01M16 15h.01M8 19h.01M12 19h.01M16 19h.01"/>',
  pin: '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
};
let data;
let map;
let mapResize;
let geometry;
let filters = { ...defaults };

function escape(value) {
  return String(value).replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[char]);
}

async function loadJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

function Icon(name) {
  return `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name]}</svg>`;
}

function localDate(iso) {
  return new Date(`${iso}T00:00:00Z`);
}

function shortDate(iso) {
  const date = localDate(iso);
  return `${date.getUTCMonth() + 1}/${date.getUTCDate()}`;
}

function dated(iso) {
  return `${shortDate(iso)}(${weekdays[localDate(iso).getUTCDay()]})`;
}

function spanLabel(date) {
  const start = localDate(date.start);
  const end = localDate(date.end);
  const month = start.getUTCMonth() + 1;
  const lastMonth = end.getUTCMonth() + 1;
  return `${month}월 ${start.getUTCDate()}~${lastMonth === month ? '' : lastMonth + '월 '}${end.getUTCDate()}일`;
}

function duration(min) {
  return min < 60 ? `${min}분` : `${Math.floor(min / 60)}시간 ${min % 60}분`;
}

function won(amount) {
  return `${number.format(amount)}원`;
}

function range(values) {
  return `${number.format(values[0])}~${won(values[1])}`;
}

function cost(date, stay) {
  return [0, 1].map(i => stay.costs.reduce((total, part) => total + part.range[i], date.flight.fare));
}

function drive(day) {
  return day.legs.reduce((total, key) => total + data.legs[key].min, 0);
}

function tripDrive(stay) {
  return stay.days.reduce((total, day) => total + drive(day), 0);
}

function moves(stay) {
  const lodging = stay.days.slice(0, -1).map(day => day.stops.at(-1));
  return lodging.slice(1).filter((stop, i) => stop !== lodging[i]).length;
}

function url(date, stay, day) {
  const query = new URLSearchParams({ date: date.start });
  if (stay) query.set('stay', stay.id);
  if (day) query.set('day', day);
  return `?${query}`;
}

function readLocation() {
  const query = new URLSearchParams(location.search);
  const legacy = location.hash.match(/^#(F\d+)-(\d+)(?:-d(\d+))?$/);
  const date = data.dates.find(item => item.start === query.get('date') || item.legacy === legacy?.[1]) ?? data.dates[0];
  const stay = date.stays.find(item => item.id === query.get('stay') || item.legacy === `${legacy?.[1]}-${legacy?.[2]}`);
  const index = query.get('day') ?? (legacy ? legacy[3] ?? '1' : '');
  const day = stay && /^[1-9]\d*$/.test(index) && Number(index) <= stay.days.length ? Number(index) : 0;
  return { date, stay, day };
}

function Metric(label, value, className = '') {
  return `<div class="metric ${className}"><span>${label}</span><strong>${value}</strong></div>`;
}

function DateChooser(dates, selected, stay) {
  if (!dates.length) return '';
  return `<section aria-labelledby="date-title" class="date-chooser">
    <h2 id="date-title">${Icon('calendar')} 여행 날짜</h2>
    <nav class="date-options" aria-label="여행 날짜">${dates.map(date => {
      const active = date === selected;
      const option = date.stays.find(item => item.id === stay?.id);
      const nights = Math.round((localDate(date.end) - localDate(date.start)) / 86400000);
      return `<a data-nav id="date-${date.start}" href="${url(date, option)}" class="date-option"
        ${active ? 'aria-current="date"' : ''}>
        <span class="date-option-title"><strong>${spanLabel(date)}</strong>${active ? '<small>선택됨</small>' : ''}</span>
        <span>${nights}박 ${nights + 1}일 <span class="date-meta">/ 연차 ${date.leave.length}일 / 온전한 날 ${nights - 1}일</span></span>
      </a>`;
    }).join('')}</nav></section>`;
}

function EvidenceNote(title, content) {
  return `<details class="evidence"><summary>${title}</summary><div class="evidence-body">${content}</div></details>`;
}

function recommendation(date) {
  const [naha, north] = date.stays;
  const delta = cost(date, north).map((amount, i) => Math.round((amount - cost(date, naha)[i]) / 10000));
  const deltaMins = tripDrive(naha) - tripDrive(north);
  const deltaMoves = moves(north) - moves(naha);
  return `<aside class="recommendation" aria-label="추천 숙박">
    <p class="eyebrow">운전을 줄이고 싶다면</p>
    <h2>모토부 ${north.northNights}박을 추천해요</h2>
    <p>비세와 수족관이 가까워요. 나하 연박보다 운전을 <strong>${deltaMins}분</strong> 줄이는 데 두 사람 예산 <strong>약 ${delta.join('~')}만 원</strong>과 숙소 이동 <strong>${deltaMoves}번</strong>이 더 들어요.</p>
  </aside>`;
}

function StayCompare(date, stays, selected) {
  const totalNights = date.stays[0].days.length - 1;
  return `<section aria-labelledby="compare-title" class="stay-comparison">
    <div class="section-heading"><h2 id="compare-title">숙박 방식 비교</h2><p>2인 예상 예산</p></div>
    <div class="stay-grid">${stays.map(stay => {
      const north = stay.northNights;
      return `<article class="stay-card ${north ? 'north' : ''}" aria-label="${stay.name} 숙박">
        <header><h3>${stay.name} ${north || totalNights}박</h3>
          <p>${north ? `나하 ${totalNights - north}박 포함` : '한 숙소에서 연박'}${selected === stay ? ' / 선택됨' : ''}</p>
        </header>
        ${Metric('예상 비용', `${cost(date, stay).map(amount => Math.round(amount / 10000)).join('~')}<span class="unit">만 원</span>`, 'cost')}
        ${Metric('전체 운전', duration(tripDrive(stay)))}
        ${Metric('숙소 이동', `${moves(stay)}회`)}
        <p class="tradeoff">${north ? '비세가 가까워요. 숙소는 두 번 옮겨요.' : '짐은 그대로 두고 북부를 왕복해요.'}</p>
        <a class="stay-action" data-nav id="open-${stay.id}" href="${url(date, stay, 1)}" aria-label="${stay.name} 일정 보기">일정 보기</a>
      </article>`;
    }).join('')}</div>
  </section>`;
}

function Conditions(count) {
  const fareOptions = Object.entries(fareLimits).reverse().map(([value, label]) =>
    `<option value="${value}" ${filters.fare === value ? 'selected' : ''}>${label}</option>`).join('');
  const active = Object.entries(filters).filter(([, value]) => value);
  return `<section class="condition-box" aria-label="검색 조건">
    <details id="conditions"><summary id="conditions-summary">조건 필터 <span class="quiet">(${active.length}개 적용)</span></summary>
      <div class="filter-inputs">
        <label>연차<select id="leave"><option value="">3일 이하</option><option value="2" ${filters.leave ? 'selected' : ''}>2일 이하</option></select></label>
        <label>2인 항공 표시가<select id="fare"><option value="">전체</option>${fareOptions}</select></label>
        ${demo ? '' : `<label>숙박 방식<select id="stay"><option value="">전체</option><option value="naha" ${filters.stay === 'naha' ? 'selected' : ''}>나하 연박</option><option value="motobu" ${filters.stay === 'motobu' ? 'selected' : ''}>모토부 숙박</option></select></label>`}
      </div>
    </details>
    ${active.length ? `<div class="chips">${active.map(([key, value]) => {
      const label = {
        leave: '연차 2일 이하',
        fare: `항공 ${fareLimits[value]}`,
        stay: value === 'naha' ? '나하 연박' : '모토부 숙박',
      }[key];
      return `<button data-clear="${key}" aria-label="${label} 조건 해제">${label} <span aria-hidden="true">×</span></button>`;
    }).join('')}<button data-reset>조건 초기화</button></div>` : ''}
    <p class="condition-count" role="status">조건에 맞는 ${demo ? '날짜' : '일정'} ${count}개</p>
  </section>`;
}

function Calendar(date) {
  const year = localDate(date.start).getUTCFullYear();
  const month = localDate(date.start).getUTCMonth();
  const first = new Date(Date.UTC(year, month, 1));
  const total = new Date(Date.UTC(year, month + 1, 0)).getUTCDate();
  const blanks = (first.getUTCDay() + 6) % 7;
  const cells = Array.from({ length: total }, (_, i) => {
    const iso = new Date(Date.UTC(year, month, i + 1)).toISOString().slice(0, 10);
    const status = iso === date.start ? '출국' : iso === date.end ? '귀국' : iso > date.start && iso < date.end ? '체류' : '';
    const leave = date.leave.includes(iso);
    return `<div class="${status ? 'in-trip' : ''}"><time datetime="${iso}">${i + 1}</time>${status ? `<small>${status}</small>` : ''}${leave ? '<small>연차</small>' : ''}</div>`;
  }).join('');
  return `<h3>${year}년 ${month + 1}월</h3><div class="calendar" aria-label="월간 달력">
    ${[...'월화수목금토일'].map(w => `<strong>${w}</strong>`).join('')}${'<div aria-hidden="true"></div>'.repeat(blanks)}${cells}</div>
    <p>연차 ${date.leave.map(dated).join(', ')}. 출국일부터 인천 도착일까지 계산했어요.</p>`;
}

function Flight(date) {
  const { flight } = date;
  const airport = demo ? '가오슝' : '나하';
  return `<p><strong>성인 2명 직항 왕복 ${won(flight.fare)}</strong></p>
    <p><time datetime="${date.start}">${date.start}</time> 인천 ${flight.out[0]} 출발, ${airport} ${flight.out[1]} 도착<br>
    <time datetime="${date.end}">${date.end}</time> ${airport} ${flight.back[0]} 출발, 인천 ${flight.back[1]} 도착</p>
    <p>${demo ? '각 공항 현지 시각입니다.' : '한국과 오키나와는 시차가 없어요.'} ${escape(flight.bag)}</p>
    <p>조회일 ${escape(flight.seen)}. Google 항공편 왕복 선택 화면 기준입니다.</p>
    <a href="${escape(flight.url)}">같은 날짜 Google 항공편 조회</a>`;
}

function PriceDetails(date, stays) {
  return `<p>${date.flight.seen}에 확인한 항공 표시가에 아래 계획 예산을 더했어요. 400만 원 미만 예약 가능 여부는 미확인입니다.</p>
    <div class="cost-details">${stays.map(stay => `<article><h3>${stay.name}</h3><dl>
      <div><dt>항공</dt><dd>${won(date.flight.fare)}</dd></div>
      ${stay.costs.map(part => `<div><dt>${part.label}</dt><dd>${range(part.range)}</dd></div>`).join('')}
      <div class="cost-total"><dt>2인 합계</dt><dd>${range(cost(date, stay))}</dd></div></dl>
      <p class="quiet">숙박은 ${stay.days.length - 1}박, 렌터카와 식사는 ${stay.days.length}일 기준. 기름값, 통행료와 주차비는 경로 거리 × 180~350원/km에 20,000~55,000원을 더했어요.</p>
    </article>`).join('')}</div><p>합계 = 항공 + 숙박 + 차량 대여와 보험 + 기름값, 통행료와 주차비 + 식사 + 입장료와 체험비 + 위탁수하물 예비비.</p>`;
}

function CompareView(date, stay) {
  const available = data.dates.filter(item =>
    (!filters.leave || item.leave.length <= Number(filters.leave)) &&
    (!filters.fare || item.flight.fare <= Number(filters.fare)));
  const matching = item => item.stays.filter(option => !filters.stay || option.id === filters.stay);
  const selected = available.includes(date) ? date : available[0];
  const stays = selected ? matching(selected) : [];
  const count = demo ? available.length : available.reduce((total, item) => total + matching(item).length, 0);
  return `<div class="compare-view">
    <header class="page-intro"><p class="eyebrow">2027년 겨울 <span>/</span> 인천 출발</p><h1 tabindex="-1">${escape(data.city)}</h1>
      ${demo ? '<p>중앙공원역을 거점으로 항구와 치진을 둘러보는 일정이에요.</p>' : ''}
    </header>
    ${selected && !demo ? recommendation(selected) : ''}
    ${DateChooser(available, selected, stay)}
    ${selected && demo ? `<section class="demo-trip"><h2>중앙공원역 숙박</h2><p>${escape(selected.why)}</p>
      ${Metric('2인 항공 표시가', won(selected.flight.fare))}<p>${escape(selected.loss)}</p></section>` : ''}
    ${stays.length ? StayCompare(selected, stays, stay) : ''}
    ${Conditions(count)}
    ${!count ? '<section class="empty"><h2>조건에 맞는 여행이 없어요</h2><p>연차나 항공 예산 조건을 풀고 다시 비교해 보세요.</p><button class="stay-action" data-reset>모든 조건 초기화</button></section>' : ''}
    ${selected ? `<section class="evidence-section" aria-labelledby="evidence-title"><h2 id="evidence-title">비용과 일정 근거</h2>
      ${stays.length ? EvidenceNote('정확한 2인 예산과 산식', PriceDetails(selected, stays)) : ''}
      ${EvidenceNote('항공편 시간과 표시가', Flight(selected) + (demo ? '' : '<p>양방향 시각을 확인하고 연차 3일 이하인 후보를 비교했어요. 1월 4~7일의 더 낮은 표시가는 평일 4일이라 제외했어요.</p>'))}
      ${EvidenceNote('월간 달력과 연차 날짜', Calendar(selected))}
      ${demo ? EvidenceNote('날짜별 일정', `<ol>${selected.days.map(day => `<li>${escape(day)}</li>`).join('')}</ol>`) :
        EvidenceNote('이 장소를 같은 날에 묶은 이유와 출처', data.research.map(p => `<p>${escape(p)}</p>`).join('') +
        `<ul>${data.sources.map(source => `<li><a href="${escape(source.url)}">${escape(source.label)}</a></li>`).join('')}</ul>`)}
    </section>` : ''}
  </div>`;
}

function DayNav(date, stay, current) {
  return `<nav class="day-nav" aria-label="여행 일차">${stay.days.map((day, i) =>
    `<a data-nav id="nav-${i + 1}" href="${url(date, stay, i + 1)}" ${i + 1 === current ? 'aria-current="step"' : ''}>
      <strong>${i + 1}일차</strong><span>${i + 1 === current ? '선택됨' : shortDate(day.date)}</span>
    </a>`).join('')}</nav>`;
}

function dayTitle(day, index, length) {
  if (index === 1) return '나하 도착';
  if (index === length) return '나하공항으로';
  const sites = day.stops.filter(stop => ![0, 1, 3].includes(stop));
  if (sites.length === 2) {
    return sites[0] === 5 ? '비세에서 수족관으로' : '수족관과 비세';
  }
  return ({ 2: '만자모 해안 산책', 4: '츄라우미 수족관', 5: '비세 가로수길', 6: '후쿠슈엔 정원' })[sites[0]];
}

function LegRow(day, key, i) {
  const { min, km, source } = data.legs[key];
  const start = day.stops[i];
  const end = day.stops[i + 1];
  return `<li class="leg" data-leg="${key}">
    <span class="leg-order" aria-hidden="true">${i + 1}</span>
    <div><p class="leg-from">${data.stops[start][0]}에서</p><h3>${data.stops[end][0]}까지</h3>
      <p class="leg-meta">차량 ${min}분 / ${km.toFixed(1)}km</p>
      <a href="${escape(day.google[i])}" class="google-leg">Google 지도 길찾기</a>
      <a href="${escape(source)}" class="osrm-source">OSRM 경로</a>
    </div></li>`;
}

function Timeline(day, index, length, flight) {
  const places = {
    2: ['만자모 방문센터', '절벽 산책 약 60분. 방문센터 쪽에서 산책을 시작해요.'],
    4: ['해양박공원 북문 권역', '수족관과 공원 관람 2~3시간. 북문 권역을 기준으로 이동해요.'],
    5: ['비세 가로수길 입구', day.stops.includes(4) ? '입구에 차를 두고 30~60분 걸어요.' : '입구에 차를 두고 약 60분 걸어요.'],
    6: ['후쿠슈엔 정원', '연못과 정자를 약 1시간 둘러봐요. 숙소가 가까우면 걸어가도 좋아요.'],
  };
  const row = (when, title, note) => `<li><span>${when}</span><div><strong>${title}</strong><p>${note}</p></div></li>`;
  let rows;
  if (index === 1) {
    rows = row(flight.out[1], '나하 착륙', '입국과 렌터카 인수에 90분을 남겨 두세요.') +
      row('차량 인수 후', '나하 숙소로 이동', '숙소 권역 기준으로 약 15분 걸려요.');
  } else if (index === length) {
    rows = row('출발 2시간 전', '터미널 도착 목표', '차량 반납과 셔틀 이동 시간은 별도로 확보하세요.') +
      row(flight.back[0], '나하 출발', '한국에 돌아오는 항공편이에요.');
  } else {
    rows = row('09:00 목표', '숙소 출발', day.stops.includes(6) ? '나하 시내에서 보내는 날이에요.' : '점심 1시간과 주차 여유 30분을 별도로 잡아요.') +
      day.stops.slice(1, -1).map(stop => row('도착 후', ...places[stop])).join('') +
      row('관람 후', `${data.stopLabels[day.stops.at(-1)]}로 이동`, '도착 시각은 교통과 관람 시간에 따라 달라져요.');
  }
  const rainy = day.stops.includes(4) && day.stops.includes(5)
    ? '<p class="timeline-note"><strong>비가 많이 오면</strong> 비세 산책을 줄이고 수족관에 더 머무세요.</p>'
    : '';
  const photo = day.stops.includes(5) ? `<figure class="route-photo">
    <img loading="lazy" width="827" height="620" src="oka-assets/bise-photo.webp" alt="비세 마을의 후쿠기 나무 사이로 난 산책길">
    <figcaption>비세 후쿠기 가로수길. <a href="https://commons.wikimedia.org/wiki/File:Bise_Fukugi_Tree_Road_01.JPG">사진 Abasaa, 퍼블릭 도메인</a> (크기와 형식 변경)</figcaption>
  </figure>` : '';
  return `<section class="timeline" aria-labelledby="timeline-title"><h2 id="timeline-title">오늘의 시간표</h2>
    <ol>${rows}</ol>${day.localProgram?.length ? `<h3>${index === 1 ? '체크인 후 나하에서 보내는 첫 저녁' : '식사와 현지 산책'}</h3><ol>${day.localProgram.map(v=>row(escape(v.time),escape(v.title),escape(v.text)+(v.walk ? `<br><a href="${escape(v.walk)}">이 구간 도보 길찾기</a>` : ''))).join('')}</ol><p class="quiet">위 지도는 차량 구간입니다. 산책은 해당 구간의 도보 길찾기를 이용하세요. 식사와 체류 시간은 추천 일정입니다.</p>` : ''}${rainy}${photo}</section>`;
}

function RouteMap(day, airport) {
  const content = `<div class="map-content">
    <div id="route-map" class="route-map ${airport ? 'airport-map' : ''}" aria-label="차량 경로 지도"></div>
    <p id="map-status" role="status" class="map-status">지도 불러오는 중</p>
    <div class="map-actions" hidden></div>
    <ol class="route-key" aria-label="지도 방문 순서">${day.stops.map((stop, i) =>
      `<li><span>${i + 1}</span>${data.stopLabels[stop]}</li>`).join('')}</ol>
    <p class="map-credit"><a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a> / <a href="https://project-osrm.org/">OSRM</a> 차량 경로</p>
    <p class="quiet map-note">숙소 핀은 숙소 권역의 기준점이에요. 차량 시간에는 주차와 관람이 포함되지 않아요.</p>
  </div>`;
  return airport
    ? `<details id="airport-route" class="airport-route"><summary>공항 이동 지도 보기</summary>${content}</details>`
    : `<section class="map-section" aria-labelledby="map-title"><h2 id="map-title">차량 경로 지도</h2>${content}</section>`;
}

function DayView(date, stay, current) {
  const day = stay.days[current - 1];
  const arrival = current === 1;
  const departure = current === stay.days.length;
  const airport = arrival || departure;
  const first = data.stops[day.stops[1]][0];
  const target = arrival ? `${date.flight.out[1]} 나하 착륙` : departure ? `${date.flight.back[0]} 나하 출발` : '09:00 숙소 출발 목표';
  const hotel = stay.northNights ? `모토부 ${stay.northNights}박` : `나하 ${stay.days.length - 1}박`;
  return `<div class="day-view">
    <a class="back-link" data-nav href="${url(date, stay)}">숙박 비교로 돌아가기</a>
    <p class="day-context">${spanLabel(date)} / ${hotel}</p>
    ${DayNav(date, stay, current)}
    <header class="day-intro"><p class="eyebrow">${dated(day.date)} / ${current}일차</p>
      <h1 tabindex="-1">${dayTitle(day, current, stay.days.length)}</h1></header>
    <section class="departure-card" aria-labelledby="departure-title">
      <h2 id="departure-title">${target}</h2>
      <p>첫 이동 <strong>${first}</strong> / 차량 ${data.legs[day.legs[0]].min}분</p>
      <a href="${escape(day.google[0])}" class="stay-action">${Icon('pin')} 첫 구간 Google 지도</a>
      <p class="quiet">일정에 저장된 출발점과 도착점 기준이에요. 현재 위치는 사용하지 않아요.</p>
    </section>
    <div class="day-layout">
      ${RouteMap(day, airport)}
      <div>${Timeline(day, current, stay.days.length, date.flight)}
        <section class="legs" aria-labelledby="legs-title"><div class="section-heading"><h2 id="legs-title">구간별 길찾기</h2><p>총 ${duration(drive(day))}</p></div>
          <ol>${day.legs.map((key, i) => LegRow(day, key, i)).join('')}</ol></section>
        ${EvidenceNote('일정 메모와 방문 안내', `<p>${escape(day.notes.replace('지도 순서대로 수족관 관람에 2~3시간, 비세 가로수길에 30~60분을 둡니다.', '수족관 관람에 2~3시간, 비세 가로수길에 30~60분을 둡니다.'))}</p>
          <ul>${data.sources.filter(source => /공식/.test(source.label)).map(source => `<li><a href="${escape(source.url)}">${escape(source.label)}</a></li>`).join('')}</ul>`)}
      </div>
    </div>
  </div>`;
}

async function mountMap(day, container) {
  const status = $('#map-status');
  try {
    if (!window.L) throw new Error('Leaflet unavailable');
    geometry ??= loadJSON('oka-assets/segments.json').catch(error => {
      geometry = undefined;
      throw error;
    });
    const segments = await geometry;
    if (!container.isConnected) return;
    map = L.map(container, {
      attributionControl: false,
      scrollWheelZoom: false,
      trackResize: false,
      zoomAnimation: false,
    }).setView(data.stops[day.stops[0]].slice(1), 12);
    const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19 }).addTo(map);
    let loaded = false;
    let failed = false;
    tiles.on('loading', () => {
      loaded = false;
      failed = false;
    });
    tiles.on('tileload', () => { loaded = true; });
    tiles.on('tileerror', () => { failed = true; });
    tiles.on('load', () => {
      status.textContent = failed
        ? (loaded ? '지도 배경 일부를 불러오지 못했어요. 경로와 방문 순서는 볼 수 있어요.' : '지도 배경을 불러오지 못했어요. 경로와 방문 순서는 볼 수 있어요.')
        : '';
      status.hidden = !failed;
    });

    const paths = day.legs.map(key => L.polyline(segments[key].xy, {
      color: '#16634e', weight: 4, opacity: 1,
    }).addTo(map));
    const pins = [];
    for (const stop of new Set(day.stops)) {
      const [name, lat, lng] = data.stops[stop];
      const order = day.stops.flatMap((item, i) => item === stop ? [i + 1] : []).join('/');
      const marker = L.marker([lat, lng], {
        title: `${order}번 ${name}`, alt: name,
        icon: L.divIcon({
          className: 'map-pin',
          html: `<span class="pin-label">${order}</span>`,
          iconSize: [44, 44],
          iconAnchor: [22, 22],
        }),
      }).addTo(map);
      Object.assign(marker.getElement().dataset, { stop, order, lat, lng });
      marker.bindPopup(`${order}번 ${escape(name)}`, { autoPan: false });
      pins.push({ stop, marker });
    }
    const bounds = L.featureGroup([...paths, ...pins.map(pin => pin.marker)]).getBounds();
    const positionLabels = () => {
      const size = map.getSize();
      const occupied = [];
      for (const { marker } of pins) {
        const point = map.latLngToContainerPoint(marker.getLatLng());
        const fits = ([dx, dy]) => {
          const x = point.x + dx;
          const y = point.y + dy;
          return x >= 22 && x <= size.x - 22 && y >= 22 && y <= size.y - 22 &&
            occupied.every(other => Math.hypot(x - other.x, y - other.y) >= 46);
        };
        const [dx, dy] = pinOffsets.find(fits) ?? pinOffsets[0];
        occupied.push({ x: point.x + dx, y: point.y + dy });
        const pin = marker.getElement();
        pin.style.setProperty('--pin-x', `${dx}px`);
        pin.style.setProperty('--pin-y', `${dy}px`);
        pin.style.setProperty('--pin-distance', `${Math.hypot(dx, dy)}px`);
        pin.style.setProperty('--pin-angle', `${Math.atan2(dy, dx)}rad`);
      }
    };
    map.on('moveend', positionLabels);
    const showRoute = () => {
      map.closePopup();
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15, animate: false });
    };
    showRoute();
    positionLabels();
    const controls = $('.map-actions', container.parentElement);
    const action = (label, onClick) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = label;
      button.addEventListener('click', onClick);
      controls.append(button);
    };
    action('전체 경로', showRoute);
    for (const { stop, marker } of pins) {
      action(`${data.stopLabels[stop]} 확대`, () => {
        map.setView(marker.getLatLng(), 15, { animate: false });
        marker.openPopup();
      });
    }
    controls.hidden = false;
    if (window.ResizeObserver) {
      mapResize = new ResizeObserver(() => {
        if (container.clientWidth && container.clientHeight) map.invalidateSize({ pan: false });
      });
      mapResize.observe(container);
    }
  } catch {
    if (!container.isConnected) return;
    container.hidden = true;
    status.textContent = '지도를 불러오지 못했어요. 아래 방문 순서와 구간별 Google 지도를 확인하세요.';
  }
}

function render(focus, keepConditions = false) {
  const { date, stay, day } = readLocation();
  if (map) {
    mapResize?.disconnect();
    map.remove();
    map = undefined;
  }
  document.body.dataset.mode = day ? 'day' : 'compare';
  app.innerHTML = day ? DayView(date, stay, day) : CompareView(date, stay);
  app.hidden = false;
  $('#travel-fallback').hidden = true;
  if (keepConditions && $('#conditions')) $('#conditions').open = true;
  if (day) {
    const container = $('#route-map');
    const airport = $('#airport-route');
    if (airport) {
      const openMap = () => {
        if (!airport.open) return;
        airport.removeEventListener('toggle', openMap);
        mountMap(stay.days[day - 1], container);
      };
      airport.addEventListener('toggle', openMap);
    } else {
      mountMap(stay.days[day - 1], container);
    }
  }
  if (focus) ($(focus) ?? $('#conditions-summary') ?? $('h1', app)).focus({ preventScroll: true });
}

function routeTo(href, focus) {
  history.pushState(null, '', href);
  render(focus);
  if (focus === 'h1') window.scrollTo(0, 0);
}

app.addEventListener('click', event => {
  const link = event.target.closest('a[data-nav]');
  if (link && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey && event.button === 0) {
    event.preventDefault();
    routeTo(link.href, link.id.startsWith('date-') ? '#' + link.id : 'h1');
    return;
  }
  const button = event.target.closest('button[data-clear], button[data-reset]');
  if (!button) return;
  if (button.dataset.clear) filters[button.dataset.clear] = '';
  else filters = { ...defaults };
  render('#conditions-summary', $('#conditions').open);
});

app.addEventListener('change', event => {
  if (!Object.hasOwn(defaults, event.target.id)) return;
  filters[event.target.id] = event.target.value;
  render('#' + event.target.id, true);
});

function demoData(trips) {
  const trip = trips.find(item => item.airport === 'KHH');
  const leave = [];
  for (const date = localDate(trip.start); date <= localDate(trip.end); date.setUTCDate(date.getUTCDate() + 1)) {
    if (date.getUTCDay() % 6) leave.push(date.toISOString().slice(0, 10));
  }
  return {
    city: `${trip.city} 항구와 치진을 천천히 걷는 겨울 여행`,
    dates: [{ ...trip, leave, stays: [], flight: trip }],
  };
}

async function start() {
  if (new URLSearchParams(location.search).has('offline')) return;
  try {
    if (demo && new URLSearchParams(location.search).has('failure')) throw new Error('Demo failure');
    const raw = await loadJSON(demo ? 'trips.json' : 'oka-assets/travel-data.json');
    data = demo ? demoData(raw) : raw;
    const { date, stay, day } = readLocation();
    const legacy = /^#F\d+-\d+/.test(location.hash);
    if (legacy) history.replaceState(null, '', url(date, stay, day));
    if (demo && new URLSearchParams(location.search).has('empty')) filters.fare = '1000000';
    render();
    if (legacy) window.scrollTo(0, 0);
    addEventListener('popstate', () => render('h1'));
  } catch {
    $('#travel-error').hidden = false;
  }
}

start();
