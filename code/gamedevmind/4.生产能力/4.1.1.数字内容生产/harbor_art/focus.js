const el=id=>document.getElementById(id);
const all=selector=>document.querySelectorAll(selector);
const frames={busy:'暖窗',lit:'冷窗',unlit:'熄灯',low:'低档'};
const params=()=>({angle:+el('angle').value,extra:el('extra').value/100,
  height:el('height').value/100,sides:+el('sides').value,rows:+el('rows').value});
const same=(a,b)=>Object.keys(a).every(k=>a[k]===b[k]);
let frame, record, displayed, request=0;

function compare() {
  const p=params();
  if(!record) return;
  const aligned=same(p,frame==='low'?Tower.presets.low:Tower.presets.high);
  el('match').textContent=!aligned?'参数与所选原图不同。上方只作推演。':
    frame==='unlit'?'灯室仍在，材质已熄灭。几何高度不能预测颜色。':
    '几何预测 '+Tower.measure(p).visible.toFixed(1)+' px，原图中心列命中 '+record.hits.length+' 个。';
}
function render() {
  const p=params(), m=Tower.measure(p);
  for(const button of all('[data-design]'))
    button.setAttribute('aria-pressed',String(same(p,Tower.presets[button.dataset.design])));
  el('degrees').textContent=p.angle+'°';
  el('delta').textContent=p.extra.toFixed(2);
  el('units').textContent=p.height.toFixed(2);
  for(const [id,value] of [['angle',p.angle+'°'],['extra',p.extra.toFixed(2)],['height',p.height.toFixed(2)]])
    el(id).setAttribute('aria-valuetext',value);
  el('slice').innerHTML=FocusArt.section(p);
  el('projection').innerHTML=FocusArt.front(p);
  el('answer').textContent='中心亮带预测 '+m.visible.toFixed(1)+' px';
  el('math').textContent='完整高度 '+m.full.toFixed(2)+' − 檐口偏移 '+m.shift.toFixed(2)+'，负值按零计。';
  el('advice').textContent=!m.visible?'中心全被挡住。试试只收短檐口，或把镜头放平。':
    !m.depth?'檐口和灯面齐平，只剩俯角缩短投影。':
    '理论上俯到约 '+m.limit.toFixed(1)+'° 时中心刚好被挡完。先试宽檐，再只改半径差。';
  el('depth').textContent='正 '+p.sides+' 边形正对一条边。沿中心线，檐口比灯面多伸出 '+
    p.extra.toFixed(2)+' × cos(180° / '+p.sides+') ≈ '+m.depth.toFixed(3)+' 个单位。';
  compare();
}
function design(key) {
  const p=Tower.presets[key];
  for(const k of ['height','extra','angle','sides','rows'])
    el(k).value=['height','extra'].includes(k)?Math.round(p[k]*100):p[k];
  render();
}

async function loadFrame(name) {
  const token=++request;
  frame=name;
  record=null;
  for(const b of all('[data-frame]')) b.setAttribute('aria-pressed',String(b.dataset.frame===name));
  const url='frames/'+name+'.png';
  if(displayed) URL.revokeObjectURL(displayed);
  el('still').removeAttribute('src');
  el('still').alt='Unity 雾港 · '+frames[name];
  el('original').href=url;
  el('source').textContent='正在核对原图…';
  el('values').textContent=el('match').textContent='';
  el('boxes').hidden=true;
  try {
    const [file,manifest]=await Promise.all([fetch(url),fetch('capture.json')]);
    if(!file.ok||!manifest.ok) throw Error('missing');
    const capture=await manifest.json();
    const bytes=await file.arrayBuffer();
    const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
      b=>b.toString(16).padStart(2,'0')).join('');
    if(hash!==capture.sha256[name+'.png']) throw Error('changed');
    if(token!==request) return;
    const png=new Blob([bytes],{type:'image/png'});
    displayed=URL.createObjectURL(png);
    el('still').src=displayed;
    const image=await createImageBitmap(png);
    const {width,height}=image;
    const canvas=document.createElement('canvas');
    canvas.width=width;
    canvas.height=height;
    const ctx=canvas.getContext('2d');
    ctx.drawImage(image,0,0);
    image.close();
    const counts=Tower.count(ctx.getImageData(0,0,width,height),name==='low');
    const expected=capture.counts[name];
    if(counts.lamp!==expected.lamp||counts.village!==expected.village) throw Error('mismatch');
    if(token!==request) return;
    record=counts;
    const {hits,x,lamp,village}=counts;
    el('source').textContent='Unity 原图核对通过 · '+frames[name]+' '+width+'×'+height;
    el('values').textContent='暖黄像素　村窗 '+village+' · 灯室 '+lamp+'。中心列 x='+x+' 命中 '+hits.length+' 个'+
      (hits.length?'（y='+hits[0]+'–'+hits.at(-1)+'）':'')+'。';
    el('column').style.left='calc('+((x+.5)/width*100)+'% - 1px)';
    el('boxes').hidden=!el('marks').checked;
    compare();
  } catch {
    if(token===request) el('source').textContent='未通过核对。请用 HTTPS 或本机服务检查原图和采集清单。';
  }
}
for(const input of all('.controls input,select')) input.oninput=render;
for(const b of all('[data-design]')) b.onclick=()=>design(b.dataset.design);
for(const b of all('[data-frame]')) b.onclick=()=>loadFrame(b.dataset.frame);
el('marks').onchange=()=>{el('boxes').hidden=!record||!el('marks').checked;};
el('align').onclick=()=>{
  design(frame==='low'?'low':'high');
  el('angle').focus({preventScroll:true});
  el('geometry').scrollIntoView();
};
function reset() {
  design('high');
  el('marks').checked=true;
  loadFrame('busy');
}
el('reset').onclick=reset;
reset();
