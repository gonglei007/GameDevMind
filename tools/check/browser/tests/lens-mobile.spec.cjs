const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('compare miss, margin and cut by touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens/index.html');
    const jump=page.locator('.keys button');
    await jump.first().tap();
    await expect(page.locator('.count').first()).toHaveText('1321 / 1978 px');
    await screenshot(page,info,'lens-'+width,page.locator('main'));
    await jump.nth(2).tap();
    await expect(page.locator('article').first().locator('b').nth(2)).toHaveText('侵入');
    await page.getByRole('button',{name:'球扫收放'}).tap();
    await expect(page.locator('article').first().locator('b').nth(2)).toHaveText('净空');
    await jump.last().tap();
    await page.tap('#back');
    await expect(page.locator('#index')).toHaveText('39');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}

for(const width of [320,390]){
  test('touch changes pose and the wall on the plan at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens/space.html');
    await expect(page.locator('#lab')).toBeVisible();
    await screenshot(page,info,'space-'+width,page.locator('main'));
    await page.getByRole('button',{name:'中心射线'}).tap();
    await expect(page.locator('#visible')).toHaveText('可见 1321 / 1978 px');
    await page.locator('nav button').nth(1).tap();
    await expect(page.locator('#arm')).toHaveText('3.084 m');
    const box=await page.locator('[data-wall]').boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    const cdp=await page.context().newCDPSession(page);
    const send=(type,dx)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x:x+dx,y}]});
    await send('touchStart',0);
    await send('touchMove',56);
    await send('touchEnd');
    await expect(page.locator('#state')).toContainText('参数已改');
    await expect(page.locator('#ball')).toHaveText('未命中');
    await page.tap('#reset');
    await expect(page.locator('#arm')).toHaveText('3.084 m');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
