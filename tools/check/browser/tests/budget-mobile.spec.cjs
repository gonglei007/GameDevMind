const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('change a voyage by touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:820});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design/budget.html');
    await page.locator('#light').tap();
    await page.locator('#hint').tap();
    await expect(page.locator('#preview')).toContainText('无法返港');
    await page.locator('#light').tap();
    await expect(page.locator('#where')).toContainText('搁浅');
    await page.locator('#undo').tap();
    await page.locator('#direct').tap();
    await page.locator('#light').tap();
    await expect(page.locator('#record')).toContainText('结算 5');
    await page.locator('summary').tap();
    await page.locator('[data-map=cape]').tap();
    await expect(page.locator('#result')).toContainText('拒绝扣费');
    await page.locator('[data-plan=DLL]').tap();
    await expect(page.locator('#origin')).toContainText('岬角 DLL');
    await expect(page.locator('#record')).toContainText('达标');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
    await screenshot(page,info,'budget-'+width,page.locator('main'));
    await page.locator('#again').tap();
    await expect(page.locator('#undo')).toBeDisabled();
  });
}
