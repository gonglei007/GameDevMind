const {test,expect,screenshot,root}=require('../helpers.cjs');
const fs=require('node:fs'),path=require('node:path');
const url='/code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens/index.html';
const lines=fs.readFileSync(path.join(root,url,'../frames/track.csv'),'utf8').trim().split(/\r?\n/).slice(1);
test('compare both views against four complete Unity tracks',async({page},info)=>{
  await page.goto(url);
  await expect(page.locator('#viewer')).toBeVisible();
  await screenshot(page,info,'lens-compare',page.locator('main'));
  for(let i=0;i<4;i++){
    await page.locator('nav button').nth(i).click();
    const values=await page.evaluate(()=>Array.from({length:49},(_,f)=>{
      const input=document.querySelector('#frame');
      input.value=f;
      input.dispatchEvent(new Event('input'));
      return [...document.querySelectorAll('article')].map(card=>[
        card.querySelector('.count').innerText,...[...card.querySelectorAll('b')].map(b=>b.innerText)]);
    }));
    const expected=index=>{
      const r=lines[index].split(',').map(Number);
      return [r[18]+' / '+r[19]+' px',r[9].toFixed(3)+' m',r[13].toFixed(3),r[16]?'侵入':'净空',r[17]?'相交':'净空'];
    };
    expect(values).toEqual(values.map((_,f)=>[expected(i*49+f),expected((i===2?0:2)*49+f)]));
  }
});
test('keyboard steps through cut, changes angle and stops playback',async({page})=>{
  await page.goto(url);
  const rgb=()=>page.locator('canvas').first().evaluate(c=>Array.from(c.getContext('2d').getImageData(240,135,1,1).data).slice(0,3));
  await expect(page.locator('#viewer')).toBeVisible();
  expect(await rgb()).toEqual([165,63,50]);
  await page.getByRole('button',{name:'球扫收放'}).press('Enter');
  expect(await rgb()).toEqual([201,71,48]);
  await page.locator('.keys button').last().press('Space');
  await page.press('#frame','ArrowLeft');
  await expect(page.locator('#index')).toHaveText('39');
  await page.press('#next','Enter');
  await expect(page.locator('.count').first()).toHaveText('1674 / 1674 px');
  await page.press('#play','Space');
  await expect(page.locator('#next')).toBeDisabled();
  await expect(page.locator('#play')).toHaveText('慢放');
});
for(const file of ['late.png','track.csv']){
  test('fail closed on incomplete '+file,async({page})=>{
    await page.route('**/frames/'+file,r=>file.endsWith('csv')?r.fulfill({body:'mode,frame'}):r.abort());
    await page.goto(url);
    await expect(page.locator('#status')).toContainText('轨迹或图集缺失');
    await expect(page.locator('#viewer')).toBeHidden();
  });
}

const space=url.replace('index.html','space.html');
test('reconstruct the archived camera poses and regenerate the article diagrams in memory',()=>{
  const check=require(path.join(root,url,'../check_space.cjs'));
  expect(check()).toBeLessThan(.00001);
});
test('change geometry without changing the Unity frame',async({page},info)=>{
  await page.goto(space);
  await expect(page.locator('#arm')).toHaveText('3.112 m');
  await screenshot(page,info,'space-full',page.locator('main'));
  const pixels=()=>page.locator('canvas').evaluate(el=>el.toDataURL());
  const original=await pixels();
  await page.press('#fov','End');
  await expect(page.locator('#arm')).toHaveText('2.885 m');
  await expect(page.locator('#ref')).toHaveText('原臂长 3.112 m');
  await expect(page.locator('#state')).toContainText('参数已改');
  await page.press('#near','Home');
  await expect(page.locator('#triangle')).toContainText('0.150');
  expect(await pixels()===original).toBeTruthy();
  await page.click('#reset');
  const box=await page.locator('[data-wall]').boundingBox();
  const x=box.x+box.width/2,y=box.y+box.height/2;
  await page.mouse.move(x,y);
  await page.mouse.down();
  await page.mouse.move(x+47,y,{steps:5});
  await page.mouse.up();
  await expect(page.locator('#arm')).toHaveText('5.207 m');
  await page.click('#reset');
  await expect(page.locator('#wall')).toHaveValue('0');
  await expect(page.locator('#arm')).toHaveText('3.112 m');
});
test('forward and backward through the recovery and hard cut',async({page})=>{
  await page.goto(space+'?frame=25');
  await expect(page.locator('#arm')).toHaveText('3.674 m');
  await page.press('#wait','End');
  await expect(page.locator('#arm')).toHaveText('3.084 m');
  await page.fill('#frame','40');
  await expect(page.locator('#arm')).toHaveText('5.779 m');
  await page.fill('#frame','25');
  await expect(page.locator('#arm')).toHaveText('3.084 m');
  await page.getByRole('button',{name:'中心射线'}).click();
  await page.click('#record');
  await expect(page.locator('#index')).toHaveText('25');
  await expect(page.locator('article h2').first()).toHaveText('中心射线');
  await page.click('#experiment');
  await expect(page.locator('#number')).toHaveText('25');
  await expect(page.getByRole('button',{name:'中心射线'})).toHaveAttribute('aria-pressed','true');
});
test('no predictions with a truncated input',async({page})=>{
  await page.route('**/track.csv',r=>r.fulfill({body:'mode,frame'}));
  await page.goto(space);
  await expect(page.locator('#status')).toContainText('缺失');
  await expect(page.locator('#lab')).toBeHidden();
});
