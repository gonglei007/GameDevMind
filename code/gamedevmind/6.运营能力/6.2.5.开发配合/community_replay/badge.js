'use strict';
const el = id => document.getElementById(id);
const say = (id,value) => { el(id).textContent = value; };
let mode = 'issue', scope = 'tickets', step = 0, proof = '正在核对回放…';

function range(id,suffix) {
  const value = Number(el(id).value);
  say(id+'Num',value+suffix);
  return value;
}
function pressed(key,value) {
  for (const button of document.querySelectorAll('[data-'+key+']')) {
    button.setAttribute('aria-pressed',button.dataset[key] === String(value));
  }
}
function compare(id,fixed,label) {
  say(id+'Proof', fixed ? proof+' · '+label : '调参推演 · 此组合没有对应的固定回放');
}
function routeView() {
  pressed('mode',mode);
  const shares = range('shares',' 次');
  el('links').innerHTML = Plates.contacts(Badge.routing(mode),shares);
  const reason = {
    contact:'5 张单。r1 换到网页追问 G7，两个客服可能重复处理。',
    role:'3 张单。r2 的 P9 混入 G7，结案时可能漏掉扣款争议。',
    issue:'4 张单。r1 的两次求助共用单 1，r2 的扣款单独转支付组。'
  };
  say('routeText',Badge.discussion(shares).posts+' 条帖，仍是 5 次私下联系。'+reason[mode]);
  compare('route',mode==='issue' && shares===5,'原帖与归单');
}
function clockView() {
  const now = range('minute',' 分钟'), limit = range('limit',' 分钟');
  pressed('minute',now);
  const state = Badge.clock(now,limit);
  el('timeline').innerHTML = Plates.clock(state,now);
  const t = state.rows[2];
  let note = '单 3 '+(t.waiting?'仍在等待':'已经答复')+'。'+t.end+' − 4 = '+(t.end-4)+' 分钟，'+
    (t.late?'超过':'未超过')+limit+' 分钟。';
  if (now>=10) note += '第 10 分钟转交，起点仍是 4。';
  if (t.late && t.waiting) note += '同一张单同时计入等待和超时。';
  if (now>=25) note = '三张 G7 已结，P9 仍未结。首答记录保留，超时数不会随结案清零。';
  if (now===30) note = '旧联系重投不增单。新异议让单 1 重开，须再次答复。等首答为 0，仍有 G7 和 P9 两张待办。';
  say('clockText',note);
  compare('clock',limit===10 && Badge.minutes.includes(now),'第 '+now+' 分钟队列');
}
function auditView() {
  pressed('scope',scope);
  pressed('step',step);
  const all = scope==='all', complete = !el('incomplete').checked;
  const rows = Badge.snapshot(step).filter(r => all || r.reported);
  el('ledger').innerHTML = Plates.matrix(rows,complete);
  const result = Badge.audit(rows,complete);
  const facts = [];
  if (!complete) facts.push('证据不足。先查截止点和采集缺口，不能把缺数当作零。');
  else {
    for (const [key,name] of [['missing','缺记录'],['silent','其中未报单'],['wrong','数量不符'],['unverified','显示待查']]) {
      if (result[key].length) facts.push(name+' '+result[key].join('、')+'。');
    }
    if (!facts.length) facts.push('当前范围逐人一致。');
    if (!all) facts.push('还有两人未报单，不能推断整批结果。');
    else facts.push(['先排除在途和其他发放去向。','先复测页面，避免重复补发。','交人工评审，保留复查入口。','少 5 枚和多 5 枚在合计里抵消。'][step]);
  }
  say('auditText',facts.join(''));
  const notice = Badge.bulletin(result);
  say('notice',all ? '公开示例　'+notice.activity+' · '+notice.stage : '局部视图不生成整批公告。');
  compare('audit',all && (complete || step===2), !complete?'缺数反例':step===3?'错额反例':'第 '+(step+1)+' 次核对');
}
function render() {
  const id = ['clock','audit'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'route';
  for (const a of document.querySelectorAll('nav a')) {
    if (a.hash==='#'+id) a.setAttribute('aria-current','step');
    else a.removeAttribute('aria-current');
  }
  for (const panel of document.querySelectorAll('section')) panel.hidden = panel.id!==id;
  ({route:routeView,clock:clockView,audit:auditView})[id]();
}

for (const minute of Badge.minutes) {
  const button = document.createElement('button');
  button.dataset.minute = minute;
  button.textContent = minute+'′';
  el('jumps').append(button);
}
document.addEventListener('click',e => {
  const d = e.target.dataset;
  if (d.mode) mode = d.mode;
  else if (d.minute) el('minute').value = d.minute;
  else if (d.scope) scope = d.scope;
  else if (d.step) step = Number(d.step);
  else if (e.target.id==='reset') {
    mode = 'issue'; scope = 'tickets'; step = 0;
    for (const slider of document.querySelectorAll('input[type=range]')) slider.value = slider.defaultValue;
    el('incomplete').checked = false;
  } else return;
  render();
});
window.addEventListener('hashchange',render);
document.addEventListener('input',render);
render();

// 字段、类型、顺序与固定样例逐项比对。对照缺失时保留可操作的推演。
fetch('badge-replay.json').then(r => {
  if (!r.ok) throw Error('replay unavailable');
  return r.json();
}).then(data => {
  proof = Badge.matches(data) ?
    'SQLite 回放一致' : '回放不一致，仅供推演';
}).catch(() => { proof = '回放未载入，仅供推演'; }).finally(render);
