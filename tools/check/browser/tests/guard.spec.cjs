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

test('search costs, diagrams and all Unity movement rows', () => {
  const check = require(path.join(root,base,'check_path.cjs'));
  expect(check()).toEqual({maps:7263,moves:33});
});

test('weighted route, search frontier and keyboard',async({page},info)=>{
  await page.goto('/'+base+'/path.html');
  await expect(page.locator('#star span')).toHaveText(['A*','4','4','9']);
  await expect(page.locator('#cost span')).toHaveText(['Dijkstra','4','4','14']);
  await expect(page.locator('#bfs span')).toHaveText(['BFS','2','6','6']);
  await screenshot(page,info,'path-desktop');
  await page.locator('#step').press('Home');
  await expect(page.locator('#back')).toBeDisabled();
  await page.locator('#step').press('ArrowRight');
  await expect(page.locator('#why')).toContainText('(3,1)，已付 1 + 预估 3 = 4');
  await page.click('#end');
  await page.click('#back');
  await expect(page.locator('#why')).toContainText('终点已入队');
  await page.click('#next');
  await expect(page.locator('#next')).toBeDisabled();
  await page.fill('#price','3');
  await expect(page.locator('#star span')).toHaveText(['A*','2','4','6']);
  await page.locator('#price').press('ArrowRight');
  await expect(page.locator('#star span')).toHaveText(['A*','4','4','9']);
  await page.click('#bfs');
  await expect(page.locator('#why')).toContainText('2 步，代价 5');
  await page.click('#cost');
  await expect(page.locator('#why')).toContainText('4 步，代价 4');
  await page.click('#box');
  await expect(page.locator('#price')).toBeDisabled();
  await page.selectOption('#brush','start');
  await page.locator('#tiles button').nth(8).click();
  await expect(page.locator('#why')).toContainText('箱子');
  await page.locator('#tiles button').nth(0).press('Enter');
  await expect(page.locator('#tiles button').first()).toHaveAccessibleName(/起点/);
  await page.selectOption('#brush','goal');
  await page.locator('#tiles button').nth(1).click();
  await expect(page.locator('#why')).toContainText('1 步，代价 1');
});

test('unit grid links land on the recorded second action',async({page})=>{
  for (const id of ['normal','detour']) {
    await page.goto('/'+base+'/path.html');
    await page.click('a[href$="'+id+'"]');
    const row = rows.find(r=>r.startsWith(id+',2,'));
    await expect(page.locator('#trail li').first()).toHaveAttribute('data-trace',row.slice(id.length+1));
    await page.click('a[href="path.html"]');
    await expect(page.locator('#step')).toHaveValue('9');
  }
});
