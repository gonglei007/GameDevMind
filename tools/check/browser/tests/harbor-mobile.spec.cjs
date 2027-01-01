const {test, expect, screenshot} = require('../helpers.cjs');
const url = '/code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui/index.html';

test.beforeEach(async ({page}) => {
  await page.goto(url);
  await expect(page.getByRole('heading', {name:'暗礁航段'})).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.locator('#tower').evaluate(img => img.decode());
});

for (const [width,height] of [[320,740],[390,844],[844,390]]) {
  test('touch, reflow and long labels at ' + width, async ({page}, info) => {
    await page.setViewportSize({width,height});
    const sail = await page.locator('#sail').boundingBox();
    const light = await page.locator('#light').boundingBox();
    if (width === 320) expect(light.y).toBeGreaterThanOrEqual(sail.y + sail.height);
    else expect(light.y).toEqual(sail.y);
    await screenshot(page, info, 'route-' + width);
    await page.locator('#light').tap();
    await expect(page.locator('#cancel')).toBeFocused();
    await page.locator('#light').evaluate(button => button.getAnimations().forEach(a => a.finish()));
    await screenshot(page, info, 'confirm-' + width);
    await page.locator('#cancel').tap();
    await expect(page.locator('#count')).toHaveText('本次提交 0');
    await page.evaluate(() => {
      document.documentElement.style.fontSize = '150%';
      document.querySelector('#cost').textContent = 'Spend three units of fuel · none remaining';
    });
    await page.locator('#light').tap();
    await expect(page.getByRole('dialog')).toBeVisible();
    expect(await page.evaluate(() => {
      const nodes = [document.documentElement, ...document.querySelectorAll('dialog, button, select, .chart')];
      return nodes.filter(el => el.scrollWidth > el.clientWidth + 1).map(el=>el.id || el.tagName);
    })).toEqual([]);
    await page.locator('#accept').tap();
    await expect(page.locator('#status')).toContainText('已搁浅');
    await expect(page.locator('#count')).toHaveText('本次提交 1');
  });
}

for(const width of [320,390]){
  test('drag the virtual edge, probe a transparent modal and return at '+width,async({page},info)=>{
    await page.setViewportSize({width,height:844});
    await page.goto(url.replace('index.html','targets.html'));
    const at=id=>page.locator('#'+id);
    await expect(at('answer')).toContainText('对应留档 fading');
    await screenshot(page,info,'targets-'+width,page.locator('main'));
    const b=await at('handle').boundingBox(),x=b.x+b.width/2,y=b.y+b.height/2;
    const cdp=await page.context().newCDPSession(page);
    const touch=(type,dx=0)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x:x+dx,y}]});
    await touch('touchStart');await touch('touchMove',-41);await touch('touchEnd');
    await expect(at('calc')).toContainText('换行后');
    await at('reset').tap();
    await expect(at('width')).toHaveValue('390');
    await at('block').tap();
    await expect(at('answer')).toContainText('命中「出发」，焦点在「取消」');
    await at('stages-returned').tap();
    await expect(at('answer')).toContainText('对应留档 returned');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(width);
    await at('voyage').tap();
    await at('light').tap();
    await expect(at('cancel')).toBeFocused();
    await at('cancel').tap();
    await expect(at('light')).toBeFocused();
    await expect(at('count')).toContainText('提交 0');
  });
}
