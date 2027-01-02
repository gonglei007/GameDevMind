const {test, expect, root, screenshot, tabTo} = require('../helpers.cjs');
const fs = require('node:fs');
const path = require('node:path');
const hub = '/nav/labs.html';
const published = 'https://gonglei007.github.io/GameDevMind';
const cards = 'article:visible';

test('catalogs and both maps lead to the same lab directory', async ({page}) => {
  for (const file of ['README.md', 'README.en.md', 'INDEX.md', 'code/README.md',
    'docs/工程专题/README.md', 'docs/按遇到的问题查找.md']) {
    expect(fs.readFileSync(path.join(root, file), 'utf8'), file).toContain('](' + published + hub + ')');
  }
  for (const map of ['index', 'panorama']) {
    await page.goto('/nav/' + map + '.html');
    await page.getByRole('link', {name:'交互实验室'}).click();
    await expect(page).toHaveURL(hub);
    await expect(page.locator(cards)).toHaveCount(18);
  }
});

test('each experiment opens its interactive view and returns to its own card', async ({page}) => {
  await page.goto(hub);
  const entries = await page.locator(cards).evaluateAll(nodes => nodes.map(node => ({
    id:node.id, lab:decodeURI(node.querySelector('.start').pathname),
    doc:decodeURI(node.querySelector('.read').href),
  })));
  for (const field of ['id','lab','doc']) {
    expect(new Set(entries.map(entry => entry[field])).size, field).toBe(18);
  }
  for (const {id,lab,doc} of entries) {
    await test.step(id, async () => {
      const base = 'https://github.com/gonglei007/GameDevMind/blob/main/';
      expect(doc).toMatch(/^https:\/\/github.com\/gonglei007\/GameDevMind\/blob\/main\/docs\/工程专题\/[^/]+\.md$/);
      expect(fs.readFileSync(path.join(root,doc.slice(base.length)), 'utf8')).toContain(published + lab);
      await page.locator('#' + id + ' .start').click();
      expect(decodeURI(new URL(page.url()).pathname)).toBe(lab);
      await expect(page.locator('main h1')).toBeVisible();
      await page.locator('#reset').click();
      await page.getByRole('link', {name:'← 全部交互实验'}).click();
      await expect(page).toHaveURL(hub + '#' + id);
      await expect(page.locator('#' + id)).toBeInViewport();
    });
  }
});

test('filter by keyboard, share, go back, recover from no matches', async ({page}, info) => {
  await page.goto(hub);
  await screenshot(page,info,'labs');
  await tabTo(page,'#query');
  await page.keyboard.insertText('遮挡');
  await expect(page.locator(cards)).toHaveCount(3);
  await tabTo(page,'button[value=motion]');
  await page.keyboard.press('Space');
  await expect(page.locator('button[value=motion]')).toHaveAttribute('aria-pressed','true');
  await expect(page.locator(cards)).toHaveCount(1);
  const filtered = page.url();
  await page.reload();
  await expect(page.locator('#query')).toHaveValue('遮挡');
  await tabTo(page,'#space .start');
  await page.keyboard.press('Enter');
  await expect(page.locator('#wall')).toBeVisible();
  await page.goBack();
  await expect(page).toHaveURL(filtered);
  await expect(page.locator(cards)).toHaveCount(1);
  await page.locator('#query').fill('留存');
  await expect(page.locator(cards)).toHaveCount(0);
  await page.locator('#clear').press('Enter');
  await expect(page.locator('#query')).toBeFocused();
  await expect(page.locator(cards)).toHaveCount(18);
  await expect(page).toHaveURL(hub);
  await page.keyboard.insertText('ai  泥地');
  await expect(page.locator(cards)).toHaveCount(1);
  await expect(page.locator('#path')).toBeVisible();
});

for (const width of [390,320]) {
  test.describe(width + ' px', () => {
    test.use({viewport:{width,height:844},hasTouch:true,isMobile:true});
    test('touch filters and open growth replay', async ({page}, info) => {
      await page.goto(hub);
      await expect(page.locator(cards)).toHaveCount(18);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      await screenshot(page,info,'labs-' + width);
      for (const [group,size] of [['motion',4], ['media',5], ['design',4], ['ops',5]]) {
        await page.locator('button[value=' + group + ']').tap();
        await expect(page.locator(cards)).toHaveCount(size);
      }
      await page.locator('#query').fill('回访');
      await expect(page.getByRole('status')).toHaveText('显示 1 / 18 个实验');
      await page.getByRole('link', {name:'开始实验 · 数据分析与用户增长'}).tap();
      await page.locator('[data-count=seen]').tap();
      await expect(page.locator('#dots')).toContainText('6/6');
      await page.getByRole('link', {name:'← 全部交互实验'}).tap();
      await expect(page.locator('#cohort')).toBeInViewport();
    });
  });
}
