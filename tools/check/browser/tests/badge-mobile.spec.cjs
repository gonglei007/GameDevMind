const {test,expect,screenshot}=require('../helpers.cjs');

for(const width of [320,390]){
  test('follow the badge incident on touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:850});
    await page.goto('/code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/badge.html');
    for(const id of ['route','clock','audit']){
      await page.locator('nav a[href="#'+id+'"]').tap();
      await expect(page.locator('#'+id)).toBeVisible();
      await expect(page.locator('section:visible')).toHaveCount(1);
      if(id==='route') await page.locator('[data-mode=role]').tap();
      if(id==='clock'){
        await page.locator('[data-minute="30"]').tap();
        await expect(page.locator('#timeline')).toContainText('重开');
      }
      if(id==='audit'){
        await page.locator('[data-scope=all]').tap();
        await expect(page.locator('#auditText')).toContainText('未报单 r4');
        await expect(page.locator('#auditProof')).toContainText('SQLite 回放一致');
        await screenshot(page,info,'badge-'+width,page.locator('main'));
      }
      expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)).toBe(0);
      expect(await page.locator('section:visible button').evaluateAll(btns=>btns.every(b=>b.offsetHeight>=44))).toBe(true);
    }
  });
}
