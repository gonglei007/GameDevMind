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

test('arm diagrams and IK match all four Unity turns',()=>{
  const stats=require(path.join(root,url,'../check_reach.cjs'))();
  expect(stats.frames).toEqual([38]);
  expect(stats.over).toBe(22);
});

test('grip paths, reach limits, time sampling and archive round trip',async({page},info)=>{
  await page.goto(url.replace('index.html','reach.html'));
  const at=id=>page.locator('#'+id);
  const mode=id=>page.locator('[data-mode="'+id+'"]');
  await expect(at('explain')).toContainText('93.04 mm');
  await screenshot(page,info,'reach-desktop',page.locator('main'));
  await mode('key').click();
  await expect(at('explain')).toContainText('0.00 mm');
  await expect(at('over')).toContainText('22.09 mm · 超线 22 帧');
  await expect(at('match')).toContainText('只有推算');
  await at('worst').click();
  await expect(at('frame')).toHaveValue('38');
  await mode('ik').click();
  await expect(at('over')).toContainText('峰值 0.00');
  await at('frame').press('ArrowLeft');
  await expect(at('frame')).toHaveValue('37');
  await at('short').click();
  await expect(at('budget')).toContainText('至少差 80.00');
  await at('archive').click();
  await expect(at('mm')).toHaveText('80.00');
  await at('experiment').click();
  await expect(at('a')).toHaveValue('245');
  await at('shift').fill('80');
  await expect(at('over')).toContainText('峰值 0.00');
  await expect(at('archive')).toHaveAttribute('href','index.html?mode=ik&f=30');
  await at('shift').fill('100');
  await at('radius').fill('145');
  await expect(at('budget')).toContainText('至少差 20.00');
  await at('lag').click();
  await expect(at('explain')).toContainText('43.66 mm');
  await at('archive').click();
  await expect(at('mm')).toHaveText('43.66');
  await at('experiment').click();
  await expect(at('frame')).toHaveValue('34');
  await at('next').click();
  await expect(at('explain')).toContainText('0.00 mm');
  await at('interval').fill('2');
  await expect(at('over')).toContainText('10.99 mm');
  await at('frame').press('End');
  await at('play').click();
  await expect(at('frame')).not.toHaveValue('45');
  await at('reset').click();
  await expect(at('play')).toHaveText('慢放');
  await expect(at('interval')).toBeDisabled();
  await expect(at('explain')).toContainText('93.04 mm');
});
