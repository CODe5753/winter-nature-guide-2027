import json,sys
from pathlib import Path
from urllib.parse import urlencode,urlsplit,parse_qs
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1];base=sys.argv[1].rstrip('/');count=segments=0
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome');p=b.new_page(viewport={'width':390,'height':844})
 for c in 'oka cts khh pqc hkt sin'.split():
  d=json.loads((P/'lodgings'/f'{c}.json').read_text());
  for plan in d['plans']:
   p.goto(f'{base}/{c}.html?'+urlencode({'date':plan['dateId'],'stay':plan['stayId']}),wait_until='domcontentloaded');p.wait_for_selector('#travel-app:not([hidden])');card=p.locator('#open-'+plan['stayId']).locator('xpath=ancestor::article[1]');hp=card.locator('.hotel-plan');assert '만 원' in hp.locator(':scope>b').inner_text();links=hp.locator('.hotel-mini a');assert links.count()==len(plan['segments']);
   for i,s in enumerate(plan['segments']):
    u=urlsplit(links.nth(i).get_attribute('href'));q=parse_qs(u.query);assert u.hostname.endswith('agoda.com') and q['checkIn']==[s['in']] and q['checkOut']==[s['out']] and q['adults']==['2'] and q['rooms']==['1'];segments+=1
   hp.locator('summary').click();assert hp.locator('article').count()==links.count() and hp.locator('.budget-line').count()>=len(plan['costs']);assert p.evaluate('document.documentElement.scrollWidth')<=390;count+=1
 print('PASS',count,'date/stay totals;',segments,'dated segments, guest/room links, review and expense disclosures');assert count==24
