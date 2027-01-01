'use strict';
const {initial,sweep,rebound,fmt} = Pier;
const $ = id => document.getElementById(id);
const controls = [
  ['parts','等分段数',1,10,1,1,' 段'],
  ['wall','墙的左边',450,1400,10,1000,' m'],
  ['speed','球速',0,120,5,1,' m/s'],
  ['duration','本步时长',5,25,1,1,' ms'],
  ['radius','球半径',50,300,10,1000,' m'],
  ['width','墙厚',50,300,10,1000,' m'],
  ['e','恢复系数 e',0,1,.05,1,''],
  ['tangent','沿墙速度',1,4,.5,1,' m/s']
];
const params = {...initial,e:.5,tangent:3};
function render() {
  for (const [id,,,,,unit,suffix] of controls) {
    $(id).value = params[id];
    const display = fmt(params[id]/unit)+suffix;
    $(id+'Value').textContent = display;
    $(id).setAttribute('aria-valuetext',display);
  }
  const p = params, result = sweep(p);
  const {entry,exit,end,left,right,first,guaranteed} = result;
  for (const b of document.querySelectorAll('[data-n]'))
    b.setAttribute('aria-pressed',Number(b.dataset.n)===p.parts);
  const ms = p.duration*Number($('time').value);
  $('time').setAttribute('aria-valuetext',fmt(ms)+' ms');
  $('jump').disabled = entry === null;
  $('plot').innerHTML = PierArt.plan(p,ms);
  const unit = PierArt.scale(p);
  $('drag').style.left = (55+unit*(p.wall+p.width/2))/4.2+'%';
  $('drag').style.width = unit*p.width/4.2+'%';
  const period = entry === null ? '本步未接触。' :
    '接触从 '+fmt(entry)+' ms 开始，'+(exit===null?'到本步结束仍有接触。':fmt(exit)+' ms 到达另一侧边界。');
  const sampled = first ? '第 '+first.k+' 个子段末采到，时刻 '+fmt(first.ms)+' ms。' :
    entry === null ? '采样也没有命中。' : '所有采样点都漏掉了接触。';
  $('report').textContent = period+sampled;
  $('plot').setAttribute('aria-label',period+sampled+' 当前球心 x = '+fmt(p.speed*ms/1000)+' m。');
  $('bound').textContent = '采样间距 '+fmt(end/p.parts/1000)+' m，接触区宽 '+fmt((right-left)/1000)+' m。'+
    (guaranteed?'间距不超过区宽，完整穿过时至少采到一次。':'间距更大，能否采到取决于墙的位置。');
  const b = rebound(p.e,p.tangent);
  $('arrows').innerHTML = PierArt.arrows(p.e,p.tangent);
  $('post').textContent = '碰后速度 ('+fmt(b.vx)+', '+b.vz+') m/s。再走 20 ms，球心到 ('+
    fmt(b.x)+', '+fmt(b.z)+') m。';
  $('arrows').setAttribute('aria-label','入射速度 (4, '+b.vz+') m/s。'+$('post').textContent);
  $('energy').textContent = 'x 方向冲量 '+fmt(b.impulse)+' N·s，动能由 '+fmt(b.before)+' J 变为 '+fmt(b.after)+' J。';
}
for (const [id,title,min,max,step] of controls) {
  const group = id in initial ? $('sliders') : $('bounce');
  const label = document.createElement('label');
  label.htmlFor=id;
  label.innerHTML=title+'<span id="'+id+'Value"></span>';
  const input = document.createElement('input');
  Object.assign(input,{type:'range',id,min,max,step});
  input.oninput=()=>{params[id]=Number(input.value);render();};
  group.append(label,input);
}
for (const b of document.querySelectorAll('[data-n]'))
  b.onclick=()=>{params.parts=Number(b.dataset.n);render();};
$('time').oninput=render;
$('jump').onclick=()=>{ $('time').value=sweep(params).entry/params.duration;render(); };
$('reset').onclick=()=>{
  Object.assign(params,initial,{e:.5,tangent:3});
  $('time').value='.4';
  render();
};
let drag;
const wall=$('drag');
// Suppress touch compatibility clicks on the handle only, including after a drag.
wall.addEventListener('touchstart',event=>event.preventDefault(),{passive:false});
wall.onpointerdown=event=>{
  if (drag || event.button!==0) return;
  wall.setPointerCapture(event.pointerId);
  drag={id:event.pointerId,x:event.clientX,wall:params.wall,
    unit:$('scene').getBoundingClientRect().width/420*PierArt.scale(params)};
};
wall.onpointermove=event=>{
  if (drag?.id!==event.pointerId) return;
  const position=drag.wall+(event.clientX-drag.x)/drag.unit;
  params.wall=Math.max(450,Math.min(1400,Math.round(position/10)*10));
  render();
};
wall.onlostpointercapture=()=>{drag=null;};
render();
