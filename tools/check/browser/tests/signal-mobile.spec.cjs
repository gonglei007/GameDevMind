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
