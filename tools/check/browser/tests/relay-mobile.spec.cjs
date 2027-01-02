const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('hand over the global event on touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:850});
    await page.goto('/code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/relay.html');
    for(const id of ['shop','clock','sale']){
      await page.locator('nav a[href="#'+id+'"]').tap();
      await expect(page.locator('#'+id)).toBeVisible();
      await expect(page.locator('section:visible')).toHaveCount(1);
      await expect(page.locator('#'+id+'Proof')).toContainText('Python 回放一致');
      if(id==='shop'){
        await page.locator('[data-market=JP]').tap();
        await expect(page.locator('#profile')).toContainText('JPY 800');
      }
      if(id==='clock'){
        await page.locator('[data-tick="45"]').tap();
        await page.locator('[data-season=spring]').tap();
        await expect(page.locator('#clockText')).toContainText('多开一小时');
        await screenshot(page,info,'relay-'+width,page.locator('main'));
      }
      if(id==='sale'){
        await page.locator('#next').tap();
        await expect(page.locator('#saleText')).toContainText('o2 被拒');
      }
      expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
      expect(await page.locator('section:visible button').evaluateAll(btns=>btns.every(b=>b.offsetHeight>=44))).toBe(true);
    }
  });
}
