'use strict';
const {light,compare,initial,ground,fmt,degrees} = QuayModel;
const $ = id=>document.getElementById(id);
let angle,visible,p;
function plot(id,svg,alt) {
  $(id).innerHTML=svg;
  $(id).setAttribute('aria-label',alt);
}
function sunlight() {
  const l=light(angle,visible);
  $('angle').value=angle;
  $('angleText').textContent=fmt(angle)+'°';
  $('clear').setAttribute('aria-pressed',visible);
  $('blocked').setAttribute('aria-pressed',!visible);
  $('formula').textContent='红通道线性值　0.767 × (0.22 + 2.6 × '+fmt(l.c,3)+' × '+Number(visible)+') ≈ '+fmt(l.linear[0],3);
  $('output').textContent='输入红 '+fmt(l.linear[0],3)+'。截断后编码为 '+l.raw[0]+'，先映射到 '+
    fmt(l.linear[0]/(1+l.linear[0]),3)+' 再编码为 '+l.mapped[0]+'。';
  plot('anglePlot',QuayCharts.incidence(angle,visible),$('formula').textContent);
  plot('curve',QuayCharts.transfer(angle,visible),'截断 '+l.raw.join(', ')+'，映射 '+l.mapped.join(', '));
  const [x,y]=QuayCharts.sunPoint(angle);
  $('sunHandle').style.left=x/4.2+'%';
  $('sunHandle').style.top=y/2.64+'%';
}
function shadow() {
  const m=compare(p);
  $('slope').value=p.angle;
  $('slopeText').textContent=p.angle+'°';
  $('offset').value=p.offset;
  $('offsetText').textContent=p.offset+'%';
  $('amount').disabled=p.adaptive;
  $('amount').value=m.bias;
  $('amountText').textContent=fmt(m.bias)+' mm';
  $('amount').setAttribute('aria-valuetext',$('amountText').textContent);
  $('span').value=p.span;
  $('spanText').textContent=p.span+' m';
  $('resolution').value=p.resolution;
  $('fixed').setAttribute('aria-pressed',!p.adaptive && p.fixed===35);
  $('adjust').setAttribute('aria-pressed',p.adaptive);
  $('excess').setAttribute('aria-pressed',!p.adaptive && p.fixed===90);
  $('verdict').textContent='同一面高差 '+fmt(m.delta)+' mm，'+(m.lit?'受光。':'误遮挡。')+
    '另设真实遮挡物高出 80 mm，'+(m.cast?'投影保留。':'投影丢失。');
  $('pitch').textContent='一个纹素宽 '+fmt(m.pitch)+' mm。沿对角线偏 '+fmt(m.d)+' mm，乘以 tan θ 得到高差。';
  plot('height',QuayCharts.depth(p),$('pitch').textContent+$('verdict').textContent);
  // Within each cell the sampled centre stays put as the receiver moves uphill.
  const dark=m.slope===0?0:Math.max(0,0.5-m.bias/(m.slope*m.diagonal))*100;
  $('strip').style.background='linear-gradient(90deg,#233f4c '+dark+'%,#eac17c '+dark+'%) 0 0 / 25% 100% repeat-x';
  // The selected point is offset from the centre in the opposite direction.
  $('marker').style.left=(1.5-p.offset/100)*25+'%';
  $('stripTitle').textContent='四个纹素 · 每格约 '+fmt(dark,1)+'% 误遮挡';
}
function reset() {
  angle=ground;
  visible=true;
  p={...initial};
  sunlight();
  shadow();
}
$('reset').onclick=reset;
$('clear').onclick=()=>{ visible=true; sunlight(); };
$('blocked').onclick=()=>{ visible=false; sunlight(); };
$('ground').onclick=()=>{ angle=ground; sunlight(); };
$('angle').oninput=()=>{ angle=Number($('angle').value); sunlight(); };
const handle=$('sunHandle');
handle.addEventListener('touchstart',event=>event.preventDefault(),{passive:false});
let drag;
handle.onpointerdown=event=>{
  if (drag || event.button!==0) return;
  handle.setPointerCapture(event.pointerId);
  drag={id:event.pointerId,box:$('sky').getBoundingClientRect()};
};
handle.onpointermove=event=>{
  if (drag?.id!==event.pointerId) return;
  const [ox,oy]=QuayCharts.origin, box=drag.box;
  const x=420*(event.clientX-box.left)/box.width-ox;
  const y=oy-264*(event.clientY-box.top)/box.height;
  if (x<=0 && y<=0) return;
  angle=Math.round(degrees(Math.atan2(Math.max(0,x),Math.max(0,y)))*10)/10;
  sunlight();
};
handle.onlostpointercapture=()=>{drag=null;};
for (const [id,key] of Object.entries({slope:'angle',offset:'offset',span:'span',amount:'fixed',resolution:'resolution'}))
  $(id).oninput=()=>{p[key]=Number($(id).value);shadow();};
$('adjust').onclick=()=>{p.adaptive=true;shadow();};
$('excess').onclick=()=>{p.adaptive=false;p.fixed=90;shadow();};
$('fixed').onclick=()=>{p.adaptive=false;p.fixed=35;shadow();};
reset();
