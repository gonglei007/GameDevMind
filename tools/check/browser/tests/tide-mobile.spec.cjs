const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('tide controls, detour and editor at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:800});
    await page.goto('/code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level/index.html');
    await expect(page.locator('#chart .tile')).toHaveCount(77);
    await page.locator('[data-id="2"]').tap();
    for (const dir of 'RRR') await page.locator('[data-dir='+dir+']').tap();
    await expect(page.locator('#message')).toContainText('能看到灯');
    await page.locator('[data-dir=U]').tap();
    await expect(page.locator('#message')).toContainText('闸窄');
    await screenshot(page,info,'tide-'+width);
    for (const dir of 'RRRUULLLRRRDDRR') await page.locator('[data-dir='+dir+']').tap();
    await expect(page.locator('#task')).toHaveText('已携灯回港');
    await page.locator('summary').tap();
    await page.locator('#screen').tap();
    await expect(page.locator('#preview')).toContainText('灯被遮挡');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
    await page.locator('#apply').tap();
    await expect(page.locator('#remaining')).toHaveText('余 18 步');
    await expect(page.locator('#task')).toHaveText('先取灯，再回港');
  });
}

for(const width of [320,390])test('review and resume a route by touch at '+width,async({page},info)=>{
  await page.setViewportSize({width,height:844});
  await page.goto('/code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level/margin.html');
  const at=id=>page.locator('#'+id);
  await expect(at('reading')).toContainText('Unity 留档');
  await screenshot(page,info,'margin-'+width,page.locator('main'));
  await at('south').tap();
  await expect(at('result')).toContainText('第 4 步首次来不及');
  await at('next').tap();
  await expect(at('step')).toHaveValue('10');
  await at('preset-both').tap();
  await expect(at('fork')).toBeDisabled();
  await at('reset').tap();
  await expect(at('step')).toHaveValue('5');
  await expect(at('fork')).toHaveAttribute('aria-pressed','true');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  await at('resume').tap();
  await expect(at('remaining')).toHaveText('余 11 步');
  await page.locator('[data-dir=L]').tap();
  await expect(at('remaining')).toHaveText('余 10 步');
  await at('review').tap();
  await expect(at('result')).toContainText('刚好够');
});
