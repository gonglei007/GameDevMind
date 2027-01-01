const {test,expect,screenshot}=require('../helpers.cjs');
const url='/code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light/index.html';
test('shadow bias preserves cast shadow and clears stripes',async({page},info)=>{
  await page.goto(url);
  await expect(page.locator('#rgbA')).toHaveText('109, 44, 39');
  await expect(page.locator('#rgbB')).toHaveText('147, 54, 44');
  await screenshot(page,info,'light-stripe',page.locator('main'));
  await page.selectOption('#point','1');
  for(const id of ['#rgbA','#rgbB']) await expect(page.locator(id)).toHaveText('113, 112, 108');
  await page.getByRole('button',{name:'投影',exact:true}).click();
  await expect(page.locator('#rgbA')).toHaveText('255, 254, 188');
  await expect(page.locator('#rgbB')).toHaveText('113, 112, 108');
  await page.selectOption('#point','2');
  await expect(page.locator('#rgbB')).toHaveText('255, 254, 188');
});
test('keyboard split, material diagnostics, tone mapping and reset',async({page})=>{
  await page.goto(url);
  await page.locator('#viewer').waitFor();
  await page.getByRole('button',{name:'底色与法线'}).press('Enter');
  await expect(page.locator('#rgbA')).toHaveText('202, 117, 56');
  await expect(page.locator('#rgbB')).toHaveText('127, 127, 0');
  await page.press('#range','Home');
  await expect(page.locator('#range')).toHaveValue('0');
  await page.press('#range','End');
  await expect(page.locator('#range')).toHaveValue('100');
  await page.getByRole('button',{name:'色调映射'}).click();
  await expect(page.locator('#rgbB')).toHaveText('235, 214, 140');
  await page.click('#flip');
  await expect(page.locator('#rgbA')).toHaveText('235, 214, 140');
  await expect(page.locator('#rgbB')).toHaveText('255, 255, 161');
  await page.click('#reset');
  await expect(page.locator('#range')).toHaveValue('50');
  await expect(page.locator('#rgbA')).toHaveText('109, 44, 39');
});
test('missing diagnostic cannot silently replace the reference',async({page})=>{
  await page.route('**/stripe.png',r=>r.abort());
  await page.goto(url);
  await expect(page.locator('#status')).toContainText('实测图缺失');
  await expect(page.locator('#viewer')).toBeHidden();
});

const labUrl=url.replace('index.html','shade.html');
const dir=require('node:path').join(require('../helpers.cjs').root,'code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light');

test('lighting, display curves, sampling and generated diagrams',()=>{
  expect(require(dir+'/check_shade.cjs')()).toBe(6720);
});

test('light angle, visibility and output against two Unity probes',async({page},info)=>{
  const {light,ground}=require(dir+'/shading.js');
  await page.goto(labUrl);
  await screenshot(page,info,'shade-desktop',page.locator('main'));
  const values=await page.evaluate(async()=>{
    const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
    const colors=[];
    for (const name of ['base','normals','sun','shadow','mapped']) {
      const im=new Image();
      im.src='frames/'+name+'.png';
      await im.decode();
      colors.push([448,480].map((x,i)=>{
        ctx.drawImage(im,x,i?354:312,1,1,0,0,1,1);
        return Array.from(ctx.getImageData(0,0,1,1).data.slice(0,3));
      }));
    }
    return colors;
  });
  const dark=light(ground,false),lit=light(ground,true);
  expect(values[0]).toEqual([[226,196,157],[226,196,157]]);
  expect(values[1]).toEqual([[127,255,127],[127,255,127]]);
  expect(values[2]).toEqual([lit.raw,lit.raw]);
  expect(values[3]).toEqual([[dark.raw[0]-1,112,108],lit.raw]);
  expect(values[4]).toEqual([dark.mapped,lit.mapped]);
  await page.click('#blocked');
  await expect(page.locator('#output')).toContainText('114');
  await page.locator('#angle').press('Home');
  await expect(page.locator('#output')).toContainText('114');
  await page.click('#clear');
  await expect(page.locator('#output')).toContainText('255');
  await page.locator('#angle').press('End');
  await expect(page.locator('#output')).toContainText('114');
  await page.click('#ground');
  await expect(page.locator('#output')).toContainText('1.533');
});

test('fix the stripe without losing the separate cast shadow',async({page})=>{
  await page.goto(labUrl);
  const verdict=page.locator('#verdict');
  await expect(verdict).toContainText('49.34 mm，误遮挡');
  await page.fill('#offset','-45');
  await expect(verdict).toContainText('-49.34 mm，受光');
  await expect(page.locator('#marker')).toHaveAttribute('style',/48.75%/);
  await page.fill('#offset','45');
  await page.click('#adjust');
  await expect(verdict).toContainText('受光');
  await expect(verdict).toContainText('投影保留');
  await expect(page.locator('#amount')).toBeDisabled();
  await page.selectOption('#resolution','1024');
  await expect(verdict).toContainText('误遮挡');
  await page.click('#excess');
  await expect(verdict).toContainText('投影丢失');
  await page.click('#reset');
  await page.fill('#span','14');
  await expect(verdict).toContainText('24.67 mm，受光');
  await page.fill('#slope','0');
  await expect(page.locator('#stripTitle')).toContainText('0%');
  await page.fill('#amount','80');
  await expect(verdict).toContainText('投影丢失');
});

test('lighting links open the named image pairs and coordinates',async({page})=>{
  await page.goto(labUrl);
  for(const [key,point,rgb] of [['band',0,'147, 54, 44'],['shadow',1,'113, 112, 108'],
      ['foot',1,'113, 112, 108'],['tile',2,'255, 254, 188'],['window',3,'235, 214, 140'],['edge',5,null]]){
    await page.click('a[href$="='+key+'"]');
    await expect(page.locator('#viewer')).toBeVisible();
    await expect(page.locator('#point')).toHaveValue(String(point));
    if(rgb) await expect(page.locator('#rgbB')).toHaveText(rgb);
    await page.click('a[href="shade.html"]');
    await expect(page.locator('#angleText')).toHaveText('46.8°');
  }
});
