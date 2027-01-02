const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('review a campaign with touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:850});
    await page.goto('/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html');
    for(const [id,button,msg] of [
      ['funnel','[data-rate="25"]','打平'],['route','[data-cut="56"]','归 B'],
      ['cost','#zero','恰好打平'],['lift','#even','刚好覆盖']
    ]){
      await page.locator('nav a[href="#'+id+'"]').tap();
      await expect(page.locator('section:visible')).toHaveCount(1);
      await expect(page.locator('#'+id+'Proof')).toContainText('Python 回放一致');
      await page.locator(button).tap();
      await expect(page.locator('#'+id+'Text')).toContainText(msg);
      if(id==='route') await screenshot(page,info,'bid-'+width,page.locator('main'));
      expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
      expect(await page.locator('section:visible button').evaluateAll(btns=>btns.every(b=>b.offsetHeight>=44 && b.offsetWidth>=44))).toBe(true);
    }
  });
}
