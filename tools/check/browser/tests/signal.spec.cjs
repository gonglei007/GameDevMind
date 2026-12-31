const {test,expect,screenshot,root}=require('../helpers.cjs');
const fs=require('node:fs'),path=require('node:path');
const url='/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal/index.html';
const {summary}=JSON.parse(fs.readFileSync(path.join(root,url,'../capture.json'),'utf8'));
test('paired frame counts match the Unity archive at both thresholds',async({page},info)=>{
  await page.goto(url);
  await expect(page.locator('#viewer')).toBeVisible();
  for(const [i,mode] of ['clear','crowd','small','few','front','mist','close'].entries()){
    await page.locator('nav button').nth(i).click();
    for(const limit of [64,96]){
      const group=summary[mode],n=group['at'+limit];
      await page.locator('#threshold').fill(String(limit));
      await expect(page.locator('#hit')).toHaveText(String(n));
      await expect(page.locator('#miss')).toHaveText(String(group.inFrame-n));
      await expect(page.locator('#out')).toHaveText(String(group.outside));
      if(mode==='front'&&limit===64)await screenshot(page,info,'signal-front',page.locator('main'));
    }
  }
});
test('keyboard toggles real frame, shows probes and resets',async({page})=>{
  await page.goto(url);
  await expect(page.locator('#viewer')).toBeVisible();
  const rgb=()=>page.locator('#view').evaluate(c=>Array.from(c.getContext('2d').getImageData(641,271,1,1).data).slice(0,3));
  await page.getByRole('button',{name:'晚画预警'}).press('Enter');
  expect(await rgb()).toEqual([255,255,255]);
  await page.press('#layer','Space');
  expect(await rgb()).toEqual([59,239,233]);
  await page.press('#dots','Enter');
  expect(await rgb()).toEqual([37,255,182]);
  await page.press('#threshold','ArrowLeft');
  await expect(page.locator('#cut')).toHaveText('63');
  await page.click('#reset');
  await expect(page.locator('#dots')).toHaveAttribute('aria-pressed','false');
  await expect(page.locator('#layer')).toHaveAttribute('aria-pressed','true');
  await expect(page.locator('#cut')).toHaveText('64');
  await expect(page.locator('#hit')).toHaveText('0');
});
test('missing off frame invalidates the pair',async({page})=>{
  await page.route('**/frames/few-off.png',route=>route.abort());
  await page.goto(url);
  await expect(page.locator('#status')).toContainText('预警图缺失');
  await expect(page.locator('#viewer')).toBeHidden();
  await expect(page.locator('#reset')).toBeDisabled();
});
