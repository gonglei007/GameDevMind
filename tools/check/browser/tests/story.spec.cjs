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
