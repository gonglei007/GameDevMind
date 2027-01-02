// This suite uses real GitHub rendering and media. No DOM/HTML/image response mocks.
const {test,expect}=require('@playwright/test');
const {execFileSync}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const {root,screenshot,stats}=require('../helpers.cjs');
const repository=process.env.GITHUB_REPOSITORY || 'gonglei007/GameDevMind';
const ref=process.env.README_REF || execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim();
if(!/^[\w.-]+\/[\w.-]+$/.test(repository) || !/^[a-f0-9]{40,64}$/.test(ref))throw new Error('Expected repository owner/name and an immutable commit SHA');
const committed=execFileSync('git',['show',`${ref}:README.md`],{cwd:root,encoding:'utf8'});
if(committed.replace(/\r\n/g,'\n')!==fs.readFileSync(path.join(root,'README.md'),'utf8').replace(/\r\n/g,'\n'))throw new Error('README.md differs from README_REF: the live GitHub test must match the checked-out README');
const repo=`https://github.com/${repository}`;
const exampleSummary='展开精选示例与案例';
const featureTitle='GGFramework · Unity 模块化游戏框架';
const summaries=['展开知识全景预览',exampleSummary,'贡献者与鸣谢'];
const exampleNames=['内存池','客户端网络生命周期','SLG 循环引用','MOBA 角色回弹复核','四叉树','帧同步 vs 状态同步','开放世界卡顿复核'];
const coverAlt='GGFramework · Unity 模块化游戏框架';
const projectUrl='https://github.com/gonglei007/GGFramework-Docs#readme';
const demoUrl='https://github.com/gonglei007/GGFramework-Demo#readme';
const imageAlts=['AI 游戏开发：人工决策、AI 执行与验证','基础能力','技术能力','研发能力','生产能力','管理能力','运营能力',
  '游戏开发技术图谱全景预览','Vika','顶游社','GameDevMind Logo',coverAlt];
const localLinks=[
  ['按遇到的问题查找','docs/按遇到的问题查找.md'],
  ['工程专题','docs/工程专题/README.md'],['技术决策','docs/工程专题/技术负责人决策指南.md'],
  ['阅读说明','mds/阅读说明.md'],['文档索引','INDEX.md'],['关键词索引','KEYWORDS.md'],
  ['代码示例','code/README.md'],['案例诊断','cases/README.md'],['AI 资料中心','docs/AI/README.md'],
  ['进入资料中心 →','docs/AI/README.md'],['实践导读','docs/工程实践/GGFramework.md'],
  ['验证记录','docs/工程实践/GGFrameworkUnity验证记录.md'],
  ['自动化回归与 CI 复现','docs/工程实践/GGFramework自动化回归与CI.md'],
  ['内存池','code/gamedevmind/1.基础能力/1.1.2.C++语言/memory_pool/'],
  ['客户端网络生命周期','code/gamedevmind/3.研发能力/3.1.4.客户端网络系统/client_network/'],
  ['SLG 循环引用','cases/memory-leak-slg.md'],['MOBA 角色回弹复核','cases/network-reconciliation.md'],
  ['四叉树','code/gamedevmind/1.基础能力/1.2.2.数据结构/quadtree/'],
  ['帧同步 vs 状态同步','code/gamedevmind/2.技术能力/2.2.1.网络与通信/network_sync/'],
  ['开放世界卡顿复核','cases/drawcall-optimization.md'],['贡献指南','CONTRIBUTING.md'],['更新记录','HISTORY.md'],
];
const seriesGuideTitle='从知识点到 Unity 工程：GGFramework 实践导读';
const commonNode={label:'客户端底层通用系统',path:'mds/3.研发能力/3.1.1.客户端底层通用系统.md'};
const updateNode={label:'产品热更新',path:'mds/6.运营能力/6.2.3.产品热更新.md'};
const practices=[
  {label:'Core 基础能力实践',file:'GGFrameworkCore基础能力实践.md',title:'GGFramework Core 基础能力实践：状态、订阅、复用与退出',
    section:'退出生命周期：标志、任务与实例分别处理',image:'ggframework-core',nodes:[commonNode]},
  {label:'资源管理实践',file:'GGFramework资源管理实践.md',title:'GGFramework 资源管理实践：加载来源与释放责任',
    section:'引用计数：缓存查询不等于取得所有权',image:'ggframework-resource',nodes:[commonNode,updateNode]},
  {label:'客户端网络实践',file:'GGFramework客户端网络实践.md',title:'GGFramework 客户端网络实践：异常反馈与重试',
    section:'两条实现路径',image:'ggframework-network',nodes:[{label:'客户端网络系统',path:'mds/3.研发能力/3.1.4.客户端网络系统.md'}]},
  {label:'UI 管理实践',file:'GGFrameworkUI管理实践.md',title:'GGFramework UI 管理实践：页面栈、窗口归属与生命周期',
    section:'NGUI、UGUI 与 Demo 的支持状态',image:'ggframework-ui',nodes:[{label:'UI系统',path:'mds/3.研发能力/3.1.6.UI系统.md'},commonNode]},
  {label:'用户与 SDK 接入实践',short:'用户与 SDK',file:'GGFramework用户与SDK接入实践.md',title:'GGFramework 用户与 SDK 接入实践：登录状态与支付验证边界',
    section:'支付回调与服务端验单',image:'ggframework-user-sdk',nodes:[{label:'用户与帐号系统',path:'mds/3.研发能力/3.3.5.用户与帐号系统.md'},
      {label:'支付与变现',path:'mds/6.运营能力/6.3.2.帐号与支付.md'}]},
  {label:'Lua 与热更新实践',file:'GGFrameworkLua与热更新实践.md',title:'GGFramework Lua 与热更新实践：脚本加载、互调与释放',
    section:'本地执行与生产热更新的边界',image:'ggframework-lua',nodes:[updateNode,commonNode]},
];
const homePractices=practices.map(p=>[p.short || p.label.replace(/实践$/,''),'docs/工程实践/'+p.file]);
async function assertExamples(article,open) {
  for(const name of exampleNames) {
    const link=article.getByRole('link',{name,exact:true,includeHidden:true});
    await expect(link).toHaveCount(1);
    if(open)await expect(link).toBeVisible();
    else await expect(link).toBeHidden();
  }
}
async function assertFeature(article) {
  await expect(article.getByRole('heading',{name:featureTitle,exact:true})).toBeVisible();
  await expect(article.getByRole('link',{name:coverAlt,exact:true})).toHaveAttribute('href',projectUrl);
  for(const name of ['实践导读','运行步骤','验证记录','自动化回归与 CI 复现',...homePractices.map(([name])=>name)]) {
    const link=article.getByRole('link',{name,exact:true});
    await expect(link).toHaveCount(1);await expect(link).toBeVisible();
  }
}
async function auditPromotion(page,testInfo,readmeRef) {
  const article=page.getByRole('article');
  const spotlight=article.locator('.markdown-alert-tip').filter({hasText:'GGFramework · Unity 实践'});
  const jump=spotlight.getByRole('link',{name:'查看六篇实践 →',exact:true});
  const topic=article.getByRole('heading',{name:featureTitle,exact:true});
  const cover=article.getByRole('img',{name:coverAlt,exact:true});
  const project=article.getByRole('link',{name:'项目总览 →',exact:true});
  const demoLabel='Demo 源码';
  const demo=article.getByRole('link',{name:demoLabel,exact:true});
  const start=article.getByRole('heading',{name:'从这里开始',exact:true});
  await expect(spotlight).toBeVisible();
  await expect(start).toBeVisible();
  expect((await spotlight.boundingBox()).y).toBeLessThan((await start.boundingBox()).y);
  await expect(project).toHaveAttribute('href',projectUrl);
  await expect(demo).toHaveAttribute('href',demoUrl);
  for(const name of ['运行 Demo','运行步骤']) {
    const href=await article.getByRole('link',{name,exact:true}).getAttribute('href');
    const target=new URL(href,repo);
    expect(target.origin).toBe('https://github.com');
    expect(decodeURIComponent(target.pathname)).toBe(`/${repository}/blob/${readmeRef}/docs/工程实践/GGFramework.md`);
    expect(decodeURIComponent(target.hash)).toBe('#运行一次完整体验');
  }

  for(const [width,height] of [[1440,1000],[390,844],[320,740]]) {
    await test.step(`GGFramework promotion at ${width}px`,async()=>{
      await page.setViewportSize({width,height});
      const title=article.getByRole('heading',{level:1});
      expect(await title.evaluate(el=>el.clientHeight < 1.5*parseFloat(getComputedStyle(el).lineHeight)),
        'README title fits on one line').toBe(true);
      const problemLink=article.getByRole('link',{name:'按遇到的问题查找',exact:true});
      expect(await problemLink.evaluate(el=>el.getClientRects().length)).toBe(1);
      const tasks=article.getByRole('link',{name:'新人入门',exact:true}).locator('xpath=ancestor::ul[1]');
      await expect(tasks.locator('li')).toHaveCount(6);
      expect(await tasks.locator('a').evaluateAll(links=>links.filter(a=>a.getClientRects().length>1).map(a=>a.textContent)),
        'Task links should not split across lines').toEqual([]);
      const ai=article.getByRole('img',{name:imageAlts[0],exact:true});
      expect((await ai.boundingBox()).width).toBeGreaterThanOrEqual(160);
      expect(await spotlight.evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true);
      await jump.click();
      await expect.poll(()=>decodeURIComponent(new URL(page.url()).hash)).toBe('#ggframework-工程实践');
      await expect(topic).toBeInViewport();

      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
      const coverBounds=await cover.boundingBox();
      expect(coverBounds.width).toBeGreaterThan(0);
      expect(coverBounds.x).toBeGreaterThanOrEqual(0);
      expect(coverBounds.x+coverBounds.width).toBeLessThanOrEqual(width+1);
      // Read both links in the same animation frame while the anchor scroll settles.
      const layout=await project.evaluate((link,label)=>{
        const demoLink=[...link.closest('p').querySelectorAll('a')].find(a=>a.textContent.trim()===label);
        if(!demoLink)throw new Error('Demo link is missing from the promotion links');
        return {
          projectLines:link.getClientRects().length,
          demoLines:demoLink.getClientRects().length,
          verticalGap:Math.abs(link.getBoundingClientRect().top-demoLink.getBoundingClientRect().top),
        };
      },demoLabel);
      expect(layout).toMatchObject({projectLines:1,demoLines:1});
      expect(layout.verticalGap,'Repository links should share a row').toBeLessThanOrEqual(2);
      if(width===320)await screenshot(page,testInfo,'ggframework-promotion-320');
    });
  }

  const topicPage=page.url();
  for(const [link,target,title] of [
    [cover,projectUrl,'GGFramework'],[project,projectUrl,'GGFramework'],[demo,demoUrl,'GGFramework-Demo'],
  ]) {
    await link.click();
    await expect(page).toHaveURL(target);
    const heading=page.getByRole('article').getByRole('heading',{name:title,exact:true,level:1});
    await expect(heading).toBeInViewport({timeout:45000});
    await page.goBack({waitUntil:'domcontentloaded'});
    await expect(page).toHaveURL(topicPage);
  }
  await page.setViewportSize({width:390,height:844});
}
async function committedPath(page,destination) {
  await expect.poll(()=>decodeURIComponent(new URL(page.url()).pathname)).toBe(`/${repository}/blob/${ref}/${destination}`);
}
async function practiceArticle(page,practice) {
  await committedPath(page,'docs/工程实践/'+practice.file);
  const article=page.getByRole('article');
  for(const name of [practice.title,practice.section,'适用条件','验证方法与证据边界']) {
    await expect(article.getByRole('heading',{name,exact:true})).toBeVisible({timeout:45000});
  }
  for(const [label,anchor] of [['适用环境','适用条件'],['源码基线','固定源码基线'],['证据分层','验证方法与证据边界']]) {
    const href=await article.getByRole('link',{name:label,exact:true}).first().getAttribute('href');
    const target=new URL(href,repo);
    expect(target.origin).toBe('https://github.com');
    expect(decodeURIComponent(target.pathname)).toBe(`/${repository}/blob/${ref}/docs/工程实践/GGFramework.md`);
    expect(decodeURIComponent(target.hash)).toBe('#'+anchor);
  }
  return article;
}
async function auditSeries(page,testInfo) {
  for(const practice of practices) {
    await committedPath(page,'docs/工程实践/GGFramework.md');
    const guide=page.getByRole('article');
    await expect(guide.getByRole('heading',{name:seriesGuideTitle,exact:true})).toBeVisible({timeout:45000});
    const entry=guide.getByRole('link',{name:practice.label,exact:true});
    await expect(entry).toHaveCount(1);
    await entry.click();
    const article=await practiceArticle(page,practice);
    for(const [width,height,suffix] of [[390,844,'mobile'],[1440,1000,'desktop']]) {
      await page.setViewportSize({width,height});
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
      await screenshot(page,testInfo,practice.image+'-'+suffix,article);
    }
    await page.setViewportSize({width:390,height:844});
    for(const node of practice.nodes) {
      await article.getByRole('link',{name:node.label,exact:true}).first().click();
      await committedPath(page,node.path);
      const knowledge=page.getByRole('article');
      await expect(knowledge.getByRole('heading',{name:node.label,exact:true})).toBeVisible({timeout:45000});
      const backlink=knowledge.getByRole('link',{name:'GGFramework '+practice.label,exact:true});
      await expect(backlink).toHaveCount(1);
      await backlink.click();
      await practiceArticle(page,practice);
    }
    // Check the common boundary anchor with a real click, then return via the footer.
    await article.getByRole('link',{name:'证据分层',exact:true}).first().click();
    await committedPath(page,'docs/工程实践/GGFramework.md');
    await expect(page.getByRole('article').getByRole('heading',{name:'验证方法与证据边界',exact:true})).toBeVisible({timeout:45000});
    await page.goBack();
    await practiceArticle(page,practice);
    await article.getByRole('link',{name:'GGFramework 实践导读',exact:true}).click();
  }
  await committedPath(page,'docs/工程实践/GGFramework.md');
  await expect(page.getByRole('article').getByRole('heading',{name:seriesGuideTitle,exact:true})).toBeVisible({timeout:45000});
}
async function audit(page,testInfo,url) {
  await page.goto(url,{waitUntil:'domcontentloaded'});
  const article=page.getByRole('article');
  await expect(article.getByRole('heading',{name:'游戏开发图谱',exact:true})).toBeVisible({timeout:45000});
  await expect(article.getByRole('link',{name:`${stats.documents} 篇文档`,exact:true})).toHaveAttribute('href',/INDEX\.md#.+$/);
  await expect(article).toContainText(`${stats.codeCollections} 类示例 · ${stats.cases} 个案例`);
  await expect(article).toContainText(`${stats.aiCases} 条 AI 协作记录`);
  await expect(article.getByRole('link',{name:'gonglei@gltop.com',exact:true})).toBeVisible();
  await assertFeature(article);
  await assertExamples(article,false);
  const headings=await article.getByRole('heading',{level:2}).allTextContents();
  expect(headings.indexOf(featureTitle)).toBeGreaterThan(headings.indexOf('六大核心能力域'));
  expect(headings.indexOf(featureTitle)).toBeLessThan(headings.indexOf('AI 研发与应用'));
  const ids=await article.locator('a[id]').evaluateAll(anchors=>anchors.map(a=>a.id));
  for(const id of ['游戏开发--技术图谱','ggframework把知识点放进真实工程','可立即使用的资源','精选代码示例','精选实战案例','ggframework-工程实践']) {
    expect(ids.some(value=>value===id || value==='user-content-'+id),id+' compatibility anchor').toBe(true);
  }
  await expect(article.locator('details')).toHaveCount(3);
  for(const summary of summaries) {
    const control=article.locator('summary').filter({hasText:summary});
    const detail=control.locator('..');
    await expect(detail).toHaveJSProperty('open',false);
    await control.click();await expect(detail).toHaveJSProperty('open',true);
    if(summary===exampleSummary)await assertExamples(article,true);
    await control.click();await expect(detail).toHaveJSProperty('open',false);
    await control.click();await expect(detail).toHaveJSProperty('open',true);
  }
  await expect(article.locator('img')).toHaveCount(imageAlts.length+1);
  await expect(article.getByRole('link',{name:'gonglei@gltop.com',exact:true}))
    .toHaveAttribute('href','mailto:gonglei@gltop.com');
  for(const alt of imageAlts) {
    const img=article.getByRole('img',{name:alt,exact:true});
    await img.scrollIntoViewIfNeeded();
    await expect.poll(()=>img.evaluate(i=>i.complete && i.naturalWidth>0),{timeout:45000,message:`Missing README image: ${alt}`}).toBe(true);
    await expect(img).toBeVisible();
  }
  for(const [name,destination] of [...localLinks,...homePractices]) {
    const href=await article.getByRole('link',{name,exact:true}).getAttribute('href');
    const target=new URL(href,repo);
    expect(target.origin,name).toBe('https://github.com');
    expect(target.pathname.startsWith('/'+repository+'/'),name).toBe(true);
    expect(decodeURIComponent(target.pathname).replace(/\/$/,''),name)
      .toMatch(new RegExp('/'+destination.replace(/\/$/,'').replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'$'));
  }
  for(let i=0;i<6;i++) {
    const name=imageAlts[i+1];
    const link=article.getByRole('link',{name:`${i+1}. ${name}`,exact:true});
    expect(decodeURIComponent(new URL(await link.getAttribute('href'),repo).pathname)).toContain(`/mds/${i+1}.${name}/${i+1}.${name}.md`);
  }
  await expect(article.getByRole('link',{name:'进入交互实验室 →',exact:true})).toHaveAttribute('href','https://gonglei007.github.io/GameDevMind/nav/labs.html');
  await expect(article.getByRole('link',{name:'交互式导航',exact:true})).toHaveAttribute('href','https://gonglei007.github.io/GameDevMind/nav/');
  await expect(article.getByRole('link',{name:'交互式知识全景',exact:true})).toHaveAttribute('href','https://gonglei007.github.io/GameDevMind/nav/panorama.html');
  for(const name of ['新人入门','研发实战','上线运营']) {
    const href=await article.getByRole('link',{name,exact:true}).getAttribute('href');
    expect(decodeURIComponent(new URL(href,repo).pathname)).toContain('/mds/topics/推荐阅读路径.md');
    expect(new URL(href,repo).hash).not.toBe('');
  }
  const exampleControl=article.locator('summary').filter({hasText:exampleSummary});
  await exampleControl.click();await assertExamples(article,false);
  await screenshot(page,testInfo,'readme-desktop',article);
  await page.setViewportSize({width:390,height:844});
  await assertFeature(article);
  await exampleControl.click();await assertExamples(article,true);
  await exampleControl.click();await assertExamples(article,false);
  for(const alt of imageAlts) {
    const img=article.getByRole('img',{name:alt,exact:true});
    const geometry=await img.evaluate(i=>{const r=i.getBoundingClientRect();return {w:r.width,h:r.height,nw:i.naturalWidth,nh:i.naturalHeight};});
    expect(geometry.w).toBeGreaterThan(0);expect(geometry.h).toBeGreaterThan(0);
    expect(Math.abs(geometry.w/geometry.h/(geometry.nw/geometry.nh)-1),alt+' aspect ratio').toBeLessThan(0.03);
  }
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  await screenshot(page,testInfo,'readme-mobile',article);
  const badge=await article.getByRole('img',{name:'GitHub Stars',exact:true}).evaluate(i=>({
    src:i.getAttribute('data-canonical-src')||i.src,href:i.closest('a')?.href,loaded:i.complete && i.naturalWidth>0,
  }));
  expect(badge.src).toBe(`https://img.shields.io/github/stars/${repository}.svg`);
  expect(badge.href).toBe(repo+'/stargazers');
  await testInfo.attach('external-badges',{body:JSON.stringify([badge],null,2),contentType:'application/json'});
  await auditPromotion(page,testInfo,url===repo?'main':ref);
}

test('commit README: images, disclosures, important entry points and mobile geometry',async({page},testInfo)=>{
  test.setTimeout(180000);
  await audit(page,testInfo,`${repo}/blob/${ref}/README.md`);
  const article=page.getByRole('article');
  await article.locator('a').filter({has:page.getByRole('img',{name:imageAlts[0],exact:true})}).click();
  await expect(page).toHaveURL(/\/docs\/AI\/README\.md$/);
  await expect(page.getByRole('article').getByRole('heading',{name:'AI 研发与应用',exact:true})).toBeVisible({timeout:45000});
  await page.goBack();
  await page.getByRole('article').getByRole('link',{name:'新人入门',exact:true}).click();
  await expect.poll(()=>decodeURIComponent(new URL(page.url()).pathname)).toContain('/mds/topics/推荐阅读路径.md');
  await expect(page.getByRole('article').getByRole('heading',{name:/路径 A/})).toBeVisible({timeout:45000});
  await page.goBack();
  await article.getByRole('link',{name:'运行步骤',exact:true}).click();
  await committedPath(page,'docs/工程实践/GGFramework.md');
  await expect(article.getByRole('heading',{name:'运行一次完整体验',exact:true})).toBeInViewport({timeout:45000});
  await page.goBack();
  await article.getByRole('link',{name:'实践导读',exact:true}).click();
  await expect(page.getByRole('article').getByRole('heading',{name:'从知识点到 Unity 工程：GGFramework 实践导读',exact:true})).toBeVisible({timeout:45000});
  await auditSeries(page,testInfo);
  await page.getByRole('article').getByRole('link',{name:'返回首页',exact:true}).click();
  await committedPath(page,'README.md');
  await expect(page.getByRole('article').getByRole('heading',{name:featureTitle,exact:true})).toBeInViewport({timeout:45000});
  // Old article footers still target this alias; verify the real GitHub anchor jump.
  await page.goto(`${repo}/blob/${ref}/README.md#${encodeURIComponent('可立即使用的资源')}`,{waitUntil:'domcontentloaded'});
  await expect(page.getByRole('article').getByRole('heading',{name:featureTitle,exact:true})).toBeInViewport({timeout:45000});
});

test('engineering routes link the decision guide, UI exercise and versioned Demo at 320px',async({page})=>{
  test.setTimeout(120000);
  await page.setViewportSize({width:320,height:740});
  await page.goto(repo+'/blob/'+ref+'/README.md',{waitUntil:'domcontentloaded'});
  const article=page.getByRole('article');
  const link=name=>article.getByRole('link',{name,exact:true});
  async function follow(name,destination,heading) {
    await link(name).click({timeout:30000});
    await committedPath(page,destination);
    await expect(article.getByRole('heading',{name:heading,exact:true})).toBeVisible({timeout:30000});
    await expect.poll(()=>article.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
  }
  await follow('工程专题','docs/工程专题/README.md','按工程任务阅读');
  for(const title of ['客户端框架','可靠热更新','登录与支付','性能排查','上线准备','技术负责人决策指南']) {
    const target=new URL(await link(title).getAttribute('href'),repo);
    expect(decodeURIComponent(target.pathname)).toBe('/'+repository+'/blob/'+ref+'/docs/工程专题/'+title+'.md');
  }
  await follow('客户端框架','docs/工程专题/客户端框架.md','客户端框架');
  const ui='mds/3.研发能力/3.1.6.UI系统.md';
  await follow('UI系统',ui,'背包切页与迟到结果');
  await follow('GGFramework 实操与边界','docs/工程实践/GGFramework工程验证.md','页面与窗口');
  await expect(article.getByRole('heading',{name:'页面与窗口',exact:true})).toBeInViewport({timeout:20000});
  await follow('返回UI系统',ui,'延伸实践');
  await expect(article.getByRole('heading',{name:'延伸实践',exact:true})).toBeInViewport({timeout:20000});
});

// A PR's candidate README is rendered above; the public homepage represents main.
// Do not mistake an old main homepage for validation of a pull request's content.
if(!process.env.CI || process.env.GITHUB_EVENT_NAME==='push') {
  test('public repository homepage has the same required presentation',async({page},testInfo)=>{
    test.setTimeout(180000);await audit(page,testInfo,repo);
  });
}

test('the problem index reaches a case and returns to the same symptom',async({page})=>{
  test.setTimeout(100000);
  const title='按遇到的问题查找', guide='docs/'+title+'.md', issue='支付成功但没有到账';
  const article=page.getByRole('article');
  const link=name=>article.getByRole('link',{name,exact:true});
  const heading=article.getByRole('heading',{name:issue,exact:true});
  await page.goto(repo+'/blob/'+ref+'/README.md',{waitUntil:'domcontentloaded'});
  await link(title).click({timeout:30000});
  await committedPath(page,guide);
  await expect(heading).toBeVisible({timeout:30000});
  await expect(link('返回问题索引')).toHaveCount(20);
  for(const section of ['性能与资源','界面与联机','服务端与数据','交易与运营','版本与交付']){
    await expect(article.getByText(section,{exact:true})).toBeVisible();
  }
  for(const width of [1440,390,320]){
    await page.setViewportSize({width,height:740});
    await expect.poll(()=>article.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
  }
  const last='线上修好的问题下个版本又出现';
  await link(last).click();
  await expect(article.getByRole('heading',{name:last,exact:true})).toBeInViewport();
  await article.getByRole('heading',{name:last,exact:true})
    .locator('xpath=following::a[normalize-space(.)="返回问题索引"][1]').click();
  await expect(article.getByRole('heading',{name:'问题索引',exact:true})).toBeInViewport();
  await link(issue).click();
  await expect(heading).toBeInViewport();
  await link('掉单与重复发货').click();
  await committedPath(page,'cases/payment-duplicate-delivery.md');
  await link(issue).click({timeout:30000});
  await committedPath(page,guide);
  await expect.poll(()=>decodeURIComponent(new URL(page.url()).hash)).toBe('#'+issue);
  await expect(heading).toBeInViewport({timeout:20000});
});

// Measure real GitHub layout. Keep article-specific height and table width advisory.
test('article contents navigate on desktop and narrow screens', async ({page}, testInfo) => {
  test.setTimeout(180000);
  const paths = [
    '2.技术能力/2.1.3.UI.md',
    '2.技术能力/2.1.4.声音.md',
    '3.研发能力/3.3.1.摄像机控制.md',
    '2.技术能力/2.1.2.物理.md',
    '2.技术能力/2.1.7.平台开发.md',
    '3.研发能力/3.2.2.网游网络同步.md',
    '3.研发能力/3.1.1.客户端底层通用系统.md',
    '2.技术能力/2.1.1.图形与渲染.md',
    '2.技术能力/2.1.5.动画与特效.md',
    '3.研发能力/3.1.5.渲染与特效.md',
    '3.研发能力/3.1.2.客户端3D场景开发.md',
    '3.研发能力/3.1.3.客户端优化.md',
  ];
  const rows = [];
  // Navigating back and resizing the same GitHub document can restore its
  // scroll position after the next anchor click. Load each article at its
  // target viewport, without an outstanding navigation or responsive reflow.
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({width, height:844});
    for (const file of paths) {
      const url = repo + '/blob/' + ref + '/mds/' + file;
      await page.goto(url, {waitUntil:'load'});
      const article = page.locator('article.markdown-body').first();
      const toc = article.getByRole('heading', {name:'目录', exact:true});
      await expect(toc, file).toBeVisible({timeout:20000});
      const links = toc.locator('xpath=following::ul[1]');
      const first = file.endsWith('2.1.4.声音.md')
        ? links.getByRole('link', {name:'右声道减半就能断定船走远了吗', exact:true})
        : links.locator('a[href^="#"]').first();
      await expect(first, file).toBeVisible();
      const id = decodeURIComponent((await first.getAttribute('href')).slice(1));
      await expect(async () => {
        await toc.scrollIntoViewIfNeeded({timeout:2500});
        await expect(toc, file).toBeInViewport({timeout:2000});
      }).toPass({timeout:12000});
      const sizes = await article.evaluate(async node => {
        await document.fonts.ready;
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const tables = [...node.querySelectorAll('table')];
        return {
          tables:tables.length,
          overflow:tables.filter(t => t.scrollWidth > t.clientWidth + 2).length,
          tallest:Math.round(Math.max(0, ...tables.map(t => t.getBoundingClientRect().height))),
          pageWidth:document.documentElement.scrollWidth,
        };
      });
      rows.push({file, width, ...sizes});
      expect(sizes.pageWidth, file + ' at ' + width).toBeLessThanOrEqual(width + 2);
      // GitHub can finish restoring the document scroll after the TOC appears.
      // Stabilize the link before clicking, without moving the target heading.
      await expect(async () => {
        await first.evaluate(link => link.scrollIntoView({block:'center',behavior:'instant'}));
        await first.click({trial:true,timeout:2500});
        const stable = await first.evaluate(async link => {
          const top = link.getBoundingClientRect().top;
          const start = performance.now();
          while (performance.now() - start < 350) {
            await new Promise(requestAnimationFrame);
            if (!link.isConnected || Math.abs(link.getBoundingClientRect().top - top) > 1) return false;
          }
          return true;
        });
        expect(stable).toBe(true);
      }).toPass({timeout:10000});
      await first.click();
      await expect.poll(() => decodeURIComponent(new URL(page.url()).hash.slice(1))).toBe(id);
      await expect.poll(() => article.evaluate((node, anchor) => {
        const target = document.getElementById('user-content-' + anchor) || document.getElementById(anchor);
        if (!target || !node.contains(target)) return false;
        const box = (target.closest('.markdown-heading') || target).getBoundingClientRect();
        return box.bottom >= 0 && box.top < innerHeight;
      }, id), {message:file + ' #' + id + ' at ' + width}).toBe(true);
      await page.goBack({waitUntil:'domcontentloaded'});
      await expect.poll(() => new URL(page.url()).hash).toBe('');
      await expect(toc).toBeVisible();
    }
  }
  await testInfo.attach('article-layout.json', {body:JSON.stringify(rows, null, 2), contentType:'application/json'});
  if (process.env.GITHUB_STEP_SUMMARY) {
    fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, [
      '### 正文阅读抽查', '', '| 正文 | 视口 px | 表格 | 需横滑 | 最高表格 px |', '|---|---:|---:|---:|---:|',
      ...rows.map(r => ['|', r.file.split('/').pop(), '|', r.width, '|', r.tables, '|', r.overflow, '|', r.tallest, '|'].join(' ')),
      '',
    ].join('\n'));
  }
});
