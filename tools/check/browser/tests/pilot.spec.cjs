const {test,expect,screenshot,root}=require('../helpers.cjs');
const fs=require('node:fs'),path=require('node:path');
const url='/code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input/index.html';
const lines=fs.readFileSync(path.join(root,url,'../records/track.csv'),'utf8').trim().split(/\r?\n/).slice(1);
test('matches every update of all three Unity takes',async({page},info)=>{
  await page.goto(url);
  await expect(page.locator('#viewer')).toBeVisible();
  await screenshot(page,info,'pilot-compare',page.locator('main'));
  for(const [i,hz] of [30,60,120].entries()){
    await page.locator('nav button').nth(i).click();
    const actual=await page.evaluate(n=>Array.from({length:n},(_,j)=>{
      const slider=document.querySelector('#frame');
      slider.value=j+1;
      slider.dispatchEvent(new Event('input'));
      const text=id=>document.getElementById(id).textContent;
      return [text('pressed'),text('held'),text('steps'),text('pending'),text('note').split('。')[0]];
    }),hz);
    expect(actual).toEqual(lines.filter(l=>l.startsWith(hz+',')).map(l=>{
      const r=l.split(','),start=Number(r[4])+1,end=Number(r[5]);
      return [r[7]?r[7].replaceAll('|','、')+' ms':'无',r[2]==='1'?'按住':'松开',
        start>end?'无':start===end?String(end):start+' 至 '+end,r[9]+' 条',
        '按帧复制 '+r[6]+' 次，按时分步 '+(r[8]?r[8].split('|').length:0)+' 次'];
    }));
    const counts=[[8,5,9,8],[8,6,4,8],[8,7,2,8]][i];
    await expect(page.locator('.summary b')).toHaveText(counts.map(String));
    for(const [j,n] of counts.entries())await expect(page.locator('circle[data-row="'+j+'"]')).toHaveCount(n);
  }
});
test('keyboard tracks an edge through a zero-step update',async({page})=>{
  await page.goto(url);
  await page.getByRole('button',{name:'60 Hz'}).press('Enter');
  await expect(page.locator('#pending')).toHaveText('2 条');
  await page.press('#frame','ArrowRight');
  await expect(page.locator('#note')).toContainText('404 ms → 第 21 步，413 ms → 第 21 步');
  await page.press('#prev','Space');
  await expect(page.locator('#steps')).toHaveText('无');
});
for(const bad of [lines.slice(1),lines.map(l=>l.replace('800@40','800@41'))]){
  test('reject invalid timeline of length '+bad.length,async({page})=>{
    await page.route('**/records/track.csv',async route=>{
      const original=await route.fetch();
      const header=(await original.text()).split(/\r?\n/)[0];
      await route.fulfill({body:[header,...bad].join('\n')});
    });
    await page.goto(url);
    await expect(page.locator('#status')).toContainText('轨迹缺失');
    await expect(page.locator('#viewer')).toBeHidden();
  });
}
