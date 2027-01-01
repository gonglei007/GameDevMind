const $=s=>document.getElementById(s);
const buttons=[...document.querySelectorAll('nav button')];
const trials=[
  ['clear','0 颗 · 只看预警','先记住亮环的位置。外侧箭头和光晕是装饰，取样只沿半径 2.7 米的圆。'],
  ['crowd','96 颗 · 边长 1.6 米','水花盖住了亮环。开关预警层，看中心标记还在不在，再试边长减半。'],
  ['small','96 颗 · 边长 0.8 米','数量没变。单张粒子的投影面积降到四分之一，亮环从水花间露出来。'],
  ['few','24 颗 · 边长 1.6 米','与边长减半组的粒子方片总面积相同，落在危险圈上的分布却不同。'],
  ['front','96 颗 · 预警后画','只换绘制顺序。亮环重新出现，部分区域也变成了白色。留意敌我颜色是否还分得开。'],
  ['mist','96 颗 · 雾幕覆盖 64%','把参考线从 64 提到 96。雾幕会压缩差值，达线数跟着变，画面并没有变化。'],
  ['close','96 颗 · 镜头高度减半','上下两段已经在画外。只看画内取样点会误以为整圈都在。']
];
const canvas=$('view'),ctx=canvas.getContext('2d',{willReadFrequently:true});
let index=1,on=true,dots=false;
async function load(name,state){
  const im=new Image();
  im.src='frames/'+name+'-'+state+'.png';
  await im.decode();
  if(im.naturalWidth!==960||im.naturalHeight!==540)throw Error('size');
  return im;
}
function pixels(im){
  ctx.drawImage(im,0,0);
  return ctx.getImageData(0,0,960,540).data;
}
function draw(){
  const [,config,tip,images,points]=trials[index],limit=+$('threshold').value;
  ctx.drawImage(images[on?0:1],0,0);
  let hit=0,miss=0;
  for(const p of points){
    if(!p)continue;
    const ok=p.d>=limit;
    if(ok)hit++;else miss++;
    if(dots){
      ctx.fillStyle='#092a39';
      ctx.fillRect(p.x-4,p.y-4,9,9);
    }
  }
  if(dots)for(const p of points){
    if(!p)continue;
    ctx.fillStyle=p.d>=limit?'#25ffb6':'#ff672f';
    ctx.fillRect(p.x-2,p.y-2,5,5);
  }
  buttons.forEach((b,k)=>b.setAttribute('aria-pressed',k===index));
  $('dots').setAttribute('aria-pressed',dots);
  $('layer').setAttribute('aria-pressed',on);
  $('hit').textContent=hit;
  $('miss').textContent=miss;
  $('out').textContent=360-hit-miss;
  $('cut').textContent=limit;
  const probe=new URLSearchParams(location.search).get('i');
  const selected=probe!==null&&Number.isInteger(+probe)&&+probe>=0&&+probe<360;
  $('model').href='spray.html?trial='+trials[index][0]+(selected?'&i='+(+probe):'');
  $('sample').hidden=!selected;
  if(selected){
    const r=points[+probe];
    $('sample').textContent='实验取样 '+(+probe+.5)+'° · '+(r?'像素 ('+r.x+', '+r.y+') · D = '+r.d:'画外');
  }
  $('tip').textContent=tip;
  $('config').textContent=dots?'绿点达线 · 橙点未达线':config;
  canvas.setAttribute('aria-label',buttons[index].textContent+'，预警'+(on?'开启':'关闭')+'，达线 '+hit+'，未达线 '+miss+'，画外 '+(360-hit-miss));
}
async function start(){
  await Promise.all(trials.map(async t=>{
    const pair=await Promise.all(['on','off'].map(s=>load(t[0],s)));
    t.push(pair,Spray.measure(pixels(pair[0]),pixels(pair[1]),t[0]==='close'));
  }));
  const id=new URLSearchParams(location.search).get('trial');
  const selected=trials.findIndex(t=>t[0]===id);
  if(selected>=0) index=selected;
  buttons.forEach((b,i)=>b.onclick=()=>{index=i;draw();});
  $('layer').onclick=()=>{on=!on;draw();};
  $('dots').onclick=()=>{dots=!dots;draw();};
  $('threshold').oninput=draw;
  $('reset').onclick=()=>{index=1;on=true;dots=false;$('threshold').value=64;draw();};
  draw();
  $('status').hidden=true;
  $('viewer').hidden=false;
}
start().catch(()=>{
  $('status').textContent='预警图缺失或无法读取。请通过 HTTP 打开并检查七对原图。';
  document.querySelectorAll('button').forEach(b=>b.disabled=true);
});
