const el=id=>document.getElementById(id);
const all=s=>document.querySelectorAll(s);
const actions={D:'直航',L:'点灯'};
const statuses={sailing:'航行中',home:'抵港',sunk:'搁浅',refused:'拒绝扣费'};
let params,keys,rows,failed=false;

function evidence(r){
  const line=rows?.get(Beacon.key(params,r.attempt));
  el('origin').textContent=failed?'留档核对失败 · 仅作推演':!rows?'正在核对留档':
    !r.attempt?'走一步再对照':line?'Unity 留档一致 · '+Beacon.names[params.map]+' '+r.attempt:'当前参数无对应实测 · 仅作推演';
  el('record').textContent='';
  if(line){
    const [,,,,,status,leg,oil,bank,score,pass]=line.split(',');
    el('record').textContent=statuses[status]+' · 已走 '+leg+' 段 · 余油 '+oil+' · 暂存 '+bank+
      ' · 结算 '+score+(pass==='1'?' · 达标':'');
  }
}

function render(){
  const p=params,r=Beacon.replay(p,keys),route=Beacon.stops(p),v=Beacon.solve(p);
  const closed=r.status==='home'||r.status==='sunk';
  const next=r.next;
  for(const b of all('[data-map]')) b.setAttribute('aria-pressed',String(p.map===b.dataset.map));
  el('route').innerHTML=BudgetArt.map(p,keys);
  const moves=[...r.accepted].map((k,i)=>route[i].name+actions[k]);
  if(r.status==='refused') moves.push(next.name+'点灯被拒');
  el('trail').textContent=r.attempt?r.attempt+' · '+moves.join(' → ')+(r.attempt!==keys?'（后续未执行）':''):'尚未出发';
  el('where').textContent=closed?(r.status==='sunk'?'搁浅':r.pass?'抵港达标':'抵港未达标')+' · 结算 '+r.score+' 分':
    '第 '+(r.leg+1)+' 段 · '+next.name+' · 余 '+r.oil+' 格';
  let message;
  if(r.status==='home') message=(r.oil?'剩油不加分。':'最后一格用在抵港这一步。')+
    (r.pass?'已达到 '+p.goal+' 分的目标。':'还差 '+(p.goal-r.score)+' 分。');
  else if(r.status==='sunk') message='还差 '+r.reserve+' 段。暂存的 '+r.bank+' 分没能带回港。';
  else if(r.status==='refused') message='点灯需 '+next.cost+' 格，拒绝扣费。船还在原地，可以改选直航。';
  else message=r.free<0?'油还没用尽，但全程直航也无法返港。':
    '剩 '+r.reserve+' 段，至少留 '+r.reserve+' 格。点灯比直航多花 '+(next.cost-1)+' 格。';
  el('result').textContent=message;
  el('echo').textContent=(keys?'重放 '+keys:'从起点出发')+' · '+el('where').textContent+'。'+message;
  el('light').textContent=closed?'点灯':'点灯 · '+next.cost+' 格 / '+next.points+' 分';
  el('direct').disabled=el('light').disabled=closed;
  el('undo').disabled=!keys;
  el('preview').textContent='';
  if(!closed&&el('hint').checked){
    const left=r.oil-next.cost;
    el('preview').textContent=left<0?'付不起这段，不扣油。':'点灯后余 '+left+' 格，后续至少需 '+
      (r.reserve-1)+' 格。'+(left<r.reserve-1?'无法返港。':'可以返港。');
  }
  el('fuel').min=route.length;
  el('reef').disabled=p.map==='dock';
  for(const id of ['fuel','reef','goal']) el(id).value=p[id];
  el('tank').textContent=p.fuel+' 格';
  el('reward').textContent=p.map==='dock'?'本关没有暗礁':p.reef+' 分';
  el('target').textContent=p.goal+' 分';
  el('chart').innerHTML=BudgetArt.chart(p);
  el('summary').textContent='返港 '+v.home.length+' 条，达标 '+v.pass.length+' 条。最高 '+v.best+' 分，'+
    v.winners.map(t=>t.keys).join('、')+'。'+(v.pass.length?'':'目标不可达。');
  for(const b of all('[data-plan]')){
    b.hidden=b.dataset.plan.length!==route.length;
    b.setAttribute('aria-pressed',String(b.dataset.plan===keys));
  }
  evidence(r);
}
function step(key){
  const r=Beacon.replay(params,keys);
  if(r.status==='sailing'||r.status==='refused'){
    keys=r.accepted+key;
    render();
  }
}
for(const b of all('[data-map]')) b.onclick=()=>{
  const map=b.dataset.map;
  if(params.map===map) return;
  if(map==='dock'||params.map==='dock'){params=Beacon.defaults(map);keys='';}
  else params.map=map;
  render();
};
for(const id of ['fuel','reef','goal']) el(id).oninput=()=>{params[id]=+el(id).value;render();};
el('base').onclick=()=>{params=Beacon.defaults(params.map);render();};
el('hint').onchange=render;
el('direct').onclick=()=>step('D');
el('light').onclick=()=>step('L');
el('undo').onclick=()=>{keys=Beacon.replay(params,keys).attempt.slice(0,-1);render();};
el('again').onclick=()=>{keys='';render();};
for(const map of ['bay','dock']){
  for(const plan of Beacon.solve(Beacon.defaults(map)).plans){
    const b=document.createElement('button');
    b.dataset.plan=b.textContent=plan.keys;
    b.onclick=()=>{keys=plan.keys;render();};
    el('plans').append(b);
  }
}
function reset(){
  params=Beacon.defaults('bay');
  keys='';
  el('solutions').open=el('hint').checked=false;
  render();
}
el('reset').onclick=reset;
reset();
(async()=>{
  try{
    const result=await fetch('beacon.csv');
    if(!result.ok) throw Error('missing capture');
    rows=Beacon.verify(await result.text());
  }catch{failed=true;}
  evidence(Beacon.replay(params,keys));
})();
