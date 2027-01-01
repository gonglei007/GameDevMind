const $=id=>document.getElementById(id);
const names={base:'底色',normals:'世界法线',sun:'无投影',stripe:'固定偏移',shadow:'按朝向调整',mapped:'色调映射',half:'半分辨率'};
const points=[['塔身红带',370,230],['塔影内',448,312],['亮地砖',480,354],['灯室',372,124],['木箱',596,354],['塔身边缘',337,220]];
const pairs=[
  ['base','normals',4,'木箱两个面的底色可以相同，法线方向却不同。法线图的颜色用来编码方向，不能按亮度解释。'],
  ['sun','shadow',1,'对照塔影内和亮地砖。两处底色与朝向相同，只有前者失去了直射光。'],
  ['stripe','shadow',0,'看放大框里的红带。斜面在固定偏移下出现条纹。切到塔影内，确认修正后仍有真实投影。'],
  ['shadow','mapped',3,'灯室的红、绿通道原先都被截到 255。先对浮点颜色做映射，再输出八位图，才能保住差异。'],
  ['mapped','half',5,'宽高各减半，主画面只剩四分之一像素。对应位置按比例取整，细边可能落在另一块表面上。']
];
const images={}, buttons=[...document.querySelectorAll('nav button')];
let active=2, reverse=false, x=370, y=230;
function sample(id,i){
  const image=images[id], u=Math.floor(x*image.naturalWidth/960), v=Math.floor(y*image.naturalHeight/540);
  const ctx=document.querySelectorAll('canvas')[i].getContext('2d',{willReadFrequently:true});
  ctx.clearRect(0,0,33,33);
  ctx.drawImage(image,16-u,16-v);
  const [r,g,b]=ctx.getImageData(16,16,1,1).data;
  const suffix=i?'B':'A';
  $('rgb'+suffix).textContent=[r,g,b].join(', ');
  $('xy'+suffix).textContent='('+u+', '+v+')';
  const side=i?'right':'left';
  $(side).textContent=names[id]+' · '+image.naturalWidth;
  const img=$(i?'b':'a');
  img.src=image.src;
  img.alt=names[id]+'实测图';
}
function paint(){
  const pair=pairs[active];
  sample(pair[reverse?1:0],0);
  sample(pair[reverse?0:1],1);
  $('cursor').style.left=(x+.5)/9.6+'%';
  $('cursor').style.top=(y+.5)/5.4+'%';
  $('note').textContent=pair[3];
}
function point(i){
  [,x,y]=points[i];
  $('point').value=i;
  paint();
}
function slide(){
  $('stage').style.setProperty('--divider',$('range').value+'%');
  $('range').setAttribute('aria-valuetext','左图 '+$('range').value+'%');
}
function select(i){
  active=i;
  reverse=false;
  buttons.forEach((b,k)=>b.setAttribute('aria-pressed',i===k));
  $('range').value=50;
  slide();
  point(pairs[i][2]);
}
async function load(){
  await Promise.all(Object.keys(names).map(async id=>{
    const im=new Image();
    im.src='frames/'+id+'.png';
    await im.decode();
    const w=id==='half'?480:960;
    if(im.naturalWidth!==w || im.naturalHeight!==w*9/16) throw Error('Wrong size: '+id);
    images[id]=im;
  }));
  points.forEach(([label],i)=>$('point').add(new Option(label,i)));
  const custom=new Option('自选位置','custom');
  custom.disabled=true;
  $('point').add(custom);
  buttons.forEach((b,i)=>b.onclick=()=>select(i));
  $('range').oninput=slide;
  $('point').onchange=()=>point(Number($('point').value));
  $('stage').onclick=e=>{
    const rect=$('stage').getBoundingClientRect();
    x=Math.min(959,Math.max(0,Math.floor(960*(e.clientX-rect.left)/rect.width)));
    y=Math.min(539,Math.max(0,Math.floor(540*(e.clientY-rect.top)/rect.height)));
    $('point').value='custom';
    paint();
  };
  $('flip').onclick=()=>{reverse=!reverse;paint();};
  $('reset').onclick=()=>select(2);
  const probes={shadow:[1,1],tile:[1,2],window:[3,3],band:[2,0],foot:[2,1],edge:[4,5]};
  const key=new URLSearchParams(location.search).get('probe');
  const [pair,probe]=Object.hasOwn(probes,key)?probes[key]:[2,0];
  select(pair);
  point(probe);
  $('viewer').hidden=false;
  $('status').hidden=true;
}
load().catch(()=>{
  $('status').textContent='实测图缺失或无法读取。请通过 HTTP 打开并检查七张原图。';
  document.querySelectorAll('button').forEach(b=>b.disabled=true);
});
