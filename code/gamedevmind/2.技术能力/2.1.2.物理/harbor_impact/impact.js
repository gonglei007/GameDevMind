const $=id=>document.getElementById(id);
const groups=[
  {discrete:'离散 · 20 ms',continuous:'连续 · 20 ms',substeps:'离散 · 2 ms × 10'},
  {slide:'沿墙滑动 · e = 0',bounce:'回弹 · e = 0.5'},
  {light:'冲量 8 N·s · 2 kg',heavy:'冲量 8 N·s · 4 kg',push:'推力 20 N · 20 ms',fine:'推力 20 N · 10 ms'},
  {controller:'胶囊 · 斜向移动'}
];
const notes={
  discrete:['穿过薄墙','球心一步从 0 到 2 米，起终点都在墙外。独立扫掠在 0.8 米处已找到接触。'],
  continuous:['停在墙前','球心距墙一个半径。相同初速度和时长，只将刚体改成连续检测。'],
  substeps:['分步查看','拖到第 4、5 步。球心都在 0.8 米，比较两步的法向速度。'],
  slide:['保留切向速度','从接触处斜撞，入射速度 (4, 3) m/s。无摩擦时只消去朝墙的分量。'],
  bounce:['沿法线弹回','沿墙的分量仍为 3 m/s。朝墙的 4 m/s 改为反向的 2 m/s。'],
  light:['一次冲量','从静止出发，只施加一次冲量。质量翻倍会怎样？'],
  heavy:['同样冲量，更慢','冲量除以质量给出速度变化。这里没有把冲量再乘一次步长。'],
  push:['先更新速度再移动','质量 2 kg，每步施加 20 N。到 200 ms，对照连续解 0.2 米。'],
  fine:['缩短步长','总时间仍是 200 ms。末速度相同，位置误差从 2 厘米减为 1 厘米。'],
  controller:['被挡住仍能沿墙走','一次请求位移 (2, 1) 米，控制器报告侧撞。实际位移保留了沿墙的 1 米。']
};
const params=[
  ['速度',10,150,5,100,'m/s',v=>'20 ms 内自由移动 '+fmt(v*.02)+' 米，直行到首次接触需 '+fmt(800/v)+' ms。'],
  ['恢复系数',0,1,.1,.5,'',e=>'理想无摩擦，碰后速度 ('+fmt(-4*e)+', 3) m/s。'],
  ['质量',1,8,1,2,'kg',m=>$('trial').value==='push'||$('trial').value==='fine'
    ? '20 N 推 0.2 秒，末速度 '+fmt(4/m)+' m/s。'
    : '8 N·s 冲量，速度增加 '+fmt(8/m)+' m/s。'],
  ['胶囊半径',.1,.5,.05,.2,'m',r=>'忽略皮肤宽度和容差，中心最远到 x = '+fmt(1-r)+' 米。']
];
const buttons=[...document.querySelectorAll('[data-group]')];
let records, group=0;
function fmt(n){return String(Math.round(n*1000)/1000);}
function estimate(){
  const [name,,,,,unit,calc]=params[group], value=Number($('param').value);
  $('paramTitle').textContent=name+'　'+value+' '+unit;
  $('answer').textContent=calc(value);
}
function paint(){
  const id=$('trial').value, rows=records[id], k=Number($('seek').value), r=rows[k-1];
  $('headline').textContent=notes[id][0];
  $('why').textContent=notes[id][1];
  $('reading').textContent='位置 ('+fmt(r.x)+', '+fmt(r.z)+') m'+(r.side===1?' · 侧撞':' · 速度 ('+fmt(r.vx)+', '+fmt(r.vz)+') m/s');
  $('step').textContent=r.side===1?'一次移动':k+'/'+rows.length+' · '+r.ms+' ms';
  $('prev').disabled=k===1;
  $('next').disabled=k===rows.length;
  $('seek').disabled=rows.length===1;
  const circles=[];
  function mark(x,z,radius,fill,stroke,dash='none'){
    circles.push('<circle cx="'+(60+x*180)+'" cy="'+(218-z*180)+'" r="'+radius+
      '" fill="'+fill+'" stroke="'+stroke+'" stroke-width="2" stroke-dasharray="'+dash+'"/>');
  }
  mark(r.x,r.z,36,'#47c6b2','#befdf4');
  mark(group===1 ? .8 : 0,0,36,'none','#ffffff','6 5');
  for(const point of rows.slice(0,k-1)) mark(point.x,point.z,3,'#ffe2a7','none');
  mark(r.x,r.z,5,'#11394a','white');
  $('plot').innerHTML=circles.join('');
  $('desc').textContent=notes[id][0]+'，'+$('reading').textContent;
}
function pick(){
  const rows=records[$('trial').value];
  $('seek').max=rows.length;
  $('seek').value=rows.length;
  paint();
  estimate();
}
function choose(i){
  if (!records) return;
  group=i;
  buttons.forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
  $('trial').replaceChildren(...Object.entries(groups[i]).map(([id,title])=>new Option(title,id)));
  const [,min,max,step,value]=params[i];
  Object.assign($('param'),{min,max,step,value});
  pick();
}
function load(csv){
  const records={};
  for(const line of csv.trim().split(/\r?\n/).slice(1)){
    const [id,...values]=line.split(',');
    const [step,ms,x,z,vx,vz,side,sweep]=values.map(Number);
    if(values.length!==8 || !values.every(v=>v.trim()!=='' && Number.isFinite(Number(v)))) throw Error('Invalid sample');
    const rows=records[id] ??= [];
    if(step!==rows.length+1) throw Error('Missing sample');
    rows.push({ms,x,z,vx,vz,side,sweep});
  }
  const counts={substeps:10,push:10,fine:20};
  for(const id of Object.keys(notes)){
    if(records[id]?.length!==(counts[id]||1)) throw Error('Incomplete trial');
  }
  return records;
}
async function start(){
  const response=await fetch('results.csv');
  if(!response.ok) throw Error('Missing measurements');
  records=load(await response.text());
  buttons.forEach((b,i)=>b.onclick=()=>choose(i));
  $('trial').disabled=false;
  $('trial').onchange=pick;
  $('seek').oninput=paint;
  $('param').oninput=estimate;
  $('prev').onclick=()=>{$('seek').stepDown();paint();};
  $('next').onclick=()=>{$('seek').stepUp();paint();};
  $('reset').onclick=()=>choose(0);
  const query=new URLSearchParams(location.search);
  const id=query.get('trial');
  const index=groups.findIndex(g=>Object.hasOwn(g,id));
  choose(index<0?0:index);
  if(index>=0){
    $('trial').value=id;
    pick();
    const step=Number(query.get('step'));
    if(Number.isInteger(step) && step>0 && step<=records[id].length){
      $('seek').value=step;
      paint();
    }
  }
}
start().catch(error=>{
  console.error(error);
  $('headline').textContent='未能读取实测记录，请通过 HTTP 打开并检查 results.csv。';
  document.querySelectorAll('button,input,select').forEach(el=>el.disabled=true);
});
