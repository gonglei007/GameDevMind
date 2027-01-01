const {test,expect,screenshot,root}=require('../helpers.cjs');
const fs=require('node:fs');
const path=require('node:path');
const base='code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact';
const csv=fs.readFileSync(path.join(root,base,'results.csv'),'utf8').trim().split(/\r?\n/).slice(1);

test('all 47 Unity samples have the correct coordinates and readings',async({page})=>{
  await page.goto('/'+base+'/index.html');
  const groups=[['discrete','continuous','substeps'],['slide','bounce'],['light','heavy','push','fine'],['controller']];
  const fmt=x=>String(Math.round(x*1000)/1000);
  let count=0;
  for(const [index,ids] of groups.entries()){
    await page.locator('#trial').waitFor();
    await expect(page.locator('#trial')).toBeEnabled();
    await page.locator('nav button').nth(index).click();
    for(const id of ids){
      await page.selectOption('#trial',id);
      const rows=csv.filter(line=>line.startsWith(id+','));
      for(const line of rows.reverse()){
        const [,step,ms,x,z,vx,vz,side]=line.split(',');
        const suffix=side==='1'?'侧撞':'速度 ('+fmt(vx)+', '+fmt(vz)+') m/s';
        await expect(page.locator('#reading')).toHaveText('位置 ('+fmt(x)+', '+fmt(z)+') m · '+suffix);
        await expect(page.locator('#step')).toHaveText(side==='1'?'一次移动':step+'/'+rows.length+' · '+ms+' ms');
        const dot=page.locator('#plot circle').last();
        expect(Number(await dot.getAttribute('cx'))).toBeCloseTo(60+180*x,4);
        expect(Number(await dot.getAttribute('cy'))).toBeCloseTo(218-180*z,4);
        count++;
        if(Number(step)>1) await page.click('#prev');
      }
    }
  }
  expect(count).toBe(47);
});

test('touching and stopping occur on successive substeps',async({page},info)=>{
  await page.goto('/'+base+'/index.html');
  await page.selectOption('#trial','substeps');
  await page.press('#seek','Home');
  for(let i=0;i<3;i++) await page.press('#seek','ArrowRight');
  await expect(page.locator('#reading')).toContainText('速度 (100, 0)');
  await screenshot(page,info,'impact-step',page.locator('main'));
  await page.click('#next');
  await expect(page.locator('#reading')).toHaveText('位置 (0.8, 0) m · 速度 (0, 0) m/s');
  await page.click('#reset');
  await expect(page.locator('#headline')).toHaveText('穿过薄墙');
});

test('parameter estimates leave measured values unchanged',async({page})=>{
  await page.goto('/'+base+'/index.html');
  await expect(page.locator('#trial')).toBeEnabled();
  for(const [i,answer] of ['3 米','(-4, 3)','1 m/s','0.5 米'].entries()){
    await page.locator('nav button').nth(i).click();
    const current=await page.locator('#reading').innerText();
    await page.press('#param','End');
    await expect(page.locator('#answer')).toContainText(answer);
    await expect(page.locator('#reading')).toHaveText(current);
  }
});

test('incomplete records cannot be displayed as measurements',async({page})=>{
  await page.route('**/results.csv',route=>route.fulfill({body:'trial,step,ms,x,z,vx,vz,side,sweep\n'+csv.slice(0,-1).join('\n')}));
  await page.goto('/'+base+'/index.html');
  await expect(page.locator('#headline')).toContainText('未能读取');
  await expect(page.locator('#trial')).toBeDisabled();
});

test('wall sampling, response, diagrams and archived controls',()=>{
  expect(require(path.join(root,base,'check_sweep.cjs'))()).toEqual({count:10800,rows:47});
});

test('two subdivisions catch the wall and three miss it',async({page},info)=>{
  await page.goto('/'+base+'/sweep.html');
  const report=page.locator('#report');
  await expect(report).toContainText('漏掉');
  await screenshot(page,info,'sweep-desktop',page.locator('main'));
  await page.click('[data-n="2"]');
  await expect(report).toContainText('时刻 10 ms');
  await page.locator('#parts').press('ArrowRight');
  await expect(report).toContainText('漏掉');
  await page.fill('#wall','1050');
  await expect(report).toContainText('时刻 13.333 ms');
  await page.click('#jump');
  await expect(page.locator('#time')).toHaveAttribute('aria-valuetext','8.5 ms');
  await page.fill('#speed','0');
  await expect(page.locator('#jump')).toBeDisabled();
  await expect(report).toContainText('未接触');
  await page.click('#reset');
  await page.fill('#duration','8');
  await expect(report).toContainText('时刻 8 ms');
  await page.fill('#radius','50');
  await expect(report).toContainText('未接触');
  await page.click('#reset');
  await page.fill('#width','150');
  await expect(report).toContainText('时刻 13.333 ms');
  await expect(page.locator('#post')).toContainText('(-2, 3)');
  await page.fill('#e','0');
  await page.fill('#tangent','2');
  await expect(page.locator('#post')).toContainText('(0, 2)');
  await page.fill('#e','1');
  await expect(page.locator('#energy')).toContainText('20 J 变为 20 J');
});

test('changed inputs never replace recorded Unity samples',async({page})=>{
  await page.goto('/'+base+'/sweep.html');
  for(const [q,expected] of [['substeps&step=4','速度 (100, 0)'],['substeps&step=5','速度 (0, 0)'],
      ['bounce','速度 (-2, 3)'],['slide','速度 (0, 3)'],['discrete','位置 (2, 0)'],['continuous','位置 (0.8, 0)']]){
    await page.fill('#e','1');
    await page.fill('#speed','0');
    await page.click('a[href$="'+q+'"]');
    await expect(page.locator('#reading')).toContainText(expected);
    await page.click('a[href="sweep.html"]');
  }
});
