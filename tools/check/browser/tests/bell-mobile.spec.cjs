const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [390,320])test('drag source across listener and reset at '+width,async({page},info)=>{
  await page.setViewportSize({width,height:844});
  await page.goto('/code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio/index.html');
  const at=id=>page.locator('#'+id);
  await expect(at('match')).toContainText('Unity · far');
  await screenshot(page,info,'bell-'+width,page.locator('main'));
  const map=at('map');
  await map.scrollIntoViewIfNeeded();
  const b=await map.boundingBox(),x=b.x+b.width/2,y=b.y+158*b.height/318;
  const cdp=await page.context().newCDPSession(page);
  const send=(type,dx)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x:x+dx*b.width/360,y}]});
  await send('touchStart',66);
  // Finish the drag at rest, so Chromium does not treat it as a fling.
  for(let i=1;i<=8;i++) await send('touchMove',66-i*16.5);
  await page.waitForTimeout(150);
  await send('touchEnd');
  await expect(at('x')).toHaveValue('-6');
  await expect(at('meters').locator('div').first()).toContainText('0.044194');
  await at('reset').tap();
  await expect(at('match')).toContainText('Unity · far');
  await at('caseB').tap();
  await expect(at('gain')).toHaveValue('50');
  await expect(at('x')).toBeFocused();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  expect(await at('records').evaluate(el=>el.scrollWidth-el.clientWidth)).toBeLessThanOrEqual(1);
});
