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

for(const width of [320,390]){
  test('move the logbook and visit an ending by touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story/clue.html');
    const at=id=>page.locator('#'+id);
    await expect(at('source')).toContainText('Unity 留档');
    await at('routes-LL').tap();
    await at('map').tap();
    await expect(at('book')).toHaveValue('1');
    await expect(at('why')).toContainText('走不到');
    await screenshot(page,info,'clue-'+width,page.locator('main'));
    await at('locations-0').tap();
    await at('steps-1').tap();
    await at('try').tap();
    await expect(at('line')).toContainText('别写我姐平安');
    await at('review').tap();
    await expect(at('source')).toContainText('LL,1,play');
    await at('reset').tap();
    await expect(at('routes-LDL')).toHaveAttribute('aria-pressed','true');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
