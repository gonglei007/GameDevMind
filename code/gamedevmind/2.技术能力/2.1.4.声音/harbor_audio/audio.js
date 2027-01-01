// The preview uses one calibration oscillator, with a short envelope to avoid clicks.
function calibration(ctx, peaks) {
  const tone=ctx.createOscillator(), stereo=ctx.createChannelMerger(2);
  const t=ctx.currentTime;
  tone.frequency.value=375;
  peaks.forEach((peak,i)=>{
    const amp=ctx.createGain();
    amp.gain.setValueAtTime(0,t);
    amp.gain.linearRampToValueAtTime(peak,t+.03);
    amp.gain.setValueAtTime(peak,t+.57);
    amp.gain.linearRampToValueAtTime(0,t+.6);
    tone.connect(amp).connect(stereo,0,i);
  });
  stereo.connect(ctx.destination);
  tone.start(t);
  tone.stop(t+.6);
  return tone;
}

(() => {
  const el=id=>document.getElementById(id);
  let context, tone, version=0;
  let selected='far', p=Probe.preset(selected), archive, step=0;
  const fields=[
    ['x','横向 X',-12,12,1,''],['z','纵向 Z',-12,12,1,''],
    ['yaw','听者顺时针转角',0,360,15,'°'],['gain','声源增益',0,100,5,'%']
  ];
  function slider(parent,[id,title,min,max,stride],change) {
    const label=document.createElement('label');
    label.htmlFor=id;
    label.innerHTML=title+'<output id="'+id+'Value"></output>';
    const input=document.createElement('input');
    Object.assign(input,{type:'range',min,max,step:stride,id});
    input.oninput=()=>change(Number(input.value));
    el(parent).append(label,input);
  }
  function update(id,value,unit=''){
    el(id).value=value;
    el(id+'Value').textContent=value+unit;
  }
  function stop(){
    version++;
    if(tone) {tone.onended=null;tone.stop();tone=null;}
    el('status').textContent='';
  }
  el('play').onclick=async()=>{
    stop();
    const token=version;
    try {
      context ??= new AudioContext();
      await context.resume();
      if(token!==version) return;
      tone=calibration(context,Probe.measure(p).peaks);
      el('status').textContent='播放中';
      tone.onended=()=>{
        tone=null;
        el('status').textContent='试听结束';
      };
    } catch {
      el('status').textContent='无法试听，可继续比较表头。';
    }
  };
  window.addEventListener('pagehide',stop);

  function show(){
    const m=Probe.measure(p);
    for(const [id,,,,,unit] of fields) update(id,p[id],unit);
    el('spatial').checked=p.spatial;
    for(const id in Probe.settings) el('stage-'+id).setAttribute('aria-pressed',String(selected===id));
    el('map').innerHTML=Charts.chart(p);
    el('map').setAttribute('aria-label',`声源 X ${p.x}，Z ${p.z}，听者顺时针 ${p.yaw} 度`);
    el('meters').innerHTML=[m.left,m.right].map((v,i)=>
      `<div>${i?'右':'左'} RMS<span><b style="width:${v*Math.SQRT2*800}%"></b></span>${v.toFixed(6)}</div>`).join('');
    const db=m.level ? (20*Math.log10(m.level)).toFixed(2)+' dB' : '静音';
    const direction=p.spatial ? (m.d ? '左右投影 '+m.pan.toFixed(2) : '重合，约定居中') : '二维居中，忽略位置';
    el('math').textContent=p.stopped?'已停止。调整任一海图参数可回到播放模型。':
      `距离 ${m.d.toFixed(2)} · ${direction}。距离系数 ${m.falloff.toFixed(3)} × 增益 ${p.gain}% → 分声道前相对原信号变化 ${db}。`;
    el('play').disabled=!m.level;
    const row=archive?.find(r=>r.id===selected);
    el('match').textContent=row ? `对照 Unity · ${row.id} · ${row.frames} 帧。实测左 ${row.amps[0]}，右 ${row.amps[1]}。` :
      '仅为模型推演。选择上方阶段可核对留档。';
    for(const tr of el('records').querySelectorAll('tbody tr')) tr.classList.toggle('selected',tr.dataset.id===row?.id);
  }
  function change(values,id=null){
    stop();
    p={...p,stopped:false,...values};
    selected=id;
    show();
  }
  for(const [id,[title]] of Object.entries(Probe.settings)){
    const button=document.createElement('button');
    button.id='stage-'+id;
    button.textContent=title;
    button.onclick=()=>change(Probe.preset(id),id);
    el('stages').append(button);
  }
  for(const field of fields) slider('controls',field,n=>change({[field[0]]:n}));
  el('spatial').onchange=()=>change({spatial:el('spatial').checked});
  const map=el('map');
  function locate(e){
    const box=map.getBoundingClientRect();
    change(Charts.position((e.clientX-box.left)*360/box.width,(e.clientY-box.top)*318/box.height));
  }
  map.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0) return;
    map.setPointerCapture(e.pointerId);
    locate(e);
  };
  map.onpointermove=e=>{if(map.hasPointerCapture(e.pointerId)) locate(e);};

  function compare(n){
    step=n;
    update('step',step);
    const [a,b]=Probe.compare(step);
    el('plot').innerHTML=Charts.graph(step);
    el('pair').textContent=[a,b].map((v,i)=>
      `${i?'乙':'甲'}距船 ${v.x}，右 RMS ${v.right.toFixed(6)}（近点的 ${Math.round(v.level*100)}%）。`).join('');
    el('plot').setAttribute('aria-label',el('pair').textContent);
  }
  slider('stepControl',['step','再移远',0,5,1],compare);
  for(const [i,id] of ['caseA','caseB'].entries()){
    el(id).onclick=()=>{
      const {x,gain}=Probe.compare(step)[i];
      change({...Probe.preset('right'),x,gain});
      el('x').focus({preventScroll:true});
      el('harbor').scrollIntoView();
    };
  }
  el('reset').onclick=()=>{compare(0);change(Probe.preset('far'),'far');};
  compare(0);
  show();
  async function load(){
    const response=await fetch('levels.csv');
    if(!response.ok) throw Error('missing');
    archive=Probe.readArchive(await response.text());
    el('records').innerHTML='<table><thead><tr><th>阶段</th><th>左 RMS</th><th>右 RMS</th></tr></thead><tbody>'+
      archive.map(r=>`<tr data-id="${r.id}"><th>${Probe.settings[r.id][0]}</th><td>${r.amps[0]}</td><td>${r.amps[1]}</td></tr>`).join('')+'</tbody></table>';
    show();
  }
  load().catch(()=>{el('records').textContent='留档缺失或与模型不符，请通过 HTTP 打开并检查原始 CSV。';});
})();
