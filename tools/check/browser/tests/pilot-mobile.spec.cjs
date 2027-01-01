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
