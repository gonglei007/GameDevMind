(() => {
  const el=id=>document.getElementById(id);
  const query=new URLSearchParams(location.search);
  const trial=query.get('trial');
  let p=Spray.preset(Object.hasOwn(Spray.trials,trial)?trial:'small');
  const initial=Number(query.get('i'));
  let i=query.has('i')&&Number.isInteger(initial)&&initial>=0&&initial<360?initial:330;
  let scene,drag,on=true,current,record;
  const controls=[
    ['count','水花数量',0,128,1,' 张'],['cm','方片边长',40,200,5,' cm'],
    ['ms','飞行时间',0,950,10,' ms'],['opacity','不透明度倍率',0,100,1,'%']
  ];
  for(const id of ['small','few','clear','crowd','front','mist','close']){
    const b=document.createElement('button');
    b.id='trial-'+id;
    b.textContent=Spray.trials[id][0];
    b.onclick=()=>{p=Spray.preset(id);update();};
    el('trials').append(b);
  }
  for(const [id,name,min,max,step] of controls){
    const label=document.createElement('label');
    label.htmlFor=id;
    label.innerHTML=name+'<output id="'+id+'Value" for="'+id+'"></output>'+
      '<input type="range" min="'+min+'" max="'+max+'" step="'+step+'" id="'+id+'">';
    el('sliders').append(label);
    el(id).oninput=()=>{p[id]=+el(id).value;update();};
  }
  const switches=['late','fog','zoom'];
  for(const id of switches) el(id).onclick=()=>{p[id]=!p[id];update();};

  const cache=new Map();
  async function readPixels(name){
    const img=new Image();
    img.src='frames/'+name+'.png';
    await img.decode();
    if(img.naturalWidth!==960||img.naturalHeight!==540) throw Error(name);
    const c=document.createElement('canvas');
    c.width=960;c.height=540;
    const ctx=c.getContext('2d');
    ctx.drawImage(img,0,0);
    return ctx.getImageData(0,0,960,540).data;
  }
  async function fetchRecord(id){
    const [a,b]=await Promise.all(['on','off'].map(k=>readPixels(id+'-'+k)));
    const rows=Spray.measure(a,b,id==='close');
    return {rows,hit:rows.filter(r=>r&&r.d>=64).length,out:rows.filter(r=>!r).length};
  }
  async function load(id){
    current=id;
    record=null;
    on=true;
    el('record').style.visibility='hidden';
    el('rgb').textContent='';
    el('archive').textContent=id?'观察台 · '+Spray.trials[id][0]+' →':'另看标准密集水花 →';
    el('status').textContent=id?'正在读取成对原图…':'参数与七组留档不符，当前只有模型推算。选择上方预设可恢复对照。';
    if(!id) return;
    if(!cache.has(id)) cache.set(id,fetchRecord(id));
    try{
      const data=await cache.get(id);
      if(current!==id) return;
      record=data;
      el('status').textContent='';
      showRecord();
      el('record').style.visibility='visible';
    }catch{
      cache.delete(id);
      if(current===id) el('status').textContent='原图缺失或无法读取，请通过 HTTP 打开并检查图片。';
    }
  }
  function showRecord(){
    el('archive').href=current?'index.html?trial='+current+'&i='+i:'index.html';
    el('summary').textContent=current?'Unity 原图待核对':'自调参数 · 仅模型';
    if(!record) return;
    const r=record.rows[i];
    el('summary').textContent='Unity · '+(i+.5)+'° '+(r?'D = '+r.d:'画外')+' · 达线 '+record.hit+'/360';
    const src='frames/'+current+'-'+(on?'on':'off')+'.png';
    if(el('image').getAttribute('src')!==src) el('image').src=src;
    el('switch').setAttribute('aria-pressed',on);
    el('hits').textContent='达线 '+record.hit+' · 画外 '+record.out;
    el('cross').hidden=!r;
    if(r){
      el('cross').style.left=(r.x+.5)/9.6+'%';
      el('cross').style.top=(r.y+.5)/5.4+'%';
      el('rgb').innerText=(i+.5)+'° · 像素 ('+r.x+', '+r.y+') · D = '+r.d+'\n开 ('+r.on+')　关 ('+r.off+')';
    }else el('rgb').textContent=(i+.5)+'° 在画外，无法比较。';
  }
  function inspect(n){
    i=n;
    const r=scene.rows[i];
    el('angle').value=i;
    el('angle').setAttribute('aria-valuetext',(i+.5)+'°');
    el('plan').innerHTML=SprayArt.map(scene,i);
    const [x,y]=SprayArt.pt(r.px,r.py);
    el('handle').style.left=x/4.2+'%';
    el('handle').style.top=y/4.28+'%';
    const text=(i+.5)+'° · '+(r.outside?'此处在画外，先拉远镜头。':
      r.layers.length+' 张方片。'+(p.late?'预警后画，跳过水花。':'预警先画，穿过水花。')+
      (p.fog?'再乘 0.36。':'')+'理论保留 '+(r.transmission*100).toFixed(2)+'%。');
    el('plan').setAttribute('aria-label',text);
    el('reading').textContent=text;
    el('bars').parentNode.scrollTop=0;
    el('bars').innerHTML=r.outside?'画外没有取样点。':SprayArt.bars(r);
    el('bars').setAttribute('aria-label',r.layers.map(l=>'第 '+l.id+' 号不透明度 '+(l.a*100).toFixed(2)+'%').join('，')||'没有水花覆盖');
    showRecord();
  }
  function update(){
    scene=Spray.scene(p);
    const id=Spray.reference(p);
    for(const name of Object.keys(Spray.trials)) el('trial-'+name).setAttribute('aria-pressed',id===name);
    for(const key of switches) el(key).setAttribute('aria-pressed',p[key]);
    for(const [key,,,,,unit] of controls){
      el(key).value=p[key];
      el(key+'Value').value=p[key]+unit;
    }
    el('area').textContent='方片总面积 '+scene.area.toFixed(2)+' m² · 基准半径 '+(1.95+1.5*p.ms/1000).toFixed(3)+' m';
    load(id);
    inspect(i);
  }
  el('switch').onclick=()=>{on=!on;showRecord();};
  el('reset').onclick=()=>{i=330;p=Spray.preset('small');update();};
  el('angle').oninput=e=>inspect(+e.target.value);
  el('upper').onclick=()=>inspect(330);
  el('lower').onclick=()=>inspect(67);
  const grip=el('handle');
  grip.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
  grip.onpointerdown=e=>{
    if(!e.isPrimary) return;
    drag=e.pointerId;
    grip.setPointerCapture(drag);
  };
  grip.onpointermove=e=>{
    if(e.pointerId!==drag) return;
    const b=el('scene').getBoundingClientRect();
    const dx=(e.clientX-b.left)*420/b.width-210,dy=(e.clientY-b.top)*428/b.height-212;
    if(Math.hypot(dx,dy)>4) inspect(Math.floor(360+Math.atan2(dy,dx)*180/Math.PI)%360);
  };
  grip.onlostpointercapture=()=>{drag=null;};
  update();
})();
