"""Read back every published destination and date/stay/day view."""
import sys,json,re
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];base=sys.argv[1].rstrip('/')+'/';regions='cts khh pqc hkt sin'.split(); records=[]
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome');p=b.new_page(viewport={'width':390,'height':844});p.route('https://tile.openstreetmap.org/**',lambda r:r.abort());errors=[];p.on('pageerror',lambda e: errors.append(str(e)));r=p.goto(base+'index.html',wait_until='domcontentloaded');assert r.ok;urls=p.locator('.entry').evaluate_all('(a)=>a.map(x=>x.getAttribute("href"))');assert set(urls)=={x+'.html' for x in ['oka']+regions};p.goto(base+'oka.html?date=2027-01-20&stay=naha&day=1');p.wait_for_selector('.timeline');assert '마키시' in p.locator('.timeline').inner_text();
 for c in regions:
  d=json.loads((ROOT/'guides'/f'{c}.json').read_text());r=p.goto(base+c+'.html',wait_until='domcontentloaded');assert r.ok; expected=sum(len(s['days']) for date in d['dates'] for s in date['stays']);assert p.locator('.detail').count()==expected;ids=p.locator('.detail').evaluate_all('(xs)=>xs.map(x=>x.id)');
  for ident in ids:
   p.evaluate('(v)=>location.hash=v',ident);p.wait_for_selector('#'+ident+':visible');assert p.locator('.detail:visible').count()==1;assert p.locator('#'+ident+' .departure-card a').get_attribute('href').startswith('https://');assert p.evaluate('document.documentElement.scrollWidth')<=390
  p.reload(wait_until='domcontentloaded');p.wait_for_selector('#'+ids[-1]+':visible');p.locator('.detail:visible > a').first.click();p.wait_for_selector('.compare:visible');p.go_back();p.wait_for_selector('#'+ids[-1]+':visible');records.append([c,len(d['dates']),sum(len(t['stays']) for t in d['dates']),len(ids)])
 assert not errors,errors;print(json.dumps(records));b.close()
