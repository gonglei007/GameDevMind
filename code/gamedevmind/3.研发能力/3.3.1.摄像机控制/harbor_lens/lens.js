'use strict';
const $ = q => document.querySelector(q);
const modes = ['blend','ray','safe','late'];
const buttons = [...document.querySelectorAll('nav button')];
const keys = [...document.querySelectorAll('.keys button')];
const slider = $('#frame');
const takes = [];
let selected = 0, timer;
function stop() {
  clearInterval(timer);
  timer = null;
  $('#play').textContent = '慢放';
}
function draw() {
  const f = +slider.value;
  const target=modes[selected];
  $('#experiment').href='space.html?frame='+f+'&mode='+(target==='late'?'safe':target);
  $('#experiment').textContent=target==='late'?'用球扫收放推算同一帧 →':'拖动挡板，推算同一帧的机位 →';
  $('#index').textContent = String(f).padStart(2,'0');
  $('#back').disabled = !f;
  $('#next').disabled = f===48;
  buttons.forEach((b,i)=>b.setAttribute('aria-pressed', String(i===selected)));
  document.querySelectorAll('article').forEach((card,i)=>{
    const j = i ? (selected===2 ? 0 : 2) : selected;
    const name = buttons[j].textContent;
    const {sheet,rows} = takes[j];
    const {shown,total,arm,u,overlap,plane} = rows[f];
    card.querySelector('h2').textContent = name;
    const c = card.querySelector('canvas');
    c.getContext('2d').drawImage(sheet, f%7*480, Math.floor(f/7)*270,480,270,0,0,480,270);
    const pct = (shown/total*100).toFixed(1)+'%';
    c.setAttribute('aria-label',name+'第'+f+'帧，角色可见 '+pct);
    card.querySelector('.count').textContent = shown+' / '+total+' px';
    const ratio = card.querySelector('strong');
    ratio.textContent = pct;
    ratio.classList.toggle('warn',shown<total);
    card.querySelector('.bar').style.setProperty('--pct',pct);
    card.querySelectorAll('b').forEach((b,n)=>{
      b.textContent = [arm.toFixed(3)+' m',u.toFixed(3),overlap?'侵入':'净空',plane?'相交':'净空'][n];
      b.classList.toggle('warn',!!([0,0,overlap,plane][n]));
    });
  });
  $('#note').textContent = f===12 ? '中心射线从挡板边缘擦过。切到中心射线，观察还剩多少角色轮廓。'
    : f===16 ? '换肩中点。直接混合时，目标点接近画面中心，人物却完全被挡住。'
    : [11,27].includes(f) ? '选震动后加。保护球侵入了挡板，近裁面薄盒仍有净空。'
    : f===40 ? '换位硬切。四组清空跟随、臂长和残余震动，回到同一机位。'
    : '对照同一帧的构图和净空。即使人物完整，推近也会减少周围视野。';
}
function seek(f) {
  stop();
  slider.value = f;
  draw();
}
async function start() {
  const response = await fetch('frames/track.csv');
  if(!response.ok) throw Error();
  const lines = (await response.text()).trim().split(/\r?\n/);
  const names = lines.shift().split(',');
  if(lines.length!==196 || names.join(' ')!=='mode frame cut actor focus side kick ray ball arm x y z u v depth overlap plane shown total') throw Error();
  await Promise.all(modes.map(async(mode,i)=>{
    const rows = lines.slice(i*49,i*49+49).map((line,f)=>{
      const fields = line.split(',');
      if(fields.length!==names.length || fields[0]!==mode || fields.slice(1).some(s=>!s || !Number.isFinite(+s))) throw Error();
      const row = Object.fromEntries(names.map((n,k)=>[n,+fields[k]]));
      if(row.frame!==f || row.total<=0 || row.shown<0 || row.shown>row.total) throw Error();
      return row;
    });
    const sheet = new Image();
    sheet.src = 'frames/'+mode+'.png';
    await sheet.decode();
    if(sheet.naturalWidth!==3360 || sheet.naturalHeight!==1890) throw Error();
    takes[i] = {sheet,rows};
  }));
  for(let i=0;i<2;i++) $('.pair').append($('template').content.cloneNode(true));
  buttons.forEach((b,i)=>b.onclick=()=>{selected=i;seek(slider.value)});
  keys.forEach((b,i)=>b.onclick=()=>{selected=[1,0,3,2][i];seek([12,16,27,40][i])});
  slider.oninput=()=>seek(slider.value);
  $('#back').onclick=()=>seek(+slider.value-1);
  $('#next').onclick=()=>seek(+slider.value+1);
  $('#play').onclick=()=>{
    if(timer) return stop();
    if(+slider.value===48) seek(0);
    $('#play').textContent='暂停';
    timer=setInterval(()=>{
      slider.value=+slider.value+1;
      draw();
      if(+slider.value===48) stop();
    },1000/6);
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden) stop()});
  const query=new URLSearchParams(location.search);
  if(/^([0-9]|[1-3][0-9]|4[0-8])$/.test(query.get('frame'))) slider.value=query.get('frame');
  if(modes.includes(query.get('mode'))) selected=modes.indexOf(query.get('mode'));
  draw();
  $('#status').hidden=true;
  $('#viewer').hidden=false;
}
start().catch(()=>{$('#status').textContent='轨迹或图集缺失、格式错误。请通过 HTTP 打开完整目录。'});
