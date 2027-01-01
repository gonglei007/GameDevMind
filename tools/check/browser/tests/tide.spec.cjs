const {test,expect,screenshot} = require('../helpers.cjs');
const url = '/code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level/index.html';

async function walk(page, route) {
  for (const k of route) await page.keyboard.press('Arrow'+({R:'Right',L:'Left',U:'Up',D:'Down'}[k]));
}

test.beforeEach(async ({page}) => {
  await page.goto(url);
  await expect(page.locator('#chart .tile')).toHaveCount(77);
});

test('empty arrival, collision, failure and restart',async ({page})=>{
  await walk(page,'L');
  await expect(page.locator('#remaining')).toHaveText('余 16 步');
  await walk(page,'RRRRRRRR');
  await expect(page.locator('#message')).toContainText('空船');
  await walk(page,'LLLLLLLL');
  await expect(page.locator('#task')).toHaveText('步数用尽');
  await expect(page.locator('[data-dir=R]')).toBeDisabled();
  await page.click('#reset');
  await expect(page.locator('#remaining')).toHaveText('余 16 步');
  await expect(page.locator('.visited')).toHaveCount(0);
});

for (const route of ['RRRUUDDRRRRR','RRRUURRRDDRR']) {
  test('return with lamp on last step '+route,async ({page})=>{
    await page.click('[data-id="1"]');
    await walk(page,route);
    await expect(page.locator('#remaining')).toHaveText('余 0 步');
    await expect(page.locator('#task')).toHaveText('已携灯回港');
  });
}

test('editor blocks invalid budgets and preserves active progress',async ({page},info)=>{
  await walk(page,'RRR');
  await expect(page.locator('#message')).toContainText('向上走两步');
  await page.click('summary');
  await page.selectOption('#gate','0.6');
  await expect(page.locator('#preview')).toContainText('少 2 步');
  await expect(page.locator('#apply')).toBeDisabled();
  await screenshot(page,info,'gate-draft',page.locator('main'));
  for (const value of ['','9','12.5','23']) {
    await page.fill('#budget',value);
    await expect(page.locator('#apply')).toBeDisabled();
  }
  await page.press('#budget','ArrowUp');
  await page.click('#discard');
  await expect(page.locator('#gate')).toHaveValue('0.9');
  await expect(page.locator('#budget')).toHaveValue('16');
  await expect(page.locator('#remaining')).toHaveText('余 13 步');
  await walk(page,'UU');
  await expect(page.locator('#task')).toHaveText('带灯回港');
});

for (const tight of [false,true]) {
  test('curtain affects local sight only, narrow='+tight,async ({page})=>{
    await page.click('summary');
    if (tight) await page.selectOption('#gate','0.6');
    await page.check('#screen');
    const limit = tight ? 18 : 12;
    await page.fill('#budget',String(limit));
    await expect(page.locator('#preview')).toContainText('灯被遮挡 · 最短 '+limit);
    await page.click('#apply');
    await walk(page,'RRR');
    await expect(page.locator('#message')).toContainText('帆布挡住');
    if (tight) {
      await walk(page,'U');
      await expect(page.locator('#message')).toContainText('闸窄');
      await expect(page.locator('#remaining')).toHaveText('余 15 步');
    }
    await walk(page,tight ? 'RRRUULLLRRRDDRR' : 'UUDDRRRRR');
    await expect(page.locator('#task')).toHaveText('已携灯回港');
    await expect(page.locator('#remaining')).toHaveText('余 0 步');
  });
}

test('south loop overshoots the fork and exceeds allowance', async ({page})=>{
  await walk(page,'RDDRRRRUULLUUDDRRRRR');
  await expect(page.locator('#task')).toHaveText('步数用尽');
  await expect(page.locator('#remaining')).toHaveText('余 0 步');
});
