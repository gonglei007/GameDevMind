'use strict';
const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const hzList = [30,60,120];
const colors = ['#f9d260','#fc9684','#98b8ff','#5aebcf'];
const groups = new Map();
const slider = $('#frame');
let hz = 30;

function chart(tracks, f) {
  const svg = $('#chart');
  svg.replaceChildren();
  const narrow = window.innerWidth <= 620;
  const w = narrow ? 420 : 750;
  const x = ms => 18 + ms*(w-36)/1000;
  svg.setAttribute('viewBox','0 0 '+w+' 218');
  const add = (tag, attrs, text='') => {
    const e = document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [k,v] of Object.entries(attrs)) e.setAttribute(k,v);
    e.textContent = text;
    svg.append(e);
  };
  add('rect',{x:x(1000*(f-1)/hz),y:6,width:x(1000/hz)-x(0),height:178,fill:'#39617a'});
  for(let ms=0;ms<=1000;ms+=200) {
    add('line',{x1:x(ms),x2:x(ms),y1:6,y2:184,stroke:'#416477'});
    add('text',{x:x(ms),y:207,fill:'#cee0ec','text-anchor':'middle','font-size':narrow?16:14},ms);
  }
  tracks.forEach((points,i)=>{
    const y = 28 + 44*i;
    add('line',{x1:x(0),x2:x(1000),y1:y,y2:y,stroke:'#668090','stroke-dasharray':'3 5'});
    const used = [];
    for(const ms of points) {
      const pos = x(ms);
      const close = used.some(p=>Math.abs(p-pos)<16);
      add('circle',{cx:pos,cy:y+(close?-10:5),r:7,fill:colors[i],'data-row':i});
      if(!close) used.push(pos);
    }
  });
  svg.setAttribute('aria-label','一秒内按下、帧末上升沿、按帧复制和按时分步的次数依次为 '+tracks.map(t=>t.length).join('、'));
}

function draw() {
  const f = +slider.value;
  const rows = groups.get(hz);
  const r = rows[f-1];
  const hint=new URLSearchParams(location.search).get('id');
  const focus=r.pressed.length||r.assigned.length;
  $('#experiment').href=focus?'timing.html?hz='+hz+'&frame='+f+(hint&&/^[0-7]$/.test(hint)?'&id='+hint:''):'timing.html';
  $('#experiment').textContent=focus?'调整这批输入的时刻 →':'打开初始点按实验 →';
  const tracks = [
    rows.flatMap(v=>v.pressed),
    rows.filter(v=>v.rise).map(v=>1000*v.frame/hz),
    rows.flatMap(v=>Array.from({length:v.copies},(_,i)=>20*(v.previous+i+1))),
    rows.flatMap(v=>v.assigned.map(pair=>pair[1]*20))
  ];
  all('nav button').forEach((b,i)=>b.setAttribute('aria-pressed',String(hz===hzList[i])));
  all('.summary b').forEach((b,i)=>b.textContent=tracks[i].length);
  chart(tracks,f);
  $('#title').textContent='第 '+f+' 次更新';
  $('#stamp').textContent=((f-1)*1000/hz).toFixed(1)+' – '+(f*1000/hz).toFixed(1)+' ms';
  $('#prev').disabled=f===1;
  $('#next').disabled=f===hz;
  $('#pressed').textContent=r.pressed.length?r.pressed.join('、')+' ms':'无';
  $('#held').textContent=r.held?'按住':'松开';
  const n=r.until-r.previous;
  $('#steps').textContent=!n?'无':n===1?String(r.until):(r.previous+1)+' 至 '+r.until;
  $('#pending').textContent=r.pending+' 条';
  const commit = r.assigned.map(([ms,t])=>ms+' ms → 第 '+t+' 步').join('，');
  $('#note').textContent='按帧复制 '+r.copies+' 次，按时分步 '+r.assigned.length+' 次。'+
    (commit?commit+'。':'')+(r.pending?'还有输入在等待，前进一次查看。':'')+
    (r.pressed.length&&!r.rise?'帧末比较没有发现新的按下。':'');
}
function jump(ms) {
  slider.max=hz;
  slider.value=Math.max(1,Math.ceil(ms*hz/1000));
  draw();
}
async function start() {
  const res = await fetch('records/track.csv');
  if(!res.ok) throw Error();
  const lines = (await res.text()).trim().split(/\r?\n/);
  if(lines.shift()!=='hz,frame,held,rise,previous,until,copies,pressed,assigned,pending'||lines.length!==210) throw Error();
  for(const rate of hzList) {
    const rows = lines.splice(0,rate).map((line,i)=>{
      const a=line.split(',');
      if(a.length!==10||a.some((s,j)=>![7,8].includes(j)&&!/^\d+$/.test(s))) throw Error();
      const [h,frame,held,rise,previous,until,copies,,,pending]=a.map(Number);
      const pressed=a[7]?a[7].split('|').map(Number):[];
      const assigned=a[8]?a[8].split('|').map(s=>s.split('@').map(Number)):[];
      if(h!==rate||frame!==i+1||held>1||rise>held||previous!==Math.floor(i*50/h)||until!==Math.floor(frame*50/h)
        ||copies!==(pressed.length?until-previous:0)||pressed.some(ms=>!(ms*h>i*1000&&ms*h<=frame*1000))) throw Error();
      return {frame,held,rise,previous,until,copies,pending,pressed,assigned};
    });
    const queue=[];
    for(const r of rows) {
      queue.push(...r.pressed);
      for(const pair of r.assigned) {
        if(pair.length!==2||queue.shift()!==pair[0]||pair[1]!==Math.ceil(pair[0]/20)
          ||pair[1]<=r.previous||pair[1]>r.until) throw Error();
      }
      if(queue.length!==r.pending || queue[0]<=20*r.until) throw Error();
    }
    if(queue.length||rows.flatMap(r=>r.pressed).length!==8) throw Error();
    groups.set(rate,rows);
  }
  all('.legend span').forEach((s,i)=>s.style.setProperty('--dot',colors[i]));
  all('nav button').forEach((b,i)=>b.onclick=()=>{
    const r=groups.get(hz)[slider.value-1];
    const time=r.pressed[0]??(1000*r.frame/hz);
    hz=hzList[i];
    jump(time);
  });
  all('.presets button').forEach((b,i)=>b.onclick=()=>jump([105,404,800][i]));
  slider.oninput=draw;
  $('#prev').onclick=()=>{slider.stepDown();draw()};
  $('#next').onclick=()=>{slider.stepUp();draw()};
  window.addEventListener('resize',draw);
  const q=new URLSearchParams(location.search);
  const rate=Number(q.get('hz')),f=Number(q.get('frame'));
  if(hzList.includes(rate)&&Number.isInteger(f)&&f>=1&&f<=rate){
    hz=rate;slider.max=hz;slider.value=f;draw();
  }else jump(404);
  $('#status').hidden=true;
  $('#viewer').hidden=false;
}
start().catch(()=>{$('#status').textContent='轨迹缺失或时序不完整，请通过 HTTP 打开完整目录。'});
