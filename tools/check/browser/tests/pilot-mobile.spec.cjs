const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('touch inspects short press, paired commands and boundary at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input/index.html');
    await page.locator('nav button').nth(1).tap();
    await expect(page.locator('#pending')).toHaveText('2 条');
    await screenshot(page,info,'pilot-'+width,page.locator('main'));
    await page.tap('#next');
    await expect(page.locator('#note')).toContainText('413 ms → 第 21 步');
    await page.locator('.presets button').first().tap();
    await expect(page.locator('#pressed')).toHaveText('105 ms');
    await page.locator('.presets button').last().tap();
    await expect(page.locator('#note')).toContainText('800 ms → 第 40 步');
    await page.locator('nav button').first().tap();
    await expect(page.locator('#note')).toContainText('按帧复制 2 次');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}

for(const width of [320,390]){
  test('drag time and direction on touch, restore sample and compare at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input/timing.html');
    const at=id=>page.locator('#'+id);
    await expect(at('t')).toHaveValue('233');
    await screenshot(page,info,'timing-'+width,page.locator('main'));
    const cdp=await page.context().newCDPSession(page);
    const drag=async(id,dx)=>{
      await at(id).scrollIntoViewIfNeeded();
      const b=await at(id).boundingBox();
      const x=b.x+b.width/2,y=b.y+b.height/2;
      const touch=(type,d=0)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x:x+d,y}]});
      await touch('touchStart');
      await touch('touchMove',dx);
      await touch('touchEnd');
    };
    await drag('pin',28);
    await expect.poll(async()=>Number(await at('t').inputValue())).toBeGreaterThan(240);
    await at('reset').tap();
    await expect(at('t')).toHaveValue('233');
    await drag('knob',-54);
    await expect(at('match')).toContainText('只有模型');
    await at('samples-Half').tap();
    await expect(at('movement')).toContainText('2.000 米');
    await at('archive').tap();
    await expect(at('pending')).toHaveText('1 条');
    await at('experiment').tap();
    await expect(at('t')).toHaveValue('233');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
