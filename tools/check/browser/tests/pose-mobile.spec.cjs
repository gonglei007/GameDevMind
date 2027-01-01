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
