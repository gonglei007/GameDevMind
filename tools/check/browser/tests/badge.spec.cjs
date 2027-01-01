const {test,expect,root,screenshot}=require('../helpers.cjs');
const dir='code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay';
const url='/'+dir+'/badge.html';
const check=require(require('node:path').join(root,dir,'check_badge.cjs'));
const says=(page,id,msg)=>expect(page.locator('#'+id)).toContainText(msg);

test('compare contact keys without assigning identities to posts',async({page})=>{
  check();
  await page.goto(url);
  await says(page,'routeProof','SQLite 回放一致');
  await page.locator('#shares').press('End');
  await says(page,'links','13 帖');
  await says(page,'routeText','4 张单');
  await says(page,'routeProof','调参推演');
  await page.locator('[data-mode=role]').press('Enter');
  await says(page,'links','混单');
  await page.click('[data-mode=contact]');
  await says(page,'links','5 张工单');
  await page.click('#reset');
  await says(page,'routeProof','SQLite 回放一致');
});

test('keep first response across reassignment, closure and reopen',async({page},info)=>{
  await page.goto(url+'#clock');
  await says(page,'clockProof','SQLite 回放一致');
  await says(page,'timeline','超时 1 等首答 1');
  await screenshot(page,info,'badge',page.locator('main'));
  await page.locator('#minute').press('ArrowLeft');
  await says(page,'timeline','超时 0 等首答 1');
  await page.click('[data-minute="16"]');
  await says(page,'timeline','超时 1 等首答 0');
  await page.locator('#limit').press('End');
  await says(page,'timeline','超时 0');
  await says(page,'clockProof','调参推演');
  await page.click('#reset');
  await page.click('[data-minute="25"]');
  await says(page,'timeline','未结 1');
  await page.click('[data-minute="30"]');
  await says(page,'timeline','等首答 0 未结 2');
  await says(page,'clockText','须再次答复');
});

test('compare audit populations, visibility and equal totals',async({page})=>{
  await page.goto(url+'#audit');
  await expect(page.locator('#ledger')).not.toContainText('r4');
  await page.click('[data-scope=all]');
  await says(page,'auditProof','SQLite 回放一致');
  await says(page,'auditText','未报单 r4');
  await page.click('[data-step="1"]');
  await says(page,'notice','复查游戏内显示中');
  await page.click('[data-step="2"]');
  await says(page,'notice','等待恢复评审');
  await page.click('[data-step="3"]');
  await says(page,'ledger','50 / 应得 50');
  await says(page,'auditText','数量不符 r2、r4');
  await expect(page.locator('#notice')).not.toContainText(/r\d/);
  await page.check('#incomplete');
  await says(page,'notice','调查中');
  await expect(page.locator('#ledger')).not.toContainText(/少发|多发|缺记录/);
});

test('do not claim evidence when an unrelated checkpoint drifts',async({page})=>{
  await page.route('**/badge-replay.json',async route=>{
    const response=await route.fetch();
    const json=await response.json();
    json.at30.reopens=0;
    await route.fulfill({response,json});
  });
  await page.goto(url);
  await says(page,'routeProof','回放不一致');
  await page.click('nav a[href="#clock"]');
  await says(page,'clockProof','回放不一致');
});
