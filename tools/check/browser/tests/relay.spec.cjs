const {test,expect,root,screenshot}=require('../helpers.cjs');
const dir='code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay';
const url='/'+dir+'/relay.html';
const check=require(require('node:path').join(root,dir,'check_relay.cjs'));
const says=(page,id,msg)=>expect(page.locator('#'+id)).toContainText(msg);

test('separate UI locale, storefront and home with the same UTC instant',async({page},info)=>{
  check();
  await page.goto(url);
  await says(page,'shopProof','Python 回放一致');
  await screenshot(page,info,'relay-shop',page.locator('main'));
  await page.locator('[data-lang=de]').press('Enter');
  await says(page,'profile','100 Münzen');
  await says(page,'profile','EUR 4.99');
  await page.click('[data-market=JP]');
  await says(page,'profile','JPY 800');
  await says(page,'profile','还剩 8 小时');
  await page.click('[data-home=JP]');
  await says(page,'profile','已结束');
  await page.click('#reset');
  await says(page,'profile','コイン100枚');
  await says(page,'profile','pass.de');
});

test('step through the repeated hour and reverse the fixed-length error',async({page},info)=>{
  await page.goto(url+'#clock');
  await says(page,'clockProof','Python 回放一致');
  await says(page,'axis','还剩 8 小时');
  await page.locator('#tick').press('ArrowLeft');
  await says(page,'axis','还剩 0.5 小时');
  await page.click('[data-tick="1"]');
  await says(page,'axis','02:30 UTC+02');
  await page.click('[data-tick="3"]');
  await says(page,'axis','02:30 UTC+01');
  await page.click('[data-tick="45"]');
  await says(page,'clockText','提前关掉');
  await screenshot(page,info,'relay',page.locator('main'));
  await page.click('[data-season=spring]');
  await says(page,'clockText','多开一小时');
  await page.uncheck('#compare');
  await expect(page.locator('#axis')).not.toContainText('橙线');
  await page.click('[data-tick="3"]');
  await says(page,'axis','03:30 UTC+02');
  await page.click('#reset');
  await says(page,'instant','10-25 15:00 UTC');
  await expect(page.locator('#compare')).toBeChecked();
});

test('replay pending, sales pause, late grant, retry and transaction conflict',async({page},info)=>{
  await page.goto(url+'#sale');
  await says(page,'saleProof','Python 回放一致');
  await expect(page.locator('#prev')).toBeDisabled();
  await page.click('#next');
  await says(page,'ledger','订单 1 笔 发货 0 次');
  await page.locator('#step').press('ArrowRight');
  await says(page,'ledger','金币 100 枚');
  await page.click('#next');
  await says(page,'saleText','只有一行');
  await page.click('#next');
  await says(page,'saleText','人工核对');
  await says(page,'ledger','发货 1 次');
  await expect(page.locator('#next')).toBeDisabled();
  await screenshot(page,info,'relay-sale',page.locator('main'));
  await page.click('#prev');
  await says(page,'stage','重复通知');
});

test('withdraw replay claims if a single time slot changes',async({page})=>{
  await page.route('**/relay-replay.json',async route=>{
    const response=await route.fetch();
    const json=await response.json();
    json.samples['2026-03-29'].EU[0]='changed';
    await route.fulfill({response,json});
  });
  await page.goto(url);
  await says(page,'shopProof','回放不一致');
  await page.click('nav a[href="#clock"]');
  await says(page,'clockProof','仅供推演');
});
