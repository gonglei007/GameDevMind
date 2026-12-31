const {test,expect,screenshot,root}=require('../helpers.cjs');
const fs=require('node:fs'),path=require('node:path');
const url='/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose/index.html';
const csv=fs.readFileSync(path.join(root,url,'../poses.csv'),'utf8').trim().split(/\r?\n/).slice(1);
test('five trials match Unity wrist, elbow, target and contact distance',async({page},info)=>{
  await page.goto(url);
  await expect(page.locator('#mm')).toHaveText('93.04');
  await screenshot(page,info,'pose-blend',page.locator('main'));
  for(const [i,name] of ['blend','ik','slow','short','cancel'].entries()){
    await page.locator('nav button').nth(i).click();
    const measured=await page.evaluate(()=>{
      const byId=id=>document.getElementById(id);
      return Array.from({length:61},(_,i)=>{
        byId('scrub').value=i;
        byId('scrub').dispatchEvent(new Event('input'));
        return [byId('mm').textContent,...['target','elbow','wrist'].flatMap(id=>
          ['cx','cy'].map(k=>Number(byId(id).getAttribute(k))))];
      });
    });
    const expected=csv.filter(l=>l.startsWith(name+',')).map(line=>{
      const [,,,,,x,y,,,a,b,u,v]=line.split(',').map(Number);
      return [(1000*Math.hypot(u-x,v-y)).toFixed(2),270+x*445,157-y*445,270+a*445,157-b*445,270+u*445,157-v*445];
    });
    expect(measured).toEqual(expected);
  }
});
test('keyboard, held pose, interruption and end of replay',async({page})=>{
  await page.goto(url);
  await expect(page.locator('#lab')).toBeVisible();
  await page.getByRole('button',{name:'每五帧 IK'}).press('Enter');
  await page.click('#worst');
  await expect(page.locator('#mm')).toHaveText('43.66');
  await page.press('#scrub','ArrowRight');
  await expect(page.locator('#mm')).toHaveText('0.00');
  await page.click('#reset');
  await page.getByText('中途打断',{exact:true}).click();
  await expect(page.locator('#state')).toContainText('打断收手');
  await expect(page.locator('#end')).toHaveText('45 待机');
  await expect(page.locator('#note')).toContainText('终点 0 次');
  await page.press('#scrub','End');
  await page.click('#play');
  await expect(page.locator('#play')).toHaveText('暂停');
  await expect(page.locator('#scrub')).toHaveValue('60');
  await expect(page.locator('#play')).toHaveText('播放');
  await expect(page.locator('#state')).toContainText('待机');
});
test('incomplete pose recording cannot play',async({page})=>{
  await page.route('**/poses.csv',r=>r.fulfill({body:fs.readFileSync(path.join(root,url,'../poses.csv'),'utf8').trim().split('\n').slice(0,-1).join('\n')}));
  await page.goto(url);
  await expect(page.locator('#status')).toContainText('动作记录缺失');
  await expect(page.locator('#lab')).toBeHidden();
  await expect(page.locator('#reset')).toBeDisabled();
});
