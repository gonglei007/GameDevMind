const {test,expect,root,screenshot}=require('../helpers.cjs');
const path=require('node:path');
const url='/code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio/index.html';

test('seven Unity presets, model and inline diagrams agree',async({page},info)=>{
  require(path.join(root,url,'../check_charts.cjs'))();
  await page.goto(url);
  await expect(page.locator('#match')).toContainText('Unity · far');
  await screenshot(page,info,'bell',page.locator('main'));
  for(const id of ['center','left','right','far','duck','restore','stop']){
    await page.locator('#stage-'+id).click();
    await expect(page.locator('tr.selected')).toHaveAttribute('data-id',id);
    const rms=await page.locator('tr.selected td').allTextContents();
    for(const [i,v] of rms.entries())await expect(page.locator('#meters div').nth(i)).toContainText(Number(v).toFixed(6));
  }
  await expect(page.locator('#play')).toBeDisabled();
  await page.locator('#reset').click();
  await page.locator('#yaw').fill('180');
  await expect(page.locator('#meters div').first()).toContainText('0.044194');
  await expect(page.locator('tr.selected')).toHaveCount(0);
  await page.locator('#spatial').press('Space');
  await expect(page.locator('#meters div')).toHaveText(['左 RMS0.062500','右 RMS0.062500']);
  await page.locator('#reset').click();
  await expect(page.locator('#math')).toContainText('-6.02 dB');
  await expect(page.locator('tr.selected')).toHaveAttribute('data-id','far');
});

test('two equal readings diverge after one step and either condition can be inspected',async({page})=>{
  await page.goto(url+'#compare');
  const at=id=>page.locator('#'+id);
  await expect(at('pair')).toContainText(/50%.*50%/);
  await at('step').press('ArrowRight');
  await expect(at('pair')).toContainText(/40%.*45%/);
  await at('caseB').click();
  await expect(at('x')).toHaveValue('2');
  await expect(at('gain')).toHaveValue('50');
  await expect(at('match')).toContainText('仅为模型');
  await at('step').press('End');
  await at('caseA').click();
  await expect(at('play')).toBeDisabled();
  await at('x').press('ArrowLeft');
  await expect(at('play')).toBeEnabled();
  await at('reset').click();
  await expect(at('step')).toHaveValue('0');
});

test('browser calibration channels match center, mirror, attenuation, duck and silence',async({page})=>{
  await page.goto(url);
  const samples=await page.evaluate(async()=>{
    const result=[];
    for(const id of Object.keys(Probe.settings)){
      const ctx=new OfflineAudioContext(2,33600,48000);
      calibration(ctx,Probe.measure(Probe.preset(id)).peaks);
      const audio=await ctx.startRendering();
      result.push([0,1].map(ch=>{
        const data=audio.getChannelData(ch);
        // 0.2 s, 75 cycles inside the constant portion of the envelope.
        const sum=data.slice(4800,14400).reduce((a,v)=>a+v*v,0);
        if(data.slice(30000).some(v=>v!==0))throw Error('tail');
        return Math.sqrt(sum/9600);
      }));
    }
    return result;
  });
  const ref=.125/Math.SQRT2;
  const levels=[[.0625,.0625],[ref,0],[0,ref],[0,ref/2],[.015625,.015625],[.0625,.0625],[0,0]];
  samples.forEach((pair,i)=>pair.forEach((v,k)=>expect(v).toBeCloseTo(levels[i][k],6)));
  await page.locator('#play').click();
  await expect(page.locator('#status')).toHaveText('试听结束');
});

test('mismatched capture clears Unity labels',async({page})=>{
  await page.route('**/levels.csv',async route=>{
    const response=await route.fetch();
    await route.fulfill({response,body:(await response.text()).replace('0.04419417','0.01419417')});
  });
  await page.goto(url);
  await expect(page.locator('#records')).toContainText('与模型不符');
  await page.locator('#stage-far').click();
  await expect(page.locator('#match')).toContainText('仅为模型');
});
