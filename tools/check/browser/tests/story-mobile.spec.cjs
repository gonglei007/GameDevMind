const {test,expect,screenshot} = require('../helpers.cjs');
for (const width of [320,390]) {
  test('story touch and checkpoint '+width,async ({page},info)=>{
    await page.setViewportSize({width,height:800});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story/index.html');
    const tap = name => page.getByRole('button',{name}).tap();
    await tap('翻看值夜簿');
    await tap('留油去东堤');
    await tap('跳过演出');
    await expect(page.locator('#line')).toContainText('我想回头找她');
    await tap('点亮东堤再靠岸');
    await page.reload();
    await expect(page.locator('#stats')).toContainText('结算 5 分');
    await expect(page.locator('#line')).toContainText('白鹭号那一栏');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
    await screenshot(page,info,'watch-'+width);
    await tap('再走一条航线');
    await expect(page.locator('#book')).toBeVisible();
  });
}
