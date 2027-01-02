const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('review growth on touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:850});
    await page.goto('/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/cohort.html');
    for(const [id,button,msg] of [
      ['people','[data-count=seen]','6/6'],['time','[data-hour="54"]','少 0.30'],['mix','#extra','B 高 6.25']
    ]){
      await page.locator('nav a[href="#'+id+'"]').tap();
      await expect(page.locator('section:visible')).toHaveCount(1);
      await expect(page.locator('#'+id+'Proof')).toContainText('Python 回放一致');
      await page.locator(button).tap();
      await expect(page.locator('#'+id+'Text')).toContainText(msg);
      if(id==='mix'){
        await screenshot(page,info,'cohort-'+width,page.locator('main'));
        await page.locator('[data-weight="66"]').tap();
        await expect(page.locator('#mixText')).toContainText('B 高 0.25');
        await page.locator('[data-weight="67"]').tap();
        await expect(page.locator('#mixText')).toContainText('A 高 0.125');
      }
      expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
      expect(await page.locator('section:visible button').evaluateAll(btns=>btns.every(b=>b.offsetHeight>=44 && b.offsetWidth>=44))).toBe(true);
    }
    await page.locator('#reset').tap();
    await expect(page.locator('#extra')).not.toBeChecked();
  });
}
