const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('touch checks the clipped ring and sample overlay at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal/index.html');
    await expect(page.locator('#viewer')).toBeVisible();
    await page.getByRole('button',{name:'镜头推近'}).tap();
    await expect(page.locator('#out')).toHaveText('136');
    await page.tap('#dots');
    await expect(page.locator('#hit')).toHaveText('224');
    await screenshot(page,info,'signal-'+width,page.locator('main'));
    await page.tap('#layer');
    await expect(page.locator('#layer')).toHaveAttribute('aria-pressed','false');
    await page.tap('#reset');
    await page.getByRole('button',{name:'边长减半'}).tap();
    await expect(page.locator('#hit')).toHaveText('144');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}

for(const width of [320,390]){
  test('drag the warning probe and switch the same exit at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal/spray.html');
    const at=id=>page.locator('#'+id);
    await expect(at('rgb')).toContainText('D = 0');
    await screenshot(page,info,'spray-'+width,page.locator('main'));
    const box=await at('handle').boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    const cdp=await page.context().newCDPSession(page);
    const touch=(type,dy=0)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y:y+dy}]});
    await touch('touchStart');
    await touch('touchMove',-32);
    await touch('touchEnd');
    await expect.poll(async()=>Number(await at('angle').inputValue())).toBeLessThan(330);
    await at('reset').tap();
    await expect(at('angle')).toHaveValue('330');
    await at('trial-few').tap();
    await expect(at('rgb')).toContainText('D = 180');
    await at('lower').tap();
    await expect(at('rgb')).toContainText('D = 7');
    await at('archive').tap();
    await expect(at('hit')).toHaveText('101');
    await expect(at('sample')).toContainText('67.5°');
    await at('model').tap();
    await expect(at('hits')).toContainText('达线 101');
    await expect(at('angle')).toHaveValue('67');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
