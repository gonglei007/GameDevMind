const {test,expect,screenshot,root}=require('../helpers.cjs');
const fs=require('node:fs');
const path=require('node:path');
const base='code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard';
const rows=fs.readFileSync(path.join(root,base,'results.csv'),'utf8').trim().split(/\r?\n/).slice(1);

test.beforeEach(async({page})=>{
  await page.goto('/'+base+'/index.html');
  await expect(page.locator('#run option')).toHaveCount(9);
});

for(const run of new Set(rows.map(r=>r.split(',')[0]))) {
  test('guard matches Unity '+run,async({page})=>{
    await page.click('summary');
    await page.selectOption('#run',run);
    await page.click('#load');
    for (const row of rows.filter(r=>r.startsWith(run+','))) {
      await page.click('#next');
      await expect(page.locator('#trail li').first()).toHaveAttribute('data-trace',row.slice(run.length+1));
    }
    await expect(page.locator('#next')).toBeDisabled();
    if(run!=='unseen') await expect(page.locator('#action')).toHaveText('命中');
  });
}

test('guard keyboard, cover, expiry and reset',async({page},info)=>{
  for(let i=0;i<3;i++) await page.keyboard.press('ArrowRight');
  await expect(page.locator('#action')).toHaveText('起手');
  await expect(page.locator('[data-key=B]')).toBeDisabled();
  await page.click('[data-key=H]');
  await expect(page.locator('#action')).toHaveText('取消攻击');
  await page.keyboard.press('ArrowUp');
  await expect(page.locator('#memory')).toContainText('第 2 行 · 2 步前');
  await screenshot(page,info,'guard-search',page.locator('main'));
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('#memory')).toHaveText('无');
  await page.selectOption('#delay','1');
  await expect(page.locator('#trail li')).toHaveCount(0);
  await expect(page.locator('#tick')).toHaveText('第 0 步');
});
