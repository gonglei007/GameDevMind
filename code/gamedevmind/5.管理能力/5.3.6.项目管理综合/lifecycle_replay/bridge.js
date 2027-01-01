const el=id=>document.getElementById(id);
const all=selector=>document.querySelectorAll(selector);
const pages=['start','trial','scope','launch','ops','save','close'];
const questions=['首轮验证要押上整个月吗？','八对全过桥就能做八关吗？','第三关挤得进首发吗？',
  '同一个包，为什么只能开一个区？','总量够，每周就够吗？','能打开旧档就能回退吗？','游戏关了，哪笔旧单还没交完？'];
const legends=['黄色是这次先投入的工作日。灰色是尚未承诺的时间。','八对全部计入。只有独立过桥并主动换位再开才算，事先约定至少四对。',
  '虚线是人日预算，超出的格子标红。每关必须完整交付。','按构建和区服查证据。旧版本的通过记录不能直接沿用。',
  '每周先验收再发布。实线含期初库存和历次验收，虚线是截至当周的承诺。红底表示当周少发，晚到的关卡不补记上周。','每一步都看位置和承重两列。','左边是旧单的最新凭据，右边是档案。两边行数相同，还要看每一行。'];
const plans={base:[1,1,1,1],early:[2,1,1,1],late:[0,0,1,4]};
let p=Life.fresh(),stage,seen,failed=false;
const ranges=['days','budget','cost','stock','rate'];
const toggles=['upgrade','isolated','keep','dispute'];

function advice(r){
  switch(stage){
    case 1:return ['剩 '+r+' 天尚未承诺','先看哪位搭档在做决定。剩余时间还要给复测和联网验证留位置。'];
    case 2:return [r.slice_trial?'可试做一关':'先查合作是否成立',
      r.replayed+' 对换位再开。'+(r.slice_trial?'这只支持一次制作试验，不能据此签下八关。':'看另一方只等指令的录像片段，再决定改什么。')];
    case 3:return ['最多交付 '+r.levels+' 关',r.levels===0?'第一关也放不下，共用投入暂不启动。':
      '交付后余 '+r.days_left+' 人日。'+(r.levels<3?'要做三关还缺 '+(r.requested_days-p.budget)+' 人日。':'再看同一名测试人员是否排得开。')];
    case 4:return !p.isolated?['两区都暂缓','先验证分区控制。即使升级记录齐全，也不能单独放开甲区。']:
      p.upgrade?['两区都可提审','此处仅核对五类检查与隔离条件。']:['只提交甲区','乙区保留旧服务，补当前包的升级记录。'];
    case 5:{
      const first=r.find(w=>w.short),miss=r.reduce((sum,w)=>sum+w.short,0);
      const need=Life.needed(p.weeks,p.rate);
      return [first?'第 '+first.week+' 周首次少发':'四次都能按期发足',
        '四周共缺 '+miss+' 关，期末余 '+r.at(-1).stock+' 关。'+(first?
        '不改验收节奏，期初要再备 '+(need-p.stock)+' 关。':'四周以外还要另算。')];
    }
    case 6:return r?['样例往返通过','仍要测试真实旧客户端、字段含义和玩法收益。']:
      ['暂停新格式写入','旧版保存时删掉了承重。先隔离试验房，保护已经写入的进度。'];
    case 7:return {hold:['暂缓签收','先处理争议，再按最新凭据复核。'],pending:['仍有旧单待办','O2 已受理，停购并不会把它清掉。'],
      mismatch:['关服时的文件已过时','V2 重投识别为重复。重新导出后再逐笔复读。'],
      review:['可提交人工复核','还要保留外部查询和责任人。此处不会自动签收。']}[r.check];
  }
}
function mark(attr,value){
  for(const b of all('[data-'+attr+']')) b.setAttribute('aria-pressed',String(b.dataset[attr]===String(value)));
}
function render(){
  const args=Life.inputs(stage,p),r=Life.calculate(stage,args);
  el('picture').innerHTML=BridgeArt.render(stage,p);
  el('question').textContent='0'+stage+'　'+questions[stage-1];
  el('legend').textContent=legends[stage-1];
  all('nav a').forEach((a,i)=>a.setAttribute('aria-current',stage===i+1?'step':'false'));
  all('section').forEach((s,i)=>s.hidden=i+1!==stage);
  el('prev').disabled=stage===1;
  el('next').disabled=stage===7;
  for(const id of ranges){
    el(id).value=p[id];
    document.querySelector('output[for='+id+']').textContent=p[id]+(id==='days'?' 天':['budget','cost'].includes(id)?' 人日':' 关');
  }
  for(const id of toggles) el(id).checked=p[id];
  mark('pairs',p.pairs);
  mark('step',p.step);
  mark('plan',Object.keys(plans).find(k=>plans[k].every((v,i)=>v===p.weeks[i])));
  all('#teams button').forEach((b,i)=>{
    b.lastChild.textContent={R:'换位再开',F:'只过桥',X:'未过桥'}[p.pairs[i]];
  });
  p.weeks.forEach((n,i)=>{
    el('week'+i).textContent=n+' 关';
    el('add'+i).disabled=n===4;
    el('sub'+i).disabled=n===0;
  });
  el('weekly').textContent='期初及四周验收共 '+(p.stock+p.weeks.reduce((a,b)=>a+b,0))+' 关，四周承诺 '+4*p.rate+' 关。';
  const [title,why]=advice(r);
  el('verdict').textContent=title;
  el('why').textContent=why;
  el('proof').textContent=stage===1?'工期假设 · 算术推演':failed?'Python 对照缺失或不符 · 仅作推演':
    !seen?'正在核对回放':seen.has(Life.key(stage,args))?'本组与 Python 样例回放一致':'自选条件 · 无对应留档';
}
function change(){
  stage=Math.max(1,pages.indexOf(location.hash.slice(1))+1);
  render();
}
Life.names.forEach((name,i)=>{
  const link=document.createElement('a');
  link.href='#'+pages[i];
  link.textContent=(i+1)+' '+name;
  document.querySelector('nav').append(link);
});
for(let i=0;i<8;i++){
  const b=document.createElement('button');
  b.innerHTML='<span>第 '+(i+1)+' 对</span>只过桥';
  b.onclick=()=>{
    const state={F:'R',R:'X',X:'F'}[p.pairs[i]];
    p.pairs=p.pairs.slice(0,i)+state+p.pairs.slice(i+1);
    render();
  };
  el('teams').append(b);
}
for(let i=0;i<4;i++){
  const div=document.createElement('div');
  const week='第 '+(i+1)+' 周';
  div.innerHTML='<span>'+week+'</span><strong id="week'+i+'"></strong>';
  for(const [type,sign,verb] of [['sub','−','减少'],['add','+','增加']]){
    const button=document.createElement('button');
    button.id=type+i;
    button.textContent=sign;
    button.setAttribute('aria-label',week+verb+'一关验收');
    button.onclick=()=>{p.weeks[i]+=type==='sub'?-1:1;render();};
    div.append(button);
  }
  el('weeks').append(div);
}
for(const id of ranges) el(id).oninput=()=>{p[id]=+el(id).value;render();};
for(const id of toggles) el(id).onchange=()=>{p[id]=el(id).checked;render();};
for(const b of all('[data-pairs]')) b.onclick=()=>{p.pairs=b.dataset.pairs;render();};
for(const b of all('[data-plan]')) b.onclick=()=>{p.weeks=[...plans[b.dataset.plan]];render();};
for(const b of all('[data-step]')) b.onclick=()=>{p.step=+b.dataset.step;render();};
function move(to){
  location.hash=pages[to-1];
  document.querySelectorAll('nav a')[to-1].focus();
  document.querySelector('nav').scrollIntoView();
}
el('prev').onclick=()=>move(stage-1);
el('next').onclick=()=>move(stage+1);
el('reset').onclick=()=>{p=Life.fresh();render();};
window.addEventListener('hashchange',change);
change();
(async()=>{
  try{
    const res=await fetch('bridge-replay.json');
    if(!res.ok) throw Error('missing');
    seen=Life.verify(await res.json());
  }catch{failed=true;}
  render();
})();
