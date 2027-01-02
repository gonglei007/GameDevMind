'use strict';
const el=id=>document.getElementById(id);
const say=(id,message)=>{el(id).textContent=message;};
const fixed=Cohort.checkpoints();
let scope='all', proof='正在核对回放…';

function people() {
  const onlySeen=scope==='seen';
  el('dots').innerHTML=Plots.roster(onlySeen);
  say('peopleText',onlySeen?
    'B 只剩 6/6。B7 也回来了，却因缺少展示记录被删掉。这个 100% 只描述留下的六人。':
    'A 有 4/10，B 有 7/10。分组发生在展示之前。要衡量分配新版的结果，保留没留下展示记录的人。');
  say('peopleProof',proof+' · 名册与展示子集');
}
function range(id,suffix) {
  const n=Number(el(id).value);
  say(id+'Text',n+suffix);
  el(id).setAttribute('aria-valuetext',n+suffix);
  return n;
}
function time() {
  const hour=range('hour',' 小时'), row=Cohort.timeline(hour);
  el('axis').innerHTML=Plots.timeline(hour);
  const login=hour<50?'B10 的登录发生在第 48 小时，等它入库也不算次日。':
    'B10 虽已入库，发生时已过次日窗口。';
  say('timeText',hour<=51?login+' B7 要等截点超过 51 才计入。':
    row.net===row.gross?'B7 已计入。第 53 小时收到的退款仍未计入，先别用 1.80 元决定扩量。':
    'B1 两笔订单共 18 元，扣除 9 元退款。B 的回访仍高，人均扣退款后却比 A 少 0.30 元。');
  say('timeProof',proof+' · 按全部入组帐号计算');
}
function mix() {
  const weight=range('weight','%'), extra=el('extra').checked;
  el("edge").hidden=!extra;
  const {diff}=Cohort.mix(weight,extra);
  el('lines').innerHTML=Plots.mix(weight,extra);
  const lead=diff>0?'B':'A';
  say('mixText',lead+' 高 '+Cohort.percent(Math.abs(diff))+' 个百分点。'+(extra?
    'B 的广告来源从 0/2 变成 1/2。用方向键比较 66% 和 67%，看谁领先。':
    '原始两组各用自己的占比，B 高 30 个百分点。换成共同占比，A 在整段都更高。'));
  say('mixProof',extra?'假设推演 · 原名册没有 B9 次日回访':
    fixed.mix.some(r=>r[0]===weight)?proof+' · 共同权重':'调参推演 · 此权重没有固定读数');
}
function render() {
  const hash=location.hash.slice(1);
  const id=['time','mix'].includes(hash)?hash:'people';
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash==='#'+id) link.setAttribute('aria-current','step');
    else link.removeAttribute('aria-current');
  }
  for (const panel of document.querySelectorAll('section')) panel.hidden=panel.id!==id;
  for (const [key,value] of Object.entries({count:scope,hour:el('hour').value,weight:el('weight').value})) {
    for (const btn of document.querySelectorAll('[data-'+key+']')) btn.setAttribute('aria-pressed',btn.dataset[key]===value);
  }
  ({people,time,mix})[id]();
}
document.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if (!button) return;
  if (button.id==='reset') {
    scope='all';
    el('extra').checked=false;
    for (const input of document.querySelectorAll('input[type=range]')) input.value=input.defaultValue;
  } else if (button.dataset.count) scope=button.dataset.count;
  else if (button.dataset.hour) el('hour').value=button.dataset.hour;
  else if (button.dataset.weight) el('weight').value=button.dataset.weight;
  render();
});
window.addEventListener('hashchange',render);
document.addEventListener('input',render);
render();
fetch('cohort-replay.json').then(r=>{
  if (!r.ok) throw Error('missing replay');
  return r.json();
}).then(data=>{
  proof=Cohort.matches(data)?'Python 回放一致':'回放不一致，仅供推演';
}).catch(()=>{proof='回放未载入，仅供推演';}).finally(render);
