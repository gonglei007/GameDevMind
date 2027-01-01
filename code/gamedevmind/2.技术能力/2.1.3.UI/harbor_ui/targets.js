(() => {
  const el=id=>document.getElementById(id);
  const {layout,defaults,route,stages,probe}=Targets;
  const {plan,layers,names,num}=TargetArt;
  const fuel=Number(new URLSearchParams(location.search).get('fuel'));
  let p={...defaults,fuel:[2,3,4].includes(fuel)?fuel:3};
  let stage='fading',q={...stages[stage]},archive=false;
  function buttons(group,entries,choose){
    for(const [key,name] of entries){
      const button=document.createElement('button');
      button.id=group+'-'+key;
      button.dataset.key=key;
      button.textContent=name;
      button.onclick=()=>choose(key);
      el(group).append(button);
    }
  }
  function mark(group,key){
    for(const b of el(group).children)b.setAttribute('aria-pressed',b.dataset.key===String(key));
  }
  const sliders=[['width','视口宽度',300,460],['font','根字号',14,24],
    ['left','左侧安全边距',0,48],['right','右侧安全边距',0,48]];
  function range(group,id,title,min,max,change){
    const label=document.createElement('label');
    label.htmlFor=id;
    label.innerHTML=title+'<output id="'+id+'Value" for="'+id+'"></output>'+
      '<input type="range" min="'+min+'" max="'+max+'" aria-label="'+title+'" id="'+id+'">';
    el(group).append(label);
    el(id).oninput=()=>change(+el(id).value);
  }
  function value(id,n,unit){
    el(id).value=n;
    el(id+'Value').value=n+unit;
    el(id).setAttribute('aria-valuetext',n+unit);
  }
  function show(){
    mark('widths',p.width);
    mark('policies',p.fixed?'fixed':'auto');
    mark('fuels',p.fuel);
    for(const [key] of sliders)value(key,p[key],' px');
    const d=layout(p),r=route(p.fuel);
    el('plan').innerHTML=plan(p);
    el('handle').style.left=(20+p.width)/5+'%';
    const result='并排起点 '+num(d.threshold)+' px。'+(d.pair?'并排':'换行')+
      '后每枚 '+num(d.size)+' px，'+(d.short?'比预留少 '+num(d.short)+' px。':'满足 '+d.minimum+' px 预留。');
    el('calc').textContent=result;
    el('math').innerText='可用　'+p.width+' − '+d.left+' − '+d.right+' − '+2*d.edge+' = '+d.available+' px\n'+
      '并排　2 × '+d.minimum+' + '+d.gap+' = '+d.need+' px\n'+
      (d.available>=d.need?'还剩 ':'还差 ')+num(Math.abs(d.available-d.need))+' px';
    el('plan').setAttribute('aria-label','视口 '+p.width+' px，内宽 '+d.available+' px。'+result);
    el('decision').textContent=r.decision+'。'+(r.remaining<0?'还差 1 格油。':
      '点灯后余 '+r.remaining+' 格，返港至少要 1 格。');
    el('voyage').href='index.html?fuel='+p.fuel;
    el('voyage').textContent='带 '+p.fuel+' 格油去实际选路页 →';
  }
  buttons('widths',[320,365,366,390].map(w=>[w,w+' px']),w=>{p.width=w;show();});
  buttons('policies',[['fixed','强制并排'],['auto','自动换行']],id=>{p.fixed=id==='fixed';show();});
  buttons('fuels',[2,3,4].map(n=>[n,'余 '+n+' 格']),n=>{p.fuel=n;show();});
  for(const args of sliders)range('controls',...args,n=>{p[args[0]]=n;show();});
  const handle=el('handle');
  let drag;
  handle.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
  handle.onpointerdown=e=>{
    if(!e.isPrimary) return;
    drag={id:e.pointerId,x:e.clientX,width:p.width};
    handle.setPointerCapture(e.pointerId);
  };
  handle.onpointermove=e=>{
    if(drag?.id!==e.pointerId)return;
    const delta=(e.clientX-drag.x)*500/el('plan').getBoundingClientRect().width;
    p.width=Math.min(460,Math.max(300,Math.round(drag.width+delta)));
    show();
  };
  handle.onlostpointercapture=()=>{drag=null;};

  const toggles={block:'上层拦截射线',cancel:'允许取消',launch:'允许出发'};
  function inspect(){
    const r=probe(q);
    const same=Object.keys(q).every(k=>q[k]===stages[stage][k]);
    mark('stages',stage);
    value('alpha',q.alpha,'%');
    el('alpha').disabled=!q.active;
    for(const key of Object.keys(toggles)){
      el(key).checked=q[key];
      el(key).disabled=!q.active&&key!=='launch';
    }
    el('stack').innerHTML=layers(q);
    const text='命中「'+names[r.hit]+'」，焦点在「'+names[r.focus]+'」。'+
      (r.action?'执行一次「'+names[r.action]+'」。':'本次没有回调。');
    el('stack').setAttribute('aria-label',text);
    el('answer').textContent=text+(same&&archive?'对应留档 '+stage+'。':'当前仅为模型推演。');
    for(const row of el('records').querySelectorAll('tbody tr')){
      row.classList.toggle('selected',same&&row.dataset.id===stage);
    }
  }
  function select(id){
    stage=id;
    q={...stages[id]};
    inspect();
  }
  buttons('stages',Object.entries(stages).map(([key,s])=>[key,s.name]),select);
  range('switches','alpha','上层不透明度',0,100,n=>{q.alpha=n;inspect();});
  for(const [id,title] of Object.entries(toggles)){
    const label=document.createElement('label');
    label.innerHTML=title+'<input type="checkbox" id="'+id+'">';
    el('switches').append(label);
    el(id).onchange=()=>{q[id]=el(id).checked;inspect();};
  }
  el('reset').onclick=()=>{p={...defaults};show();select('fading');};
  show();
  inspect();
  async function read(){
    const response=await fetch('hits.csv');
    if(!response.ok)throw Error('hits.csv');
    const [header,...rows]=(await response.text()).trim().split(/\r?\n/);
    const expected=Targets.sequence();
    if(header!=='stage,hit,focus,launches,cancels'||rows.length!==expected.length||
      rows.some((line,i)=>line!==expected[i]))throw Error('unexpected probe');
    el('records').innerHTML='<table><thead><tr><th>阶段</th><th>命中</th><th>焦点</th><th>出发 / 取消</th></tr></thead><tbody>'+
      rows.map(line=>{
        const [id,hit,focus,a,b]=line.split(',');
        return '<tr data-id="'+id+'"><th>'+stages[id].name+'</th><td>'+names[hit]+'</td><td>'+names[focus]+'</td><td>'+a+' / '+b+'</td></tr>';
      }).join('')+'</tbody></table>';
    archive=true;
    inspect();
  }
  read().catch(()=>{el('records').textContent='留档缺失或与模型不符。请通过 HTTP 打开并核对 hits.csv。';});
})();
