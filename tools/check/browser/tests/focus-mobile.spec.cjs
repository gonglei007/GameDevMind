const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('inspect the lantern at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:820});
    await page.goto('/code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art/focus.html');
    await page.locator('[data-design=wide]').tap();
    await expect(page.locator('#projection')).toContainText('全遮住');
    await page.locator('[data-design=trim]').tap();
    await expect(page.locator('#answer')).toContainText('8.9 px');
    await page.locator('[data-frame=low]').tap();
    await expect(page.locator('#values')).toContainText('17 个');
    await page.locator('#marks').tap();
    await expect(page.locator('#boxes')).toBeHidden();
    await page.locator('#align').tap();
    await expect(page.locator('#match')).toContainText('16.8 px');
    await page.locator('#reset').tap();
    await expect(page.locator('#boxes')).toBeVisible();
    await expect(page.locator('#column')).toBeVisible();
    const frame=await page.locator('#still').boundingBox();
    const col=await page.locator('#column').boundingBox();
    expect(Math.abs(col.x+col.width/2-frame.x-frame.width*699.5/960)).toBeLessThan(1);
    await expect(page.locator('#match')).toContainText('33.3 px');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
    await screenshot(page,info,'focus-'+width,page.locator('main'));
  });
}
