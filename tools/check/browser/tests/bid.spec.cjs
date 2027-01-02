const {test,expect,root,screenshot}=require('../helpers.cjs');
const dir='code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay';
const url='/'+dir+'/bid.html';
const check=require(require('node:path').join(root,dir,'check_bid.cjs'));
const says=(page,id,msg)=>expect(page.locator('#'+id)).toContainText(msg);

test('find the first win threshold and handle zero wins',async({page},info)=>{
  check();
  await page.goto(url);
  await says(page,'funnelProof','Python 回放一致');
  await says(page,'funnelText','B 多 15 次');
  await screenshot(page,info,'bid-funnel',page.locator('main'));
  await page.locator('[data-rate="25"]').press('Enter');
  await says(page,'funnelText','打平');
  await says(page,'funnelProof','调参推演');
  await page.locator('#rate').press('ArrowRight');
  await says(page,'funnelText','A 多 1 次');
  await page.locator('#rate').press('Home');
  await says(page,'bars','无首胜');
  await page.click('#reset');
  await says(page,'funnelProof','Python 回放一致');
});

test('credit i41 only after receipt and keep unassigned money',async({page},info)=>{
  await page.goto(url+'#route');
  await says(page,'routeProof','Python 回放一致');
  await says(page,'axis','-38 元');
  await screenshot(page,info,'bid-route',page.locator('main'));
  await page.locator('#cut').press('ArrowRight');
  await says(page,'axis','+60 元');
  await says(page,'routeProof','Python 回放一致');
  await page.click('[data-cut="55"]');
  await page.locator('#window').press('Home');
  await says(page,'axis','+98 元');
  await says(page,'routeProof','调参推演');
  await page.click('[data-cut="56"]');
  await says(page,'routeProof','Python 回放一致');
  await says(page,'axis','-300 元');
});

test('separate gross return, break even and holdout',async({page},info)=>{
  await page.goto(url+'#cost');
  await says(page,'costProof','Python 回放一致');
  await says(page,'costText','8.33%');
  await screenshot(page,info,'bid-cost',page.locator('main'));
  await page.click('#zero');
  await says(page,'spendText','660 元');
  await page.click('[data-ad=A]');
  await page.click('#original');
  await says(page,'costText','亏损 360 元');
  await page.click('#zero');
  await says(page,'spendText','240 元');
  await page.click('nav a[href="#lift"]');
  await says(page,'liftText','还差 90 元');
  await screenshot(page,info,'bid-lift',page.locator('main'));
  await page.click('[data-n="1000"]');
  await says(page,'baseline','-12.5%');
  await page.click('#even');
  await says(page,'liftText','刚好覆盖');
  await says(page,'liftProof','Python 回放一致');
});

test('withdraw all matches when one recorded owner changes',async({page})=>{
  await page.route('**/bid-replay.json',async route=>{
    const response=await route.fetch();
    const json=await response.json();
    json.routes[0].owner='B';
    await route.fulfill({response,json});
  });
  await page.goto(url);
  await says(page,'funnelProof','回放不一致');
  await page.click('nav a[href="#route"]');
  await says(page,'routeProof','仅供推演');
});
