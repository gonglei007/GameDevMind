const {test,expect,root,screenshot}=require('../helpers.cjs');
const dir='code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design';
const url='/'+dir+'/budget.html';
const check=require(require('node:path').join(root,dir,'check_budget.cjs'));

test('pay for a lamp, strand and change the second move',async({page},info)=>{
  expect(check()).toBe(594);
  await page.goto(url);
  await expect(page.locator('#solutions')).not.toHaveAttribute('open','');
  await page.locator('#light').press('Enter');
  await page.locator('#hint').check();
  await expect(page.locator('#preview')).toContainText('点灯后余 0 格，后续至少需 1 格');
  await page.click('#light');
  await expect(page.locator('#record')).toContainText('暂存 6 · 结算 0');
  await expect(page.locator('#direct')).toBeDisabled();
  await page.click('#undo');
  await page.click('#direct');
  await page.click('#light');
  await expect(page.locator('#origin')).toContainText('海湾 LDL');
  await expect(page.locator('#record')).toContainText('余油 0 · 暂存 5 · 结算 5 · 达标');
  await page.click('summary');
  await screenshot(page,info,'budget',page.locator('main'));
  await page.click('[data-map=cape]');
  await expect(page.locator('#result')).toContainText('拒绝扣费');
  await expect(page.locator('#record')).toContainText('已走 2 段 · 余油 1');
  await page.click('#direct');
  await expect(page.locator('#where')).toContainText('抵港未达标 · 结算 4');
  await page.click('[data-plan=DLL]');
  await expect(page.locator('#record')).toContainText('结算 5 · 达标');
});

test('reprice reef, distinguish goal from optimum and restore an archived plan',async({page})=>{
  await page.goto(url);
  await page.click('summary');
  await page.click('[data-plan=DLD]');
  await expect(page.locator('#summary')).toContainText('返港 5 条，达标 1 条。最高 5 分，LDL');
  await page.locator('#reef').press('ArrowRight');
  await expect(page.locator('#summary')).toContainText('达标 2 条。最高 5 分，DLD、LDL');
  await expect(page.locator('#record')).toContainText('结算 5 · 达标');
  await page.locator('#reef').press('ArrowRight');
  await expect(page.locator('#summary')).toContainText('达标 2 条。最高 6 分，DLD。');
  await page.locator('#goal').press('End');
  await expect(page.locator('#origin')).toContainText('无对应实测');
  await expect(page.locator('#summary')).toContainText('目标不可达');
  await page.locator('#fuel').press('End');
  await expect(page.locator('#summary')).toContainText('返港 8 条');
  await page.click('#base');
  await expect(page.locator('#record')).toContainText('结算 4');
  await page.click('[data-map=dock]');
  await expect(page.locator('#reef')).toBeDisabled();
  await page.click('[data-plan=DL]');
  await expect(page.locator('#origin')).toContainText('码头 DL');
  await page.click('#reset');
  await expect(page.locator('#trail')).toHaveText('尚未出发');
});

test('stop at the first divergence and replay when the tank changes',async({page})=>{
  await page.goto(url);
  await page.click('summary');
  await page.click('[data-plan=LLL]');
  await expect(page.locator('#trail')).toContainText('后续未执行');
  await expect(page.locator('#origin')).toContainText('海湾 LL');
  await page.locator('#fuel').press('End');
  await expect(page.locator('#trail')).toContainText('LLL');
  await expect(page.locator('#where')).toContainText('结算 9');
  await page.locator('#fuel').press('Home');
  await expect(page.locator('#result')).toContainText('拒绝扣费');
  await page.click('#undo');
  await expect(page.locator('#result')).toContainText('全程直航也无法返港');
});

test('do not attribute modified or missing data to the engine',async({page})=>{
  await page.route('**/beacon.csv',async route=>{
    const r=await route.fetch();
    await route.fulfill({body:(await r.text()).replace('LL,sunk','LL,home')});
  });
  await page.goto(url);
  await page.click('#light');
  await expect(page.locator('#origin')).toContainText('留档核对失败');
  await expect(page.locator('#record')).toBeEmpty();
  await expect(page.locator('#where')).toContainText('暗礁');
});
