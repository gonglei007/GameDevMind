// 限于这两个样本日。所有时间用相对当日 UTC 零点的半小时格表示。
const Relay = (() => {
  const autumn = '2026-10-25', spring = '2026-03-29';
  const releases = [
    {market:'DE',channel:'store-a',build:'42',package:'de-3',recipient:'desk-eu',sku:'pass.de',currency:'EUR',minor:499,sales:true},
    {market:'JP',channel:'store-b',build:'42',package:'ja-2',recipient:'desk-jp',sku:'pass.jp',currency:'JPY',minor:800,sales:true}
  ];
  const texts = {de:'100 Münzen',ja:'コイン100枚',en:'100 coins'};
  function quote(market,locale) {
    const {sku,currency,minor} = releases.find(r=>r.market===market);
    return {text:texts[locale],sku,currency,minor};
  }
  function iso(day,tick) {
    return new Date(Date.parse(day+'T00:00:00Z') + tick*1800000).toISOString().slice(0,16);
  }
  // 柏林在两个样本日均于 UTC 01:00 切换偏移，方向相反。
  function offset(day,home,tick) {
    if (home==='JP') return 9;
    if (day===autumn) return tick<2 ? 2 : 1;
    return tick<2 ? 1 : 2;
  }
  function windowAt(day,home,tick) {
    const start = -2*offset(day,home,-20);
    const end = 48-2*offset(day,home,48);
    const shift = offset(day,home,tick);
    const local = iso(day,tick+shift*2)+'+0'+shift+':00';
    return {start,end,local,open:start<=tick && tick<end, hours:(end-start)/2};
  }
  function calendar(day,home) {
    const {start,end,hours} = windowAt(day,home,0);
    const utc = t=>iso(day,t)+':00+00:00';
    return {start:utc(start),end:utc(end),hours};
  }
  function samples(day,home) {
    return Array.from({length:69},(_,i)=>{
      const {local,open} = windowAt(day,home,i-20);
      return local+' '+Number(open);
    });
  }
  const steps = ['等待确认','停售试单','原单确认','重复通知','交易冲突'];
  function order(stop) {
    const events = ['pending','pause','tx1','tx1','tx2'];
    let txn = null, outcome;
    const grants = [];
    for (const event of events.slice(0,stop+1)) {
      if (event==='pending') outcome='wait';
      else if (event==='pause') outcome='offer unavailable';
      else if (txn) outcome=txn===event?'repeat':'review second transaction';
      else {
        txn=event;
        grants.push(['o1','r1','EU',100]);
        outcome='granted';
      }
    }
    return {grants, snapshot:[outcome,1,grants.length,grants.reduce((s,g)=>s+g[3],0)]};
  }
  function replay() {
    const report = {releases,receipt:{order:'o1',txn:'tx1',channel:'store-a',market:'DE',sku:'pass.de',
      currency:'EUR',minor:499,state:'paid'},quotes:{},samples:{},
      windows:{EU:calendar(autumn,'EU'),JP:calendar(autumn,'JP')},berlin_spring:calendar(spring,'EU')};
    for (const {market} of releases) {
      report.quotes[market]={};
      for (const locale of Object.keys(texts)) report.quotes[market][locale]=quote(market,locale);
    }
    for (const day of [autumn,spring]) report.samples[day]={EU:samples(day,'EU'),JP:samples(day,'JP')};
    report.de_in_japanese=quote('DE','ja');
    report.jp=quote('JP','ja');
    report.steps=steps.map((_,i)=>order(i).snapshot);
    [report.pending,report.new_order,report.paid,report.retry]=report.steps.map(r=>r[0]);
    report.grants=order(4).grants;
    const claims = new Set();
    report.berlin_local=[1,3].map((tick,i)=>{
      const {local,open} = windowAt(autumn,'EU',tick);
      const key='r1/win42/'+local.slice(0,10);
      report[i?'second':'first']=!open?'closed':claims.has(key)?'repeat':'claimed';
      if (open) claims.add(key);
      return local.replace('+',':00+');
    });
    report.claims=claims.size;
    return report;
  }
  function matches(data, model=replay()) {
    if (data===model) return true;
    if (!data || !model || typeof data!=='object' || typeof model!=='object') return false;
    const keys=Object.keys(model);
    return Array.isArray(data)===Array.isArray(model) && keys.length===Object.keys(data).length &&
      keys.every(k=>Object.hasOwn(data,k) && matches(data[k],model[k]));
  }
  return {autumn,spring,quote,iso,windowAt,order,steps,replay,matches};
})();
if (typeof module!=='undefined') module.exports=Relay;
