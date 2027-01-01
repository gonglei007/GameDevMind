// Ordered stops. A rejected attempt is visible but consumes neither fuel nor a leg.
const Beacon=(()=>{
  const names={dock:'码头',bay:'海湾',cape:'岬角'};
  const defaults=map=>({map,fuel:map==='dock'?3:5,reef:map==='dock'?0:4,goal:map==='dock'?3:5});
  function stops(p){
    const w={name:'西堤',cost:2,points:2},e={name:'东堤',cost:2,points:3};
    const r={name:'暗礁',cost:3,points:p.reef};
    return p.map==='dock'?[w,e]:p.map==='bay'?[w,r,e]:[r,w,e];
  }
  function replay(p,keys){
    const route=stops(p);
    let oil=p.fuel,bank=0,leg=0,status='sailing',attempt='';
    for(const key of keys){
      if(status!=='sailing') break;
      const stop=route[leg],price=key==='L'?stop.cost:1;
      attempt+=key;
      if(oil<price){status='refused';break;}
      oil-=price;
      if(key==='L') bank+=stop.points;
      leg++;
      if(leg===route.length) status='home';
      else if(!oil) status='sunk';
    }
    const score=status==='home'?bank:0;
    const reserve=route.length-leg;
    return {attempt,status,leg,oil,bank,score,pass:Number(score>=p.goal),reserve,
      free:oil-reserve,accepted:keys.slice(0,leg),next:route[leg]};
  }
  // Compute the cost of each complete plan independently of the step-by-step replay.
  function solve(p){
    const route=stops(p),budget=p.fuel-route.length;
    let plans=[{keys:'',extra:0,points:0}];
    for(const stop of route) plans=plans.flatMap(v=>[
      {...v,keys:v.keys+'D'},
      {keys:v.keys+'L',extra:v.extra+stop.cost-1,points:v.points+stop.points}
    ]);
    plans.sort((a,b)=>a.extra-b.extra||a.points-b.points);
    const home=plans.filter(v=>v.extra<=budget);
    const best=Math.max(...home.map(v=>v.points));
    const winners=home.filter(v=>v.points===best);
    const pass=home.filter(v=>v.points>=p.goal);
    return {budget,plans,home,best,winners,pass};
  }
  const config=p=>[p.map,p.fuel,p.reef,p.goal].join(',');
  const key=(p,keys)=>config(p)+','+keys;
  const row=(p,r)=>[key(p,r.attempt),r.status,r.leg,r.oil,r.bank,r.score,r.pass].join(',');
  function verify(csv){
    const lines=['map,fuel,reef,goal,keys,status,leg,oil,bank,score,pass'];
    const records=new Map();
    function visit(p,prefix){
      for(const action of 'DL'){
        const r=replay(p,prefix+action);
        lines.push(row(p,r));
        records.set(key(p,r.attempt),lines.at(-1));
        if(r.status==='sailing') visit(p,r.attempt);
      }
    }
    visit(defaults('dock'),'');
    for(const reef of [4,5,6]) visit({...defaults('bay'),reef},'');
    visit(defaults('cape'),'');
    if(records.size!==54||lines.join('\n')!==csv.trim().replaceAll('\r\n','\n'))
      throw Error('capture differs');
    return records;
  }
  return {names,defaults,stops,replay,solve,key,verify};
})();
if(typeof module!=='undefined') module.exports=Beacon;
