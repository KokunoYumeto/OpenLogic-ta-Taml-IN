#!/usr/bin/env python3
"""Render actual packaged XHTML/SVG with Chromium and retain bounded QA receipts."""
from pathlib import Path
import argparse,hashlib,json,zipfile,datetime
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops

def main():
 p=argparse.ArgumentParser();p.add_argument('--epub',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--browser',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);a.work.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(a.epub) as z:z.extractall(a.work);paths=sorted(n for n in z.namelist() if '/content/' in n and n.endswith('.xhtml'))
 record={'epub':a.epub.name,'sha256':hashlib.sha256(a.epub.read_bytes()).hexdigest(),'checked_utc':datetime.datetime.now(datetime.UTC).isoformat(),'documents':[],'screenshots':[]}
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=str(a.browser.resolve()),args=['--no-sandbox','--disable-dev-shm-usage']);record['browser']=browser.version
  page=browser.new_page(viewport={'width':1400,'height':1000},device_scale_factor=2)
  for path in paths:
   page.goto((a.work/path).resolve().as_uri(),wait_until='load',timeout=180000);page.evaluate('document.fonts.ready');page.wait_for_function('Array.from(document.images).every(i=>i.complete)',timeout=120000)
   info=page.evaluate('''() => ({images:Array.from(document.images).map(i=>({src:i.getAttribute('src'),alt:i.alt,naturalWidth:i.naturalWidth,naturalHeight:i.naturalHeight,width:i.getBoundingClientRect().width,height:i.getBoundingClientRect().height})),mglyph:document.getElementsByTagNameNS('http://www.w3.org/1998/Math/MathML','mglyph').length,math:document.getElementsByTagNameNS('http://www.w3.org/1998/Math/MathML','math').length,mathTables:document.querySelectorAll('.math-image-table').length,bodyWidth:document.body.getBoundingClientRect().width,scrollWidth:document.documentElement.scrollWidth})''')
   assert info['mglyph']==0
   assert all(i['naturalWidth']>0 and i['naturalHeight']>0 and i['width']>0 and i['height']>0 for i in info['images']),(path,[i for i in info['images'] if not i['width']])
   info['path']=path;record['documents'].append(info);prefix=Path(path).stem
   cases=[]
   if info['images']:
    cases.append(('first-proof',page.locator('img').first))
    largest=max(range(len(info['images'])),key=lambda i:info['images'][i]['naturalWidth']);cases.append(('widest-proof',page.locator('img').nth(largest)))
   if info['mathTables']:cases.append(('mixed-math-table',page.locator('.math-image-table').first))
   tower=page.locator('xpath=//*[local-name()="math"][.//*[local-name()="mo" and text()="⋰"]]')
   if tower.count():cases.append(('power-tower',tower.first))
   relation=page.locator('img[src*="stmary"]')
   if relation.count():cases.append(('stmary-inline-relation',relation.first.locator('xpath=ancestor::*[contains(@class,"math-image-layout")][1]')))
   for label,locator in cases:
    target=a.output/(prefix+'-'+label+'.png');locator.screenshot(path=str(target),timeout=60000)
    with Image.open(target) as im:
     rgb=im.convert('RGB');bbox=ImageChops.difference(rgb,Image.new('RGB',rgb.size,'white')).getbbox();assert bbox is not None,(label,'blank screenshot');size=list(rgb.size)
    record['screenshots'].append({'file':target.name,'case':label,'document':path,'pixels':size,'nonwhite_bbox':list(bbox),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
   flow=page.locator('.intertext-flow')
   if flow.count():
    page.set_viewport_size({'width':800,'height':1000});page.evaluate('document.fonts.ready')
    metrics=flow.first.evaluate('''n=>{const td=n.closest('td');return {fragments:Array.from(n.getClientRects()).map(r=>r.toJSON()),cell:td.getBoundingClientRect().toJSON(),cellScrollWidth:td.scrollWidth,cellClientWidth:td.clientWidth}}''')
    assert metrics['cellScrollWidth']<=metrics['cellClientWidth']+1,metrics
    assert len(metrics['fragments'])>=2,metrics
    target=a.output/(prefix+'-wrapped-caption-800px.png');flow.first.locator('xpath=ancestor::*[local-name()="table"][1]').screenshot(path=str(target),timeout=60000)
    record['screenshots'].append({'file':target.name,'case':'source-caption-reflow-800px','document':path,'metrics':metrics,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    page.set_viewport_size({'width':1400,'height':1000})
  page.goto((a.work/'OEBPS/title.xhtml').resolve().as_uri(),wait_until='load');page.evaluate('document.fonts.ready');title=page.locator('body').inner_text();assert 'GPT-6 Astra Pro (OpenAI)' in title and 'ChatGPT Pro' in title
  target=a.output/'title-credits.png';page.screenshot(path=str(target),full_page=True);record['screenshots'].append({'file':target.name,'case':'credits','sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
  browser.close()
 (a.output/'BROWSER_CHECK.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'epub':record['epub'],'images':sum(len(d['images']) for d in record['documents']),'math':sum(d['math'] for d in record['documents']),'screenshots':len(record['screenshots']),'browser':record['browser']}))
if __name__=='__main__':main()
