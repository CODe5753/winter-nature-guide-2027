"""Exercise all 24 actual disclosures, not merely the existence of a summary button."""
import json,re,sys
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];base=sys.argv[1].rstrip('/')+'/';count=0
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome');p=b.new_page(viewport={'width':390,'height':844});
 for code in ['oka','cts','khh','pqc','hkt','sin']:
  d=json.loads((root/('oka-assets/travel-data.json' if code=='oka' else f'guides/{code}.json')).read_text());
  for t in d['dates']:
   p.goto(base+code+'.html?'+urlencode({'date':t.get('id') or t['start']}),wait_until='domcontentloaded');p.wait_for_selector('#travel-app:not([hidden])');cards=p.locator('#travel-app .stay-card');assert cards.count()==len(t['stays'])
   for i,s in enumerate(t['stays']):
    c=cards.nth(i);m=c.locator('.stay-budget');highlight=m.locator(':scope > strong').inner_text();assert re.search(r'[0-9]',highlight) and '비용 항목 보기' not in highlight,highlight
    m.locator('.budget-open > summary').click(); amounts=m.locator('.budget-open .budget-line dd b').all_inner_texts();total=m.locator('.budget-total').inner_text();assert m.locator('.budget-line').count()>=6 and p.evaluate('document.documentElement.scrollWidth')==390
    if code=='oka':
     fare=t['flight']['fare'];expected=[fare+sum(r['range'][k] for r in s['costs']) for k in [0,1]];assert all(f'{v:,}' in total for v in expected);assert amounts[0]==f'{fare:,}원'
    else:
     assert amounts[0]==re.search(r'[\d,]+원',t['fare'])[0] and total.startswith(amounts[0]) and total.endswith('+ @') and highlight==total;assert s['cost'] in m.inner_text();x=' '.join(amounts)
     if code=='cts':assert amounts[4] in total
     if code=='sin' and not i:assert '25~45싱가포르달러' in total and '55~75싱가포르달러' in m.locator('.budget-option').inner_text()
     if code=='khh' and i:assert '15,670대만달러' not in total and '15,670대만달러' in m.locator('.budget-option').inner_text()
     if code=='khh' and i:assert '15,670대만달러' in x
     if code=='hkt':assert ('650바트' if i else '1,000바트') in x
     if code=='hkt' and '3,950' in s['cost']:assert '7,900바트부터' in x
     if code=='pqc':assert any(a in x for a in ('9,072,000동','12,096,000동','1,260달러','1,680달러'))
     if code=='cts':assert f"{(4920 if int(t['nights'])==3 else 8120)+5040+(0 if i else 4920):,}엔" in x
     if code=='sin':assert '30싱가포르달러' in x
    count+=1;m.locator('.budget-open > summary').click()
 assert count==24; print(f'PASS: {count} collapsed summaries and itemized budgets at 390px')
