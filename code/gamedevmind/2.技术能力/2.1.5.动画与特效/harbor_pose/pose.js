const $=id=>document.getElementById(id);
const modes=['blend','ik','slow','short','cancel'];
const rows=Object.fromEntries(modes.map(k=>[k,[]]));
const labels={idle:'待机',reach:'伸手',turn:'转动',return:'收手',abort:'打断收手'};
const hints=[
  '两个端点都对齐。拖到第 30 帧，看看腕点走的弧线和把手相差多远。',
  '先混合，再按握点重新求肩肘角。试切到短臂，检查同一目标是否仍可达。',
  '只在第 15、20、25…帧求解，其间保持旧姿势。比较第 34 和 35 帧。',
  '臂长合计 480 mm。第 30 帧的握点离肩 560 mm，伸直也不够。',
  '第 30 帧撤销，绞盘停在上一位置。角色从上次姿势收手，不再发出终点标记。'
];
const buttons=[...document.querySelectorAll('nav button')];
let mode=0, frame=30, timer=0;
function distance(p){return Math.hypot(p.wx-p.tx,p.wy-p.ty)*1000;}
function xy(x,y){return [270+x*445,157-y*445];}
function dot(id,[x,y]){
  $(id).setAttribute('cx',x);
  $(id).setAttribute('cy',y);
}
function show(f){
  frame=Math.max(0,Math.min(60,f));
  const turning=frame>=15&&frame<=45&&modes[mode]!=='cancel';
  $('experiment').href=turning?'reach.html?mode='+modes[mode]+'&f='+frame:'reach.html';
  $('experiment').textContent=turning?'在这一帧调整臂长和站位 →':'回到握点实验初始状态 →';
  const series=rows[modes[mode]], p=series[frame];
  const e=xy(p.ex,p.ey), w=xy(p.wx,p.wy), t=xy(p.tx,p.ty);
  dot('elbow',e);dot('wrist',w);dot('target',t);
  const path='M270,157L'+e+' '+w;
  for(const id of ['edge','sleeve','bones']) $(id).setAttribute('d',path);
  $('glove').setAttribute('d','M'+w.map((v,i)=>v*.78+e[i]*.22)+'L'+w);
  $('gap').setAttribute('d','M'+w+'L'+t);
  $('wheel').setAttribute('transform','rotate('+Math.atan2(p.tx-.455,p.ty)*180/Math.PI+')');
  $('state').textContent=labels[p.state]+' · '+(p.solve?'本帧求解':p.state==='turn'&&mode===2?'保持上次姿势':'未求解')+(p.end?' · 终点标记':'');
  $('mm').textContent=distance(p).toFixed(2);
  const grip=series.filter(x=>x.state==='turn');
  $('note').textContent='转动段 '+grip.length+' 帧 · 求解 '+grip.filter(x=>x.solve).length+' 次 · 终点 '+series.filter(x=>x.end).length+' 次';
  $('hint').textContent=hints[mode];
  $('middle').textContent=mode===4?'30 打断':'30 中点';
  $('end').textContent=mode===4?'45 待机':'45 终点';
  $('frame').textContent='第 '+frame+' 帧 / 60';
  $('scrub').value=frame;
  $('scrub').setAttribute('aria-valuetext',$('frame').textContent+' '+labels[p.state]);
  buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===mode));
}
function stop(){cancelAnimationFrame(timer);timer=0;$('play').textContent='播放';}
function move(f){stop();show(f);}
function play(){
  if(timer){stop();return;}
  if(frame===60)show(0);
  const start=performance.now(), from=frame;
  $('play').textContent='暂停';
  function tick(now){
    const next=from+Math.floor(Math.max(0,now-start)*.03);
    if(frame!==next)show(next);
    if(frame===60)stop();else timer=requestAnimationFrame(tick);
  }
  timer=requestAnimationFrame(tick);
}
async function init(){
  const res=await fetch('poses.csv');
  if(!res.ok)throw Error('poses.csv');
  const [head,...data]=(await res.text()).trim().split(/\r?\n/);
  if(head!=='mode,frame,state,solve,end,tx,ty,fx,fy,ex,ey,wx,wy,vx,vy')throw Error('columns');
  const keys=head.split(',').slice(3);
  for(const line of data){
    const [id,i,state,...values]=line.split(',');
    if(!modes.includes(id)||i!==String(rows[id].length)||!Object.hasOwn(labels,state)||
       values.length!==keys.length||values.some(x=>!x.trim()||!Number.isFinite(+x)))throw Error('row');
    rows[id].push({state,...Object.fromEntries(keys.map((k,j)=>[k,+values[j]]))});
  }
  if(modes.some(k=>rows[k].length!==61||!rows[k].some(p=>p.state==='turn')))throw Error('incomplete');
  buttons.forEach((b,i)=>b.onclick=()=>{mode=i;move(frame);});
  $('scrub').oninput=e=>move(+e.target.value);
  $('prev').onclick=()=>move(frame-1);
  $('next').onclick=()=>move(frame+1);
  $('reset').onclick=()=>{mode=0;move(30);};
  $('play').onclick=play;
  $('worst').onclick=()=>{
    const series=rows[modes[mode]];
    const grip=series.filter(x=>x.state==='turn');
    move(series.indexOf(grip.reduce((a,b)=>distance(a)>=distance(b)?a:b)));
  };
  const query=new URLSearchParams(location.search);
  if(modes.includes(query.get('mode'))) mode=modes.indexOf(query.get('mode'));
  const n=query.get('f');
  if(n && Number.isInteger(+n) && +n>=0 && +n<=60) frame=+n;
  show(frame);
  $('lab').hidden=false;
  $('status').hidden=true;
}
init().catch(()=>{
  $('status').textContent='动作记录缺失或不完整。请通过 HTTP 打开并检查 poses.csv。';
  document.querySelectorAll('button').forEach(b=>b.disabled=true);
});
