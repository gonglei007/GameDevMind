'use strict';
const el=id=>document.getElementById(id);
const say=(id,value)=>{el(id).textContent=value;};
const records=Trial.checkpoints();
let proof='正在核对回放…', ad='B', n=500;

function evidence(id,fixed) {
  say(id+'Proof',fixed ? proof : '调参推演 · 此组合没有固定回放');
}
function range(id,suffix) {
  const value=Number(el(id).value);
  say(id+'Text',value+suffix);
  el(id).setAttribute('aria-valuetext',value+suffix);
  return value;
}
function funnel() {
  const rate=range('rate','%');
  const rows=Trial.funnel(rate);
  el('bars').innerHTML=Figures.funnel(rows);
  const diff=rows[0][3]-rows[1][3];
  const decision=diff===0?'两边各 25 次首胜，恰好打平。':(diff>0?'A':'B')+' 多 '+Math.abs(diff)+' 次首胜。';
  say('funnelText','A 有 400 × '+rate+'% = '+rows[0][2]+' 次首开，其中 '+rows[0][3]+' 人首胜。'+decision+
      (rate===0?'没有首胜，单次成本无定义。':''));
  evidence('funnel',Trial.same(rows,records.funnel));
}
function route() {
  const cutoff=range('cut',' 小时'), window=range('window',' 小时');
  const row=Trial.route(cutoff,window);
  el('axis').innerHTML=Figures.route(row);
  const reasons={
    A:'A 在窗内。B 的回传在第 55 小时收到，必须晚于 55 截数才会计入。',
    B:'B 的回传已计入。第 28 小时的点击离首开最近，i41 归 B。',
    unknown:'A 早于窗口起点，B 还没计入。98 元留在未归因，不能从全账抹掉。'
  };
  say('routeText',reasons[row.owner]+' 这里固定七日账单，只改归属。');
  evidence('route',records.routes.some(r=>Trial.same(r,row)));
}
function cost() {
  const row=Trial.cost(ad,range('spend',' 元'));
  el('bill').innerHTML=Figures.cost(row);
  const state=row.balance===0?'恰好打平':row.balance>0?'结余 '+row.balance+' 元':'亏损 '+(-row.balance)+' 元';
  say('costText','毛收款 ROAS '+Trial.pct(row.gross_roas)+'。扣完各项费用与投入，'+state+'，试投 ROI '+Trial.pct(row.roi)+'。只算旧账的承受范围。');
  evidence('cost',records.costs.some(r=>Trial.same(r,row)));
}
function lift() {
  const row=Trial.trial(n,range('value',' 元')*n/500);
  el('baseline').innerHTML=Figures.lift(row);
  const gap=row.lift-720;
  const state=gap===0?'刚好覆盖投入':gap>0?'超过投入 '+gap+' 元':'离打平还差 '+(-gap)+' 元';
  say('liftText','1,080 − '+row.baseline+' = '+row.lift+' 元。'+state+'。只改变组人数时，总贡献同比例变化，人均值不变。');
  evidence('lift',records.trials.some(r=>Trial.same(r,row)));
}
function render() {
  const hash=location.hash.slice(1);
  const id=['route','cost','lift'].includes(hash)?hash:'funnel';
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash==='#'+id) link.setAttribute('aria-current','step');
    else link.removeAttribute('aria-current');
  }
  for (const panel of document.querySelectorAll('section')) panel.hidden=panel.id!==id;
  for (const [key,v] of Object.entries({ad,n,cut:el('cut').value,rate:el('rate').value})) {
    for (const btn of document.querySelectorAll('[data-'+key+']')) btn.setAttribute('aria-pressed',btn.dataset[key]===String(v));
  }
  ({funnel,route,cost,lift})[id]();
}
document.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if (!button) return;
  const {dataset:d,id}=button;
  if (id==='reset') {
    ad='B'; n=500;
    for (const slider of document.querySelectorAll('input[type=range]')) slider.value=slider.defaultValue;
  } else if (d.ad) ad=d.ad;
  else if (d.n) n=Number(d.n);
  else if (d.rate) el('rate').value=d.rate;
  else if (d.cut) el('cut').value=d.cut;
  else if (id==='zero') {
    const row=Trial.cost(ad,600);
    el('spend').value=row.contribution-row.production;
  } else if (id==='original') el('spend').value=600;
  else if (id==='base' || id==='even') el('value').value=id==='even'?180:225;
  render();
});
document.addEventListener('input',render);
window.addEventListener('hashchange',render);
render();
fetch('bid-replay.json').then(r=>{
  if (!r.ok) throw Error('missing replay');
  return r.json();
}).then(data=>{
  proof=Trial.same(data,records)?'Python 回放一致':'回放不一致，仅供推演';
}).catch(()=>{proof='回放未载入，仅供推演';}).finally(render);
