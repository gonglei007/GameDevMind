const {test, expect, screenshot} = require('../helpers.cjs');
const url = '/code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui/index.html';

test.beforeEach(async ({page}) => {
  await page.goto(url);
  await expect(page.getByRole('heading', {name:'暗礁航段'})).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.locator('#tower').evaluate(img => img.decode());
});

test('modal keeps keyboard focus, cancel restores the trigger', async ({page}, info) => {
  await page.keyboard.press('Tab');
  await expect(page.locator('#sail')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.locator('#light')).toBeFocused();
  await screenshot(page, info, 'reef', page.locator('main'));
  await page.keyboard.press('Enter');
  await expect(page.locator('#cancel')).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.locator('#accept')).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.locator('dialog')).not.toBeVisible();
  await expect(page.locator('#light')).toBeFocused();
  await expect(page.locator('#count')).toHaveText('本次提交 0');
  await page.keyboard.press('Space');
  await page.locator('#cancel').click();
  await expect(page.locator('#light')).toBeFocused();
  await expect(page.locator('#fuel')).toHaveText('3 格');
});

test('insufficient fuel still allows sailing and replay', async ({page}) => {
  await page.selectOption('#start', '2');
  await expect(page.locator('#light')).toBeDisabled();
  await expect(page.locator('#hint')).toContainText('还差 1 格');
  await page.locator('#sail').click();
  await expect(page.locator('#status')).toContainText('已直航');
  await expect(page.locator('#fuel')).toHaveText('1 格');
  await page.locator('#again').click();
  await expect(page.locator('#sail')).toBeFocused();
  await expect(page.locator('#fuel')).toHaveText('2 格');
});

test('unknown result keeps the original fuel and resolves once', async ({page}) => {
  await page.check('#delay');
  await page.click('#light');
  await page.click('#accept');
  await expect(page.locator('#sail')).toBeDisabled();
  await expect(page.locator('#start')).toBeDisabled();
  await expect(page.locator('#lookup')).toBeFocused();
  await expect(page.locator('#status')).toContainText('结果未知');
  await expect(page.locator('#fuel')).toHaveText('3 格');
  await page.keyboard.press('Enter');
  await expect(page.locator('#status')).toContainText('搁浅。本局结算 0 分');
  await expect(page.locator('#fuel')).toHaveText('0 格');
  await expect(page.locator('#tower')).toHaveAttribute('src', /\/lit.png$/);
  await page.locator('#tower').evaluate(img => img.decode());
  await expect(page.locator('#count')).toHaveText('本次提交 1');
  await expect(page.locator('#lookup')).toBeHidden();
  await page.click('#again');
  await expect(page.locator('#tower')).toHaveAttribute('src', /\/unlit.png$/);
});

test('double activation with reduced motion commits one light', async ({page}) => {
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.selectOption('#start', '4');
  await page.locator('#light').dblclick();
  await expect(page.locator('#light')).toBeDisabled();
  await expect(page.locator('#status')).toHaveCSS('animation-name','none');
  await expect(page.locator('#status')).toContainText('本段暂存 4 分');
  await expect(page.locator('#fuel')).toHaveText('1 格');
  await expect(page.locator('#count')).toHaveText('本次提交 1');
});

const labPath=require('node:path').join(require('../helpers.cjs').root,url,'..');
const targets=url.replace('index.html','targets.html');
test('layout budget agrees with the real route buttons and the layer archive',async({page})=>{
  require(labPath+'/check_targets.cjs')();
  const {layout,defaults}=require(labPath+'/targets-model.js');
  for(const [width,font] of [[320,16],[365,16],[366,16],[390,16],[390,24],[547,24],[548,24]]){
    await page.setViewportSize({width,height:975});
    await page.evaluate(size=>{document.documentElement.style.fontSize=size+'px';},font);
    const d=layout({...defaults,width,font});
    const a=await page.locator('#sail').boundingBox(),b=await page.locator('#light').boundingBox();
    expect(a.y===b.y,[width,font].join('/')).toBe(d.pair);
    expect([a.x,b.x]).toEqual(d.positions);
    expect([a.width,b.width]).toEqual([d.size,d.size]);
  }
});
test('measure a one pixel boundary and resume the selected fuel',async({page},info)=>{
  await page.goto(targets);
  const at=id=>page.locator('#'+id);
  await expect(at('answer')).toContainText('对应留档 fading');
  await screenshot(page,info,'targets-desktop',page.locator('main'));
  await at('widths-365').click();
  await expect(at('calc')).toContainText('换行后每枚 299');
  await at('width').press('ArrowRight');
  await expect(at('calc')).toContainText('并排后每枚 144');
  await at('widths-320').click();
  await at('policies-fixed').click();
  await expect(at('calc')).toContainText('比预留少 23');
  await at('policies-auto').click();
  await at('widths-390').click();
  await at('font').press('End');
  await expect(at('calc')).toContainText('并排起点 548');
  await at('reset').click();
  await at('left').fill('28');
  await at('right').fill('28');
  await expect(at('calc')).toContainText('并排后每枚 144');
  await at('left').press('ArrowRight');
  await expect(at('calc')).toContainText('换行后每枚 299');
  await at('fuels-2').click();
  await expect(at('decision')).toContainText('禁用');
  await at('voyage').click();
  await expect(at('light')).toBeDisabled();
  await at('lab').click();
  await expect(at('fuels-2')).toHaveAttribute('aria-pressed','true');
  await at('fuels-4').click();
  await expect(at('decision')).toContainText('直接提交');
  await at('voyage').click();
  await at('light').click();
  await expect(page.locator('dialog')).toBeHidden();
  await expect(at('count')).toContainText('提交 1');
});
test('focus, raycast target and execution are independent',async({page})=>{
  await page.goto(targets+'#layers');
  const at=id=>page.locator('#'+id);
  for(const [id,hit,action] of [['base','出发','执行一次「出发」'],['open','取消','执行一次「取消」'],
    ['fading','取消','没有回调'],['returned','出发','执行一次「出发」']]){
    await at('stages-'+id).click();
    await expect(at('answer')).toContainText('对应留档 '+id);
    await expect(at('answer')).toContainText('命中「'+hit+'」');
    await expect(at('answer')).toContainText(action);
    await expect(at('records').locator('.selected')).toHaveAttribute('data-id',id);
  }
  await at('stages-fading').click();
  await at('alpha').press('End');
  await expect(at('answer')).toContainText('没有回调');
  await expect(at('answer')).toContainText('仅为模型');
  await at('block').press('Space');
  await expect(at('answer')).toContainText('命中「出发」，焦点在「取消」。本次没有回调');
  await at('launch').check();
  await expect(at('answer')).toContainText('执行一次「出发」');
  await expect(page.locator('tr.selected')).toHaveCount(0);
});
test('a stale Unity row cannot be shown as a verified match',async({page})=>{
  await page.route('**/hits.csv',async route=>{
    const response=await route.fetch();
    await route.fulfill({response,body:(await response.text()).replace('fading,Cancel','fading,Launch')});
  });
  await page.goto(targets);
  await expect(page.locator('#records')).toContainText('与模型不符');
  await expect(page.locator('#answer')).toContainText('仅为模型');
});
