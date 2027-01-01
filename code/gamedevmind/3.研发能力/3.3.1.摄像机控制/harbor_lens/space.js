'use strict';
const $=q=>document.querySelector(q);
const all=q=>[...document.querySelectorAll(q)];
const slider=$('#frame'), canvas=$('canvas'), plan=$('#plan');
const modes=all('.modes button');
const params=new URLSearchParams(location.search);
const requested=params.get('mode');
let mode=Geometry.modes.includes(requested)?requested:'safe';
let data;
const sheets={};

function evidence(frame) {
  const name=modes[Geometry.modes.indexOf(mode)].textContent;
  const {arm,shown,total}=data[mode][frame];
  $('#record').href='index.html?frame='+frame+'&mode='+mode;
  $('#take').textContent=name+' · F'+frame;
  $('#ref').textContent='原臂长 '+arm.toFixed(3)+' m';
  $('#visible').textContent='可见 '+shown+' / '+total+' px';
  canvas.setAttribute('aria-label',name+'第 '+frame+' 帧，原始角色可见像素 '+shown+' / '+total);
  canvas.getContext('2d').drawImage(sheets[mode],frame%7*480,Math.floor(frame/7)*270,480,270,0,0,480,270);
}

function draw() {
  const frame=+slider.value, opts={};
  for(const input of all('.controls input')) {
    const v=opts[input.id]=input.valueAsNumber;
    const label=input.id==='fov'?v+'°':v.toFixed(2)+(input.id==='wait'?' s':' m');
    input.nextElementSibling.textContent=label;
    input.setAttribute('aria-valuetext',label);
  }
  const changed=Object.keys(opts).some(k=>opts[k]!==Geometry.defaults[k]);
  const rows=Geometry.replay(data.blend,opts,mode);
  const r=rows[frame], lens=Geometry.lens(opts);
  $('#number').textContent=String(frame).padStart(2,'0');
  $('#state').textContent=changed?'参数已改 · 仅推算':'原参数 · 几何推算';
  modes.forEach((b,i)=>b.setAttribute('aria-pressed',String(mode===Geometry.modes[i])));
  // Keep the original touch target alive when replacing the SVG mid-gesture.
  $('#drawing').innerHTML=Figures.plan(r,opts,lens);
  $('[data-wall]').style.left=(50+opts.wall*57/5.4)+'%';
  $('#triangle').innerHTML=Figures.triangle(opts,lens);
  $('#history').innerHTML=Figures.history(rows,frame);
  for(const k of ['ray','ball','arm']) $('#'+k).textContent=r[k]===null?'未命中':r[k].toFixed(3)+' m';
  const reason = r.clearance<0 ? '眼点保护球已侵入挡板，仍需另查近裁面。'
    : mode==='blend' ? '当前不做收臂。眼点有净空时，挡板也可能夹在镜头与人之间。'
    : r.arm<r.cap-.00001?'仍在等待或限速恢复，臂长比上限短 '+(r.cap-r.arm).toFixed(3)+' 米。'
    : r.ray===null&&r.ball!==null?'中心线擦过挡板，保护球却会撞上。切换射线与球扫，比较位置。'
    : r.ball===null?'两种探测都没有命中。移近挡板再试。':'两种探测都命中。对照球心与射线各自能走多远。';
  $('#hint').textContent='半径 '+lens.radius.toFixed(3)+' 米。'+reason;
  evidence(frame);
}

function reset(frame) {
  if(frame!==undefined) slider.value=frame;
  for(const k in Geometry.defaults) $('#'+k).value=Geometry.defaults[k];
  mode='safe';
  draw();
}

async function start() {
  const res=await fetch('frames/track.csv');
  if(!res.ok) throw Error();
  data=Geometry.parse(await res.text());
  await Promise.all(Geometry.modes.map(async key=>{
    const image=new Image();
    image.src='frames/'+key+'.png';
    await image.decode();
    if(image.naturalWidth!==3360||image.naturalHeight!==1890) throw Error();
    sheets[key]=image;
  }));
  if(/^([0-9]|[1-3][0-9]|4[0-8])$/.test(params.get('frame'))) slider.value=params.get('frame');
  all('nav button').forEach((b,i)=>b.onclick=()=>reset([12,16,25,40][i]));
  modes.forEach((b,i)=>b.onclick=()=>{mode=Geometry.modes[i];draw()});
  $('#reset').onclick=()=>reset();
  all('input').forEach(e=>e.oninput=draw);
  // The handle is a horizontal drag target. Leave scrolling alone elsewhere.
  $('[data-wall]').addEventListener('touchstart',event=>event.preventDefault(),{passive:false});
  let drag=null;
  plan.onpointerdown=e=>{
    if(!e.target.closest('[data-wall]')||drag||e.button!==0) return;
    plan.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,x:e.clientX,start:+$('#wall').value};
  };
  plan.onpointermove=e=>{
    if(drag?.id!==e.pointerId) return;
    $('#wall').value=drag.start+(e.clientX-drag.x)*540/plan.getBoundingClientRect().width/57;
    draw();
  };
  plan.onlostpointercapture=()=>{drag=null};
  draw();
  $('#lab').hidden=false;
  $('#status').hidden=true;
}
start().catch(()=>{$('#status').textContent='Unity 轨迹或图集缺失、格式不符。请用 HTTP 打开完整目录。'});
