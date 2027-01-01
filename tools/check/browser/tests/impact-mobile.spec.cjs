const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('pier measurements and step buttons at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:860});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact/index.html');
    await expect(page.locator('#trial')).toBeEnabled();
    await page.selectOption('#trial','substeps');
    await page.locator('#prev').tap();
    await expect(page.locator('#step')).toContainText('9/10');
    await page.locator('#next').tap();
    await page.getByRole('button',{name:'角色贴墙'}).tap();
    await expect(page.locator('#reading')).toContainText('侧撞');
    await page.evaluate(()=>scrollTo(0,0));
    await screenshot(page,info,'impact-'+width,page.locator('main'));
    for(const b of await page.locator('nav button').all()){
      await b.tap();
      expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
    }
    await page.locator('#reset').tap();
    await expect(page.locator('#trial')).toHaveValue('discrete');
  });
}

for(const width of [320,390]){
  test('drag the wall, reset and compare the oblique trial at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:840});
    await page.goto('/code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact/sweep.html');
    await expect(page.locator('#report')).toContainText('漏掉');
    await screenshot(page,info,'sweep-'+width,page.locator('main'));
    await page.tap('[data-n="2"]');
    await expect(page.locator('#report')).toContainText('时刻 10 ms');
    await page.tap('[data-n="3"]');
    const box=await page.locator('#drag').boundingBox();
    const x=box.x+box.width/2,y=box.y+box.height/2;
    const cdp=await page.context().newCDPSession(page);
    const send=(type,dx)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x:x+dx,y}]});
    await send('touchStart',0);
    await send('touchMove',22);
    await send('touchEnd');
    await expect(page.locator('#report')).toContainText('13.333 ms');
    const firstWall=Number(await page.locator('#wall').inputValue());
    await send('touchStart',22);
    await send('touchMove',30);
    await send('touchEnd');
    await expect(page.locator('#report')).toContainText('13.333 ms');
    await expect.poll(async()=>Number(await page.locator('#wall').inputValue())).toBeGreaterThan(firstWall);
    await page.tap('#reset');
    await expect(page.locator('#wall')).toHaveValue('1000');
    await send('touchStart',-85);
    // End a deliberate scroll at rest. A tap during a fling just brakes the page.
    for(let i=1;i<=7;i++)
      await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x-85,y:y-15*i}]});
    await page.waitForTimeout(150);
    await send('touchEnd',0);
    await expect.poll(()=>page.evaluate(()=>window.scrollY)).toBeGreaterThan(0);
    await page.tap('a[href$="bounce"]');
    await expect(page.locator('#reading')).toContainText('速度 (-2, 3)');
    await page.tap('a[href="sweep.html"]');
    await expect(page.locator('#report')).toContainText('漏掉');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
