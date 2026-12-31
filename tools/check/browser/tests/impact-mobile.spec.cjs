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
