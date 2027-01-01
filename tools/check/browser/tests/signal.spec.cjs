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

const spray=url.replace('index.html','spray.html');
test('spray coverage, alpha, and static diagrams',()=>{
  require(path.join(root,url,'../check_spray.cjs'))();
});

test('compare all 1080 early warning samples against the archived pairs',async({page})=>{
  await page.goto(spray);
  const errors=await page.evaluate(async()=>{
    const clear=await fetchRecordForTest('clear');
    async function fetchRecordForTest(id){
      const pixels=await Promise.all(['on','off'].map(async state=>{
        const image=new Image();
        image.src='frames/'+id+'-'+state+'.png';
        await image.decode();
        const c=document.createElement('canvas');
        c.width=960;c.height=540;
        const ctx=c.getContext('2d');
        ctx.drawImage(image,0,0);
        return ctx.getImageData(0,0,960,540).data;
      }));
      return Spray.measure(...pixels,false);
    }
    return Promise.all(['crowd','small','few'].map(async id=>{
      const rows=Spray.scene(Spray.preset(id)).rows;
      const actual=await fetchRecordForTest(id);
      return Math.max(...rows.map((r,i)=>Math.abs(clear[i].d*r.through-actual[i].d)));
    }));
  });
  for(const e of errors) expect(e).toBeLessThan(2);
});

test('probe a single exit, compare equal areas, fade, crop and return',async({page},info)=>{
  const at=id=>page.locator('#'+id);
  await page.goto(spray);
  await expect(at('rgb')).toContainText('(620, 190) · D = 0');
  await expect(at('hits')).toContainText('达线 144');
  await screenshot(page,info,'spray-desktop',page.locator('main'));
  await at('trial-few').click();
  await expect(at('reading')).toContainText('84.44%');
  await expect(at('rgb')).toContainText('D = 180');
  await at('lower').click();
  await expect(at('rgb')).toContainText('D = 7');
  await at('trial-small').click();
  await expect(at('rgb')).toContainText('D = 238');
  await at('switch').click();
  await expect(at('image')).toHaveAttribute('src','frames/small-off.png');
  await at('angle').press('ArrowRight');
  await expect(at('angle')).toHaveValue('68');
  await at('opacity').fill('0');
  await expect(at('reading')).toContainText('100.00%');
  await expect(at('record')).toBeHidden();
  await expect(at('status')).toContainText('只有模型');
  await at('trial-crowd').click();
  await at('angle').press('Home');
  await at('late').click();
  await expect(at('rgb')).toContainText('D = 196');
  await at('fog').click();
  await expect(at('rgb')).toContainText('D = 71');
  await at('fog').click();
  await at('zoom').click();
  await at('angle').fill('90');
  await expect(at('hits')).toContainText('画外 136');
  await expect(at('cross')).toBeHidden();
  await expect(at('rgb')).toContainText('画外');
  await at('archive').click();
  await expect(at('out')).toHaveText('136');
  await at('model').click();
  await expect(at('hits')).toContainText('画外 136');
  await at('reset').click();
  await expect(at('rgb')).toContainText('(620, 190) · D = 0');
});

test('a broken pair cannot leave a stale Unity reading',async({page})=>{
  await page.route('**/few-off.png',r=>r.abort());
  await page.goto(spray);
  await expect(page.locator('#rgb')).toContainText('D = 0');
  await page.click('#trial-few');
  await expect(page.locator('#status')).toContainText('原图缺失');
  await expect(page.locator('#record')).toBeHidden();
});
