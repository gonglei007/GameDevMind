const {test, expect, screenshot, root} = require('../helpers.cjs');
const story = require(require('node:path').join(root,'code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story/story.json'));
const url = '/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story/index.html';
const nodes = new Map(story.nodes.map(n => [n.path,n]));
const totals = { L:'余油 3 格 · 暂存 2 分', LD:'余油 2 格 · 暂存 2 分',
  LL:'余油 0 格 · 搁浅，结算 0 分', LDL:'余油 0 格 · 抵港，结算 5 分', LDD:'余油 1 格 · 抵港，结算 2 分' };

async function check(page, path, read) {
  const n = nodes.get(path);
  await expect(page.locator('#place')).toHaveText(n.place);
  await expect(page.locator('#stats')).toHaveText(totals[path]);
  await expect(page.locator('#task')).toHaveText('任务 · '+n.task);
  await expect(page.locator('#record')).toHaveText(read ? story.clue : '');
  await expect(page.locator('#line')).toBeVisible();
  await expect(page.locator('#line')).toHaveText(read ? n.known : n.line);
  await expect(page.locator('#beat')).toBeEmpty();
  await page.locator('#tower').evaluate(img=>img.decode());
  const lit = path === 'LL' || path === 'LDL';
  await expect(page.locator('#tower')).toHaveAttribute('src',lit ? /\/lit.png$/ : /\/unlit.png$/);
}

for (const path of ['LL','LDL','LDD']) {
  for (const read of [false,true]) {
    test('story ' + path + ' journal=' + read, async ({page},info) => {
      const choose = name => page.getByRole('button',{name}).click();
      for (const mode of ['play','skip','reload']) {
        await page.goto(url);
        await choose('重新演练');
        if (read) await choose('翻看值夜簿');
        await check(page,'L',read);
        if (read && path==='LL' && mode==='play') await screenshot(page,info,'short-whistles',page.locator('main'));
        for (let i=1;i<path.length;i++) {
          const from = nodes.get(path.slice(0,i));
          const to = path.slice(0,i+1);
          await choose(from.choices.find(c=>c.key===path[i]).text);
          await expect(page.locator('#line')).toBeHidden();
          if (mode==='reload') {
            await page.reload();
            await expect(page.locator('#storage')).toContainText('已恢复');
          } else if (mode==='play') {
            await choose('看这一幕');
            await expect(page.locator('#beat')).toHaveText(nodes.get(to).beat);
            await choose('听阿禾说');
          } else await choose('跳过演出');
          await check(page,to,read);
        }
        await expect(page.locator('#options button')).toHaveCount(1);
        await choose('再走一条航线');
        await check(page,'L',false);
      }
    });
  }
}

test('reject obsolete saves and detached choice handlers',async ({page})=>{
  await page.goto(url);
  await page.evaluate(()=>sessionStorage.setItem('GameDevMind.harborStory',
    JSON.stringify({version:0,path:'LL',read:true})));
  await page.reload();
  await expect(page.locator('#storage')).toContainText('不兼容');
  await check(page,'L',false);
  const old = await page.getByRole('button',{name:'把油给塔'}).elementHandle();
  await page.getByRole('button',{name:'留油去东堤'}).click();
  await old.evaluate(el=>el.click());
  await page.getByRole('button',{name:'跳过演出'}).click();
  await check(page,'LD',false);
});

const clue=url.replace('index.html','clue.html');
test('move the clue before or after a choice without changing the voyage',async({page},info)=>{
  require(require('node:path').join(root,url,'../check_clue.cjs'))();
  await page.goto(clue);
  const at=id=>page.locator('#'+id);
  await expect(at('source')).toHaveText('Unity 留档 · LDL,1,play');
  await screenshot(page,info,'clue',page.locator('main'));
  await expect(at('speech')).toContainText('白鹭号');
  await at('book').press('ArrowRight');
  await expect(at('speech')).not.toContainText('白鹭号');
  await expect(at('coverage')).toContainText(/0 \/ 3.*2 \/ 2.*2 \/ 3/);
  await expect(at('try')).toBeHidden();
  await at('steps-1').click();
  await expect(at('speech')).toContainText('我想回头找她');
  await at('compare-2').click();
  await expect(at('speech')).toContainText('缺口外');
  await expect(at('coverage')).toContainText(/0 \/ 3.*0 \/ 2.*2 \/ 3/);
  await expect(at('source')).toContainText('无对应实测');
  await at('routes-LL').click();
  await expect(at('why')).toContainText('走不到');
  await expect(at('steps-2')).toBeHidden();
  await at('reset').click();
  await expect(at('book')).toHaveValue('0');
  await expect(at('steps-0')).toHaveAttribute('aria-pressed','true');
});

test('inspect every Unity terminal record and mode',async({page})=>{
  await page.goto(clue);
  const at=id=>page.locator('#'+id);
  for(const path of ['LL','LDL','LDD']){
    await at('routes-'+path).click();
    for(const read of [0,1]){
      await at(read?'locations-0':'locations-3').click();
      for(const mode of ['play','skip','reload']){
        await at('modes-'+mode).click();
        await expect(at('source')).toHaveText('Unity 留档 · '+[path,read,mode].join(','));
        await expect(at('ending')).toContainText(nodes.get(path)[read?'known':'line']);
        await expect(at('cue')).toContainText('实测有效通知 '+(mode==='play'?path.length-1:0)+' 次');
      }
    }
  }
});

test('rehearsal and reload preserve the original checkpoint',async({page})=>{
  await page.goto(url);
  await page.getByRole('button',{name:'把油给塔'}).click();
  await page.locator('#review').click();
  await page.locator('#routes-LDD').click();
  await page.locator('#locations-0').click();
  await page.locator('#steps-1').click();
  await page.locator('#try').click();
  await check(page,'LD',true);
  await page.getByRole('button',{name:'直航去值夜室'}).click();
  await page.reload();
  await check(page,'LDD',true);
  await page.locator('#original').click();
  await check(page,'LL',false);
  await page.locator('#review').click();
  await expect(page.locator('#source')).toContainText('LL,0,play');
});

test('changed dialogue prevents attribution to Unity',async({page})=>{
  await page.route('**/results.csv',async route=>{
    const response=await route.fetch();
    await route.fulfill({response,body:(await response.text()).replace('先空着','已经抵港')});
  });
  await page.goto(clue);
  await expect(page.locator('#source')).toContainText('仅作推演');
  await page.locator('#routes-LL').click();
  await expect(page.locator('#cue')).toContainText('预计');
});
