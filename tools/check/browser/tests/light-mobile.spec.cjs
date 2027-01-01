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
