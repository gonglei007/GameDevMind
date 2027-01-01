const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('inspect original and half resolution on touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:820});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light/index.html');
    await page.locator('#viewer').waitFor();
    await page.getByRole('button',{name:'半分辨率'}).tap();
    await page.selectOption('#point','5');
    await expect(page.locator('#xyA')).toHaveText('(337, 220)');
    await expect(page.locator('#xyB')).toHaveText('(168, 110)');
    await expect(page.locator('#rgbB')).toHaveText('201, 96, 68');
    await screenshot(page,info,'light-'+width,page.locator('main'));
    await page.locator('#stage').tap({position:{x:3,y:3}});
    await expect(page.locator('#point')).toHaveValue('custom');
    await page.locator('#flip').tap();
    await expect(page.locator('#left')).toContainText('480');
    const rect=await page.locator('#range').boundingBox();
    await page.touchscreen.tap(rect.x+rect.width*.75,rect.y+rect.height/2);
    expect(Number(await page.locator('#range').inputValue())).toBeGreaterThan(60);
    for(const b of await page.locator('nav button').all()){
      await b.tap();
      expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
    }
  });
}

for(const width of [320,390]){
  test('drag sunlight, reset and check the original tower at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:820});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light/shade.html');
    await screenshot(page,info,'shade-'+width,page.locator('main'));
    const box=await page.locator('#sunHandle').boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    const cdp=await page.context().newCDPSession(page);
    const touch=(type,dy=0)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y:y+dy}]});
    await touch('touchStart');
    await touch('touchMove',42);
    await touch('touchEnd');
    await expect.poll(async()=>Number(await page.locator('#angle').inputValue())).toBeGreaterThan(60);
    await page.tap('#reset');
    await expect(page.locator('#angleText')).toHaveText('46.8°');
    await page.tap('#adjust');
    await expect(page.locator('#verdict')).toContainText('投影保留');
    await page.tap('#excess');
    await expect(page.locator('#verdict')).toContainText('投影丢失');
    await page.tap('a[href$="=band"]');
    await expect(page.locator('#rgbA')).toHaveText('109, 44, 39');
    await page.tap('a[href="shade.html"]');
    await expect(page.locator('#angleText')).toHaveText('46.8°');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
