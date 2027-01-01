const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('touch compares IK reach, stepping and reset at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose/index.html');
    await expect(page.locator('#lab')).toBeVisible();
    await page.getByRole('button',{name:'逐帧 IK'}).tap();
    await expect(page.locator('#mm')).toHaveText('0.00');
    await page.getByRole('button',{name:'短臂'}).tap();
    await expect(page.locator('#mm')).toHaveText('80.00');
    await screenshot(page,info,'pose-'+width,page.locator('main'));
    await page.tap('#prev');
    await expect(page.locator('#scrub')).toHaveValue('29');
    await page.tap('#next');
    await page.tap('#reset');
    await expect(page.locator('#mm')).toHaveText('93.04');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}

for(const width of [320,390]){
  test('drag the handle, change solution and compare capture at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose/reach.html');
    const at=id=>page.locator('#'+id);
    await expect(at('explain')).toContainText('93.04 mm');
    await screenshot(page,info,'reach-'+width,page.locator('main'));
    const box=await at('handle').boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    const cdp=await page.context().newCDPSession(page);
    const touch=(type,dy=0)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y:y+dy}]});
    await touch('touchStart');
    await touch('touchMove',-34);
    await touch('touchEnd');
    await expect.poll(async()=>Number(await at('frame').inputValue())).toBeLessThan(30);
    await at('reset').tap();
    await expect(at('frame')).toHaveValue('30');
    await page.locator('[data-mode="key"]').tap();
    await at('worst').tap();
    await expect(at('frame')).toHaveValue('38');
    await at('lag').tap();
    await at('archive').tap();
    await expect(at('mm')).toHaveText('43.66');
    await at('experiment').tap();
    await expect(at('frame')).toHaveValue('34');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
