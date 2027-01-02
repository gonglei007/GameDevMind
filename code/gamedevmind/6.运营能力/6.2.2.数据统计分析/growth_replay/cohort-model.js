// 固定二十人的教学名册。观察窗内的行为与入库时间分开。
const Cohort = (() => {
  const people=[];
  for (const arm of ['A','B']) {
    const [natural,seen,back]=arm==='A'?[2,8,4]:[8,6,7];
    for (let i=1;i<=10;i++) {
      people.push({id:arm+i,arm,source:i<=natural?'organic':'ad',seen:i<=seen,back:i<=back});
    }
  }
  function roster(onlySeen=false,extra=false) {
    return ['A','B'].map(arm=>{
      const rows=people.filter(p=>p.arm===arm).map(p=>({...p,
        included:!onlySeen || p.seen, back:p.back || (extra && p.id==='B9')}));
      const group=rows.filter(p=>p.included);
      const rate=list=>list.length ? list.filter(p=>p.back).length/list.length : null;
      return {arm,rows,n:group.length,back:group.filter(p=>p.back).length,rate:rate(group),
        organic:rate(group.filter(p=>p.source==='organic')),ad:rate(group.filter(p=>p.source==='ad'))};
    });
  }

  const arrivals=[
    {name:'B10 登录',at:48,received:49},
    {name:'B7 登录',at:25,received:51},
    {name:'B1 退款',at:40,received:53}
  ];
  function timeline(hour) {
    const events=arrivals.map(e=>({...e,receivedNow:e.received<hour,
      counted:e.at<48 && e.received<hour}));
    const back=6+events.slice(0,2).filter(e=>e.counted).length;
    const gross=1200+600, net=gross-(events[2].counted?900:0);
    return {hour,events,back,gross,net,payers:1};
  }

  function mix(weight,extra=false) {
    const arms=roster(false,extra).map(row=>({...row,
      adjusted:(row.organic*weight + row.ad*(100-weight))/100}));
    return {weight,extra,arms,diff:arms[1].adjusted-arms[0].adjusted};
  }
  function checkpoints() {
    const observed=roster(true);
    const table=Object.fromEntries(people.map(p=>[p.id,[p.source,p.seen,p.back]]));
    const slots=Array.from({length:25},(_,i)=>{
      const {hour,back,gross,net,payers}=timeline(48+i);
      return [hour,back,gross,net,payers];
    });
    return {people:table,visible:observed.map(a=>a.rate),timeline:slots,
      mix:[0,20,50,80,100].map(w=>[w,...mix(w).arms.map(a=>a.adjusted)])};
  }
  function matches(data,model=checkpoints()) {
    if (data===model) return true;
    if (!data || !model || typeof data!=='object' || typeof model!=='object') return false;
    const keys=Object.keys(model);
    return Array.isArray(data)===Array.isArray(model) && keys.length===Object.keys(data).length &&
      keys.every(k=>Object.hasOwn(data,k) && matches(data[k],model[k]));
  }
  const percent=n=>Number((100*n).toFixed(3));
  return {roster,timeline,mix,checkpoints,matches,percent};
})();
if (typeof module!=='undefined') module.exports=Cohort;
