const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('seven bridge reviews by touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:850});
    await page.goto('/code/gamedevmind/5.管理能力/5.3.6.项目管理综合/lifecycle_replay/bridge.html');
    for(const id of ['start','trial','scope','launch','ops','save','close']){
      await page.locator('nav a[href="#'+id+'"]').tap();
      await expect(page.locator('nav a[aria-current=step]')).toHaveAttribute('href','#'+id);
      await expect(page.locator('section:visible')).toHaveCount(1);
      expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
      if(id==='ops'){
        await page.locator('[data-plan=late]').tap();
        await expect(page.locator('#verdict')).toContainText('第 2 周');
        await screenshot(page,info,'bridge-'+width,page.locator('main'));
        await page.locator('#sub3').tap();
        await page.locator('#add0').tap();
        await expect(page.locator('#verdict')).toContainText('第 3 周');
      }
    }
    await page.locator('[data-step="2"]').tap();
    await expect(page.locator('#verdict')).toContainText('人工复核');
    await page.locator('#reset').tap();
    await expect(page.locator('#verdict')).toContainText('仍有旧单');
  });
}
