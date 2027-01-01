const {test,expect,screenshot}=require('../helpers.cjs');
for(const width of [320,390]){
  test('compare miss, margin and cut by touch at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto('/code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens/index.html');
    const jump=page.locator('.keys button');
    await jump.first().tap();
    await expect(page.locator('.count').first()).toHaveText('1321 / 1978 px');
    await screenshot(page,info,'lens-'+width,page.locator('main'));
    await jump.nth(2).tap();
    await expect(page.locator('article').first().locator('b').nth(2)).toHaveText('侵入');
    await page.getByRole('button',{name:'球扫收放'}).tap();
    await expect(page.locator('article').first().locator('b').nth(2)).toHaveText('净空');
    await jump.last().tap();
    await page.tap('#back');
    await expect(page.locator('#index')).toHaveText('39');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
  });
}
