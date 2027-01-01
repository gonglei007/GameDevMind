const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('guard touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:800});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/index.html');
    const wait=page.locator('[data-key="."]');
    await wait.tap();
    await page.locator('[data-key=B]').tap();
    await expect(page.locator('.cell.box')).toHaveCount(1);
    await expect(page.locator('#trail li').first()).toContainText('(3,1)');
    await page.locator('#reset').tap();
    for(let i=0;i<4;i++) await wait.tap();
    await screenshot(page,info,'guard-'+width);
    await page.locator('[data-key=D]').tap();
    await expect(page.locator('#action')).toHaveText('取消攻击');
    await page.locator('summary').tap();
    await page.selectOption('#run','quick');
    await page.locator('#load').tap();
    for(let i=0;i<4;i++) await page.locator('#next').tap();
    await expect(wait).toBeDisabled();
    await expect(page.locator('#action')).toHaveText('命中');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}

for (const width of [320,390]) {
  test('path touch and unreachable recovery at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:800});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/path.html');
    await expect(page.locator('#price')).toBeInViewport();
    await page.selectOption('#pick','bfs');
    await expect(page.locator('#why')).toContainText('2 步，代价 6');
    await page.selectOption('#pick','star');
    await page.fill('#price','2');
    await expect(page.locator('#why')).toContainText('2 步，代价 3');
    await page.tap('#shut');
    await expect(page.locator('#why')).toContainText('不可达');
    await expect(page.locator('polyline')).toHaveCount(0);
    await page.locator('#tiles button').nth(8).tap();
    await expect(page.locator('#why')).toContainText('2 步，代价 2');
    await page.tap('#reset');
    await page.tap('#back');
    await expect(page.locator('#progress')).toHaveText('8 / 9');
    await page.tap('#bfs');
    await expect(page.locator('#why')).toContainText('2 步，代价 6');
    await page.tap('#reset');
    await screenshot(page,info,'path-'+width);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
