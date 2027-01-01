const {test,expect,screenshot} = require('../helpers.cjs');
const url = '/code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level/index.html';

async function walk(page, route) {
  for (const k of route) await page.keyboard.press('Arrow'+({R:'Right',L:'Left',U:'Up',D:'Down'}[k]));
}

test.beforeEach(async ({page}) => {
  await page.goto(url);
  await expect(page.locator('#chart .tile')).toHaveCount(77);
});

test('empty arrival, collision, failure and restart',async ({page})=>{
  await walk(page,'L');
  await expect(page.locator('#remaining')).toHaveText('余 16 步');
  await walk(page,'RRRRRRRR');
  await expect(page.locator('#message')).toContainText('空船');
  await walk(page,'LLLLLLLL');
  await expect(page.locator('#task')).toHaveText('步数用尽');
  await expect(page.locator('[data-dir=R]')).toBeDisabled();
  await page.click('#reset');
  await expect(page.locator('#remaining')).toHaveText('余 16 步');
  await expect(page.locator('.visited')).toHaveCount(0);
});

for (const route of ['RRRUUDDRRRRR','RRRUURRRDDRR']) {
  test('return with lamp on last step '+route,async ({page})=>{
    await page.click('[data-id="1"]');
    await walk(page,route);
    await expect(page.locator('#remaining')).toHaveText('余 0 步');
    await expect(page.locator('#task')).toHaveText('已携灯回港');
  });
}

test('editor blocks invalid budgets and preserves active progress',async ({page},info)=>{
  await walk(page,'RRR');
  await expect(page.locator('#message')).toContainText('向上走两步');
  await page.click('summary');
  await page.selectOption('#gate','0.6');
  await expect(page.locator('#preview')).toContainText('少 2 步');
  await expect(page.locator('#apply')).toBeDisabled();
  await screenshot(page,info,'gate-draft',page.locator('main'));
  for (const value of ['','9','12.5','23']) {
    await page.fill('#budget',value);
    await expect(page.locator('#apply')).toBeDisabled();
  }
  await page.press('#budget','ArrowUp');
  await page.click('#discard');
  await expect(page.locator('#gate')).toHaveValue('0.9');
  await expect(page.locator('#budget')).toHaveValue('16');
  await expect(page.locator('#remaining')).toHaveText('余 13 步');
  await walk(page,'UU');
  await expect(page.locator('#task')).toHaveText('带灯回港');
});

for (const tight of [false,true]) {
  test('curtain affects local sight only, narrow='+tight,async ({page})=>{
    await page.click('summary');
    if (tight) await page.selectOption('#gate','0.6');
    await page.check('#screen');
    const limit = tight ? 18 : 12;
    await page.fill('#budget',String(limit));
    await expect(page.locator('#preview')).toContainText('灯被遮挡 · 最短 '+limit);
    await page.click('#apply');
    await walk(page,'RRR');
    await expect(page.locator('#message')).toContainText('帆布挡住');
    if (tight) {
      await walk(page,'U');
      await expect(page.locator('#message')).toContainText('闸窄');
      await expect(page.locator('#remaining')).toHaveText('余 15 步');
    }
    await walk(page,tight ? 'RRRUULLLRRRDDRR' : 'UUDDRRRRR');
    await expect(page.locator('#task')).toHaveText('已携灯回港');
    await expect(page.locator('#remaining')).toHaveText('余 0 步');
  });
}

test('south loop overshoots the fork and exceeds allowance', async ({page})=>{
  await walk(page,'RDDRRRRUULLUUDDRRRRR');
  await expect(page.locator('#task')).toHaveText('步数用尽');
  await expect(page.locator('#remaining')).toHaveText('余 0 步');
});

const margin=url.replace('index.html','margin.html');
async function resume(page,track,remaining){
  await page.locator('#resume').click();
  await expect(page.locator('main')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#chart')).toHaveAttribute('aria-label',/第4行第7列/);
  await expect(page.locator('#trail')).toContainText(track==='south'?'→ ↓ ↓ → → → → ↑ ↑':'→ → → → →');
  await expect(page.locator('#remaining')).toHaveText('余 '+remaining+' 步');
}

test('review at the junction, then play the exact 11 remaining moves',async({page},info)=>{
  require(require('node:path').join(require('../helpers.cjs').root,url,'../check_margin.cjs'))();
  const at=id=>page.locator('#'+id);
  await at('review').click();
  await expect(at('reading')).toContainText('Unity 留档 open');
  await expect(at('result')).toContainText('刚好够');
  await screenshot(page,info,'margin',page.locator('main'));
  await at('step').press('ArrowRight');
  await expect(at('tip')).toContainText('2 条最短取灯路线');
  await expect(at('tip')).toContainText('已经来不及');
  await expect(at('result')).toContainText('差 2 步');
  await at('prev').click();
  await resume(page,'main',11);
  await walk(page,'LLUURRRDDRR');
  await expect(at('task')).toHaveText('已携灯回港');
  await at('review').click();
  await expect(at('step')).toHaveValue('5');
  await at('south').click();
  await expect(at('step')).toHaveValue('9');
  await expect(at('result')).toContainText('差 4 步');
  await resume(page,'south',7);
  await walk(page,'LLUURRR');
  await expect(at('task')).toHaveText('步数用尽');
  await at('review').click();
  await at('budget').fill('20');
  await expect(at('result')).toContainText('刚好够');
  await resume(page,'south',11);
  await walk(page,'LLUUDDRRRRR');
  await expect(at('task')).toHaveText('已携灯回港');
});

test('curtain, geometry and budget are independent',async({page})=>{
  await page.goto(margin);
  const at=id=>page.locator('#'+id);
  await at('east').click();
  await expect(at('instructions')).toContainText('→ → → ↓ ↓ → →');
  await at('curtain').press('Space');
  await expect(at('reading')).toContainText('screen · 能过闸，看不见灯，开局最少 12');
  await at('narrow').click();
  await expect(at('reading')).toContainText('both · 不能过闸，看不见灯');
  await expect(at('fork')).toBeDisabled();
  await expect(at('resume')).not.toHaveAttribute('href',/.+/);
  await at('preset-narrow').click();
  await expect(at('reading')).toContainText('narrow · 不能过闸，看得见灯，开局最少 18');
  await at('budget').fill('18');
  await expect(at('result')).toContainText('刚好够');
  await resume(page,'main',13);
  await walk(page,'RUULLLRRRDDRR');
  await expect(at('task')).toHaveText('已携灯回港');
  await page.goto(url+'?profile=narrow&track=south&step=13&budget=18');
  await expect(at('remaining')).toHaveText('余 16 步');
  await expect(at('active')).toContainText('初航');
});

test('a mismatched Unity capture cannot label a model as measured',async({page})=>{
  await page.route('**/results.csv',async route=>{
    const response=await route.fetch();
    await route.fulfill({response,body:(await response.text()).replace('open,1,1,12','open,1,1,18')});
  });
  await page.goto(margin);
  await expect(page.locator('#reading')).toContainText('仅作推演');
  await page.locator('#preset-both').click();
  await expect(page.locator('#reading')).not.toContainText('Unity 留档');
});

test('a delayed map keeps controls inert until the south trail is restored',async({page})=>{
  let release;
  const ready=new Promise(resolve=>{release=resolve;});
  await page.route('**/level.json',async route=>{
    await ready;
    await route.continue();
  });
  await page.goto(url+'?profile=open&track=south&step=9&budget=20',{waitUntil:'domcontentloaded'});
  try {
    await expect(page.locator('main')).toHaveAttribute('inert','');
    await expect(page.locator('#loading')).toBeVisible();
    await walk(page,'R');
  } finally {
    release();
  }
  await expect(page.locator('main')).toHaveAttribute('aria-busy','false');
  await expect(page.locator('#loading')).toBeHidden();
  await expect(page.locator('#remaining')).toHaveText('余 11 步');
  await walk(page,'LLUUDDRRRRR');
  await expect(page.locator('#task')).toHaveText('已携灯回港');
});
