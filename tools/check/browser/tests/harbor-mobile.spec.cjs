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
