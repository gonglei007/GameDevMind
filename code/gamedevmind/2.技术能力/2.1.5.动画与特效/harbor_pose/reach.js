(() => {
  const el=id=>document.getElementById(id);
  const query=new URLSearchParams(location.search);
  const presets={
    blend:{},ik:{mode:'ik'},short:{mode:'ik',a:245,b:235},slow:{mode:'hold'}
  };
  const mode=query.get('mode');
  let p={...Arm.defaults,...(Object.hasOwn(presets,mode)?presets[mode]:{})};
  let frame=Arm.frames.find(f=>String(f)===query.get('f'))??30;
  let timer, drag;
  const controls=[
    ['a','上臂',220,360],['b','前臂',210,330],['shift','肩向右移',-40,120],
    ['radius','把手半径',65,145],['interval','间隔 IK 每隔几帧求解',1,10]
  ];
  for(const [id,name,min,max] of controls){
    const label=document.createElement('label');
    label.htmlFor=id;
    label.innerHTML=name+'<output id="'+id+'Value" for="'+id+'"></output>'+
      '<input type="range" id="'+id+'" min="'+min+'" max="'+max+'" step="'+(id==='interval'?1:5)+'">';
    el('sliders').append(label);
    el(id).oninput=()=>{p[id]=+el(id).value;move(frame);};
  }
  function render(){
    const series=Arm.turn(p), r=series.rows[frame-15], ref=Arm.reference(p);
    for(const button of document.querySelectorAll('[data-mode]')){
      button.setAttribute('aria-pressed',button.dataset.mode===p.mode);
    }
    for(const [id] of controls){
      el(id).disabled=id==='interval'&&p.mode!=='hold';
      el(id).value=p[id];
      el(id+'Value').value=p[id]+(id==='interval'?' 帧':' mm');
    }
    el('frame').value=frame;
    el('frame').setAttribute('aria-valuetext','第 '+frame+' 帧');
    el('prev').disabled=frame===15;
    el('next').disabled=frame===45;
    el('plan').innerHTML=ArmArt.diagram(p,series,frame);
    el('chart').innerHTML=ArmArt.chart(series,frame);
    const [x,y]=ArmArt.xy(r.T);
    el('handle').style.left=x/4.2+'%';
    el('handle').style.top=y/3.34+'%';
    const reason={
      blend:'只混合两端的旋转，手腕绕肩转。',
      key:'补了第 30 帧。检查两段弧线的中间。',
      ik:r.lower>0?'逐帧求解也只能伸到极限。':'逐帧求解，让手腕对准把手。',
      hold:r.solved?'本帧刚求解。往后逐帧看。':'沿用第 '+r.used+' 帧姿势，把手还在走。'
    };
    const note='第 '+frame+' 帧相差 '+r.gap.toFixed(2)+' mm。'+reason[p.mode];
    el('explain').textContent=note;
    el('plan').setAttribute('aria-label',note+'肩到把手 '+r.d.toFixed(2)+' mm。');
    const summary='峰值 '+series.peak.toFixed(2)+' mm · 超线 '+series.over+' 帧';
    el('over').textContent=summary;
    el('chart').setAttribute('aria-label','第 15 至 45 帧，'+summary+'，求解 '+series.count+' 次。');
    const margin=p.a+p.b-r.d;
    el('budget').textContent='臂长 '+(p.a+p.b)+' mm，'+(margin<0?'至少差 ':'还可伸 ')+Math.abs(margin).toFixed(2)+' mm。';
    el('match').textContent=ref?'这组参数有原始采样，可核对同一帧。':'这组参数只有推算结果。可切到标准臂长与站位，查看逐帧 IK 原记录。';
    el('archive').href='index.html?mode='+(ref||'ik')+'&f='+frame;
    el('archive').textContent=(ref?'查看对应记录':'查看标准逐帧 IK')+' · 第 '+frame+' 帧 →';
  }
  function stop(){
    clearInterval(timer);
    timer=null;
    el('play').textContent='慢放';
  }
  function move(f){
    stop();
    frame=Arm.clamp(f,15,45);
    render();
  }
  el('play').onclick=()=>{
    if(timer) return stop();
    if(frame===45) move(15);
    el('play').textContent='暂停';
    timer=setInterval(()=>{
      frame++;
      render();
      if(frame===45) stop();
    },4000/30);
  };
  for(const b of document.querySelectorAll('[data-mode]')){
    b.onclick=()=>{p.mode=b.dataset.mode;move(frame);};
  }
  el('frame').oninput=e=>move(+e.target.value);
  el('prev').onclick=()=>move(frame-1);
  el('next').onclick=()=>move(frame+1);
  el('worst').onclick=()=>{
    const {rows,peak}=Arm.turn(p);
    move(rows.find(r=>peak-r.gap<1e-6).f);
  };
  el('reset').onclick=()=>{p={...Arm.defaults};move(30);};
  el('short').onclick=()=>{p={...Arm.defaults,...presets.short};move(30);};
  el('lag').onclick=()=>{p={...Arm.defaults,...presets.slow};move(34);};

  const grip=el('handle');
  grip.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
  grip.onpointerdown=e=>{
    if(!e.isPrimary) return;
    stop();
    drag=e.pointerId;
    grip.setPointerCapture(drag);
  };
  grip.onpointermove=e=>{
    if(e.pointerId!==drag) return;
    const box=el('scene').getBoundingClientRect(), [cx,cy]=ArmArt.xy([Arm.wheel,0]);
    const dx=(e.clientX-box.left)*420/box.width-cx;
    const dy=cy-(e.clientY-box.top)*334/box.height;
    if(Math.hypot(dx,dy)>4) move(15+Math.round(30*Math.atan2(Math.max(0,dx),dy)/Math.PI));
  };
  grip.onlostpointercapture=()=>{drag=null;};
  render();
})();
