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
