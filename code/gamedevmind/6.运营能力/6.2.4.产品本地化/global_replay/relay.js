'use strict';
const el=id=>document.getElementById(id);
const say=(id,value)=>{ el(id).textContent=value; };
const defaults={lang:'ja',market:'DE',home:'EU',season:'autumn'};
let settings={...defaults}, proof='正在核对回放…';

function shop() {
  const {market,lang,home}=settings;
  const item=Relay.quote(market,lang);
  el('profile').innerHTML=Charts.shop(market,lang,home);
  const change=market==='JP'?'换到日本商店，要重新查询商品。':'德国商店仍返回欧元报价。';
  const access=home==='EU'?'r1 按柏林日历，还剩 8 小时。':'r2 按东京日历，刚好到结束点。';
  say('shopText',item.text+' 对应 '+item.sku+'。'+change+access);
  say('shopProof',proof+' · 报价与两地时段分别核对，角色切换为示意');
}

function clock() {
  const day=Relay[settings.season], tick=Number(el('tick').value);
  const show=el('compare').checked;
  const {start,end,local,open}=Relay.windowAt(day,'EU',tick);
  const jp=Relay.windowAt(day,'JP',tick);
  const instant=Relay.iso(day,tick).slice(5).replace('T',' ')+' UTC';
  say('instant',instant);
  el('tick').setAttribute('aria-valuetext',instant);
  el('axis').innerHTML=Charts.clock(day,tick,show);
  let tip;
  if (tick===1 || tick===3) {
    tip=day===Relay.autumn ?
      '柏林第'+(tick===1?'一':'二')+'个 02:30。切换 00:30 和 01:30，偏移不同，活动日相同。r1 两次请求只领一次。' :
      '柏林现在是 '+local.slice(11,16)+'。切换 00:30 和 01:30，当地时钟从 01:30 跳到 03:30。';
  } else if (tick<start) {
    tip=jp.open?'东京已开放，柏林还要等 '+(start-tick)/2+' 小时。':'两地都没开始。把游标向右移动到前日 15:00。';
  } else if (tick<jp.end) {
    tip='两地都在活动日内。东京还有 '+(jp.end-tick)/2+' 小时，柏林还有 '+(end-tick)/2+' 小时。';
  } else {
    tip=open?'东京已结束，柏林还剩 '+end/2+' − '+tick/2+' = '+(end-tick)/2+' 小时。':'两地都已结束，截止时刻不计入本期。';
  }
  if (show && (tick>=start && tick<start+48)!==open)
    tip+=open?'固定 24 小时会提前关掉入口。':'固定 24 小时会让入口多开一小时。';
  else if (show && tick===30) tip+='试试 22:30，再换季节。';
  say('clockText',tip);
  say('clockProof',proof+' · 两地当地时间与开放状态。固定 24 小时为推演');
}

function sale() {
  const i=Number(el('step').value);
  const stage=(i+1)+' / 5　'+Relay.steps[i];
  say('stage',stage);
  el('step').setAttribute('aria-valuetext',stage);
  el('prev').disabled=i===0;
  el('next').disabled=i===4;
  el('ledger').innerHTML=Charts.sale(i);
  say('saleText',[
    '原单 o1 已受理。查单仍在等待，先保留记录，发货为零。',
    '德国暂停新购。尝试创建 o2 被拒，数据库仍只有原单。首胜活动有独立的日历。',
    'tx1 确认支付，渠道、市场、商品、币种和金额匹配原单。给欧洲区 r1 登记 100 枚。',
    '同一交易 tx1 再次到达。返回原结果，付费发货仍只有一行。',
    '同一订单又出现 tx2。保留第一次发货，拒绝自动处理，交给人工核对两笔交易。'
  ][i]);
  say('saleProof',proof+' · SQLite 订单、发货行数与金币合计');
}

function render() {
  const id=['clock','sale'].includes(location.hash.slice(1))?location.hash.slice(1):'shop';
  for (const a of document.querySelectorAll('nav a')) {
    if (a.hash==='#'+id) a.setAttribute('aria-current','step');
    else a.removeAttribute('aria-current');
  }
  for (const panel of document.querySelectorAll('section')) panel.hidden=panel.id!==id;
  for (const [key,value] of Object.entries({...settings,tick:el('tick').value})) {
    for (const button of document.querySelectorAll('[data-'+key+']'))
      button.setAttribute('aria-pressed',button.dataset[key]===value);
  }
  ({shop,clock,sale})[id]();
}
document.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if (!button) return;
  if (button.id==='reset') {
    settings={...defaults};
    for (const slider of document.querySelectorAll('input[type=range]')) slider.value=slider.defaultValue;
    el('compare').checked=true;
  } else if (button.id==='prev') el('step').stepDown();
  else if (button.id==='next') el('step').stepUp();
  else if (button.dataset.tick) el('tick').value=button.dataset.tick;
  else Object.assign(settings,button.dataset);
  render();
});
window.addEventListener('hashchange',render);
document.addEventListener('input',render);
render();
fetch('relay-replay.json').then(r=>{
  if (!r.ok) throw Error('missing replay');
  return r.json();
}).then(data=>{
  proof=Relay.matches(data)?'Python 回放一致':'回放不一致，仅供推演';
}).catch(()=>{proof='回放未载入，仅供推演';}).finally(render);
