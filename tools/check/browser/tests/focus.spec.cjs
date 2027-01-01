const {test,expect,screenshot,root}=require('../helpers.cjs');
const dir='code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art';
const url='/'+dir+'/focus.html';
const check=require('node:path').join(root,dir,'check_focus.cjs');

test('centre projection, control keys and clipped light',async({page},info)=>{
  expect(require(check)()).toBe(2196);
  await page.goto(url);
  await expect(page.locator('#match')).toContainText('33.3 px，原图中心列命中 33 个');
  await screenshot(page,info,'focus',page.locator('main'));
  await page.locator('#angle').press('Home');
  await expect(page.locator('#answer')).toContainText('40.8 px');
  await page.locator('#extra').press('End');
  await expect(page.locator('#answer')).toContainText('40.8 px');
  await page.locator('#angle').press('End');
  await expect(page.locator('#projection')).toContainText('全遮住');
  await expect(page.locator('#match')).toContainText('推演');
  await page.getByRole('button',{name:'只收短檐口'}).click();
  await expect(page.locator('#answer')).toContainText('8.9 px');
  await page.locator('#rows').selectOption('270');
  await expect(page.locator('#answer')).toContainText('4.4 px');
  await page.locator('#height').press('Home');
  await expect(page.locator('#answer')).toContainText('0.0 px');
  await page.locator('#sides').selectOption('6');
  await expect(page.locator('#answer')).toContainText('0.3 px');
  await page.locator('#reset').click();
  await expect(page.locator('#degrees')).toHaveText('21°');
  await expect(page.locator('#match')).toContainText('33.3 px');
});

test('read the four Unity frames at native size',async({page})=>{
  await page.goto(url);
  for(const [name,counts] of [
    ['busy','村窗 2142 · 灯室 2566。中心列 x=699 命中 33 个（y=135–167）'],
    ['lit','村窗 0 · 灯室 2566。中心列 x=699 命中 33 个（y=135–167）'],
    ['unlit','村窗 0 · 灯室 0。中心列 x=699 命中 0 个'],
    ['low','村窗 0 · 灯室 745。中心列 x=349 命中 17 个（y=67–83）']
  ]){
    await page.locator('[data-frame='+name+']').click();
    await expect(page.locator('#values')).toContainText(counts);
    await page.locator('#still').evaluate(img=>img.decode());
    await expect(page.locator('#original')).toHaveAttribute('href','frames/'+name+'.png');
    if(name==='unlit') await expect(page.locator('#match')).toContainText('材质已熄灭');
  }
  await expect(page.locator('#match')).toContainText('推演');
  await page.locator('#align').click();
  await expect(page.locator('#match')).toContainText('16.8 px，原图中心列命中 17 个');
  await expect(page.locator('#angle')).toBeFocused();
});

test('a changed checksum or pixel count withdraws the comparison',async({page})=>{
  await page.route('**/capture.json',async route=>{
    const data=await (await route.fetch()).json();
    data.sha256['busy.png']=data.sha256['lit.png'];
    data.counts.lit.lamp++;
    await route.fulfill({json:data});
  });
  await page.goto(url);
  for(const name of ['busy','lit']){
    await page.locator('[data-frame='+name+']').click();
    await expect(page.locator('#source')).toContainText('未通过核对');
    await expect(page.locator('#match')).toBeEmpty();
    await expect(page.locator('#boxes')).toBeHidden();
  }
  await page.locator('[data-frame=low]').click();
  await expect(page.locator('#values')).toContainText('17 个');
});
