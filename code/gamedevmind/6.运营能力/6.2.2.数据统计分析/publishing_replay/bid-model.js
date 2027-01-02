// 仅针对这批教学输入。归因实验中，其余可匹配点击均在首开前 2 小时发生。
const Trial = (() => {
  function funnel(rate) {
    const opens=4*rate, wins=opens/4;
    return [[10000,400,opens,wins,wins ? 600/wins : null],[10000,200,50,25,24]];
  }
  const clicks=[{ad:'A',at:22,received:23},{ad:'B',at:28,received:55}];
  function route(cutoff,window) {
    const valid=clicks.filter(c=>c.at>=30-window && c.at<30 && c.received<cutoff);
    const owner=valid.sort((a,b)=>b.at-a.at)[0]?.ad ?? 'unknown';
    // 先从两组账单剥离 i41，再且仅再放回一个分组。
    const opens=[40,49,1], balances=[-360,-38], value=120-20-2;
    const i=['A','B','unknown'].indexOf(owner);
    opens[i]++;
    if (i<2) balances[i]+=value;
    return {cutoff,window,owner,opens,balances,other:i===2?value:0};
  }
  function cost(ad,spend) {
    const [gross,refund,fee,service]=ad==='A'?[720,120,120,120]:[1080,120,120,60];
    const contribution=gross-refund-fee-service, production=120;
    const investment=spend+production, balance=contribution-investment;
    return {ad,spend,production,gross,refund,fee,service,contribution,investment,balance,
      roi:balance/investment,gross_roas:gross/spend};
  }
  function trial(n,value) {
    const baseline=value*1000/n, lift=1080-baseline;
    return {n,value,baseline,lift,incremental_roi:(lift-720)/720};
  }
  function checkpoints() {
    return {
      funnel:funnel(10),
      routes:[[48,24],[55,24],[56,24],[72,24],[55,8],[55,7],[56,2]].map(args=>route(...args)),
      costs:[cost('A',600),cost('A',240),cost('B',600),cost('B',660)],
      trials:[trial(500,225),trial(1000,450),trial(500,180),trial(1000,360)]
    };
  }
  function same(a,b) {
    if (a===b) return true;
    if (!a || !b || typeof a!=='object' || typeof b!=='object') return false;
    const keys=Object.keys(b);
    return Array.isArray(a)===Array.isArray(b) && keys.length===Object.keys(a).length &&
      keys.every(k=>Object.hasOwn(a,k) && same(a[k],b[k]));
  }
  const pct=n=>Number((n*100).toFixed(2))+'%';
  return {funnel,clicks,route,cost,trial,checkpoints,same,pct};
})();
if (typeof module!=='undefined') module.exports=Trial;
