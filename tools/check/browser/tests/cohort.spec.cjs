const {test,expect,root,screenshot}=require('../helpers.cjs');
const dir='code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay';
const url='/'+dir+'/cohort.html';
const check=require(require('node:path').join(root,dir,'check_cohort.cjs'));
const says=(page,id,msg)=>expect(page.locator('#'+id)).toContainText(msg);

test('keep unexposed assignments in the denominator',async({page},info)=>{
  check();
  await page.goto(url);
  await says(page,'peopleProof','Python 回放一致');
  await says(page,'dots','7/10');
  await screenshot(page,info,'cohort-people',page.locator('main'));
  await page.locator('[data-count=seen]').press('Enter');
  await says(page,'dots','6/6');
  await says(page,'peopleText','B7');
  await page.click('#reset');
  await says(page,'dots','7/10');
});

test('delayed login and refund respect both right-open windows',async({page},info)=>{
  await page.goto(url+'#time');
  await says(page,'timeProof','Python 回放一致');
  await says(page,'axis','窗外');
  await screenshot(page,info,'cohort-time',page.locator('main'));
  await page.locator('#hour').press('ArrowLeft');
  await says(page,'axis','B 6/10');
  await page.click('[data-hour="52"]');
  await says(page,'axis','B 7/10');
  await page.locator('#hour').press('ArrowRight');
  await says(page,'axis','1.80 元');
  await page.locator('#hour').press('ArrowRight');
  await says(page,'axis','0.90 元');
  await says(page,'timeText','少 0.30 元');
});

test('common weights and single account sensitivity',async({page},info)=>{
  await page.goto(url+'#mix');
  await says(page,'mixProof','Python 回放一致');
  await says(page,'lines','-18.75 个百分点');
  await screenshot(page,info,'cohort-mix',page.locator('main'));
  await page.check('#extra');
  await says(page,'mixProof','假设推演');
  await says(page,'lines','+6.25 个百分点');
  await page.click('[data-weight="67"]');
  await says(page,'mixText','A 高 0.125');
  await page.locator('#weight').press('ArrowLeft');
  await says(page,'mixText','B 高 0.25');
  await page.uncheck('#extra');
  await says(page,'mixProof','调参推演');
  await page.click('#reset');
  await says(page,'mixProof','Python 回放一致');
});

test('withdraw comparisons on a single changed refund',async({page})=>{
  await page.route('**/cohort-replay.json',async route=>{
    const response=await route.fetch();
    const json=await response.json();
    json.timeline[6][3]=1800;
    await route.fulfill({response,json});
  });
  await page.goto(url);
  await says(page,'peopleProof','回放不一致');
  await page.click('nav a[href="#mix"]');
  await says(page,'mixProof','仅供推演');
});
