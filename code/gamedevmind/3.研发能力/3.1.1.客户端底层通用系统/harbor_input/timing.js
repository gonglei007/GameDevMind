(() => {
  const el=id=>document.getElementById(id);
  const {trial,simulate,walk,stick,clamp,bounds}=Controls;
  const {tx,sx,sy,windowStart}=ControlArt;
  const query=new URLSearchParams(location.search);
  const rate=Number(query.get('hz'));
  let p=trial(2),q=stick('Half'),start;
  const frame=Number(query.get('frame'));
  if([30,60,120].includes(rate)&&Number.isInteger(frame)&&frame>0&&frame<=rate){
    const track=simulate(trial(2,rate));
    const row=track.rows[frame-1];
    const hinted=Controls.events[Number(query.get('id'))]?.[0];
    const ms=row.pressed.includes(hinted)?hinted:row.pressed[0]??row.assigned[0]?.[0];
    if(ms) p=trial(Controls.events.findIndex(pair=>pair[0]===ms),rate);
  }
  function buttons(group,items,choose){
    for(const [key,name] of Object.entries(items)){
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
  function range(group,id,name,min,max,onChange){
    const label=document.createElement('label');
    label.htmlFor=id;
    label.innerHTML=name+'<output id="'+id+'Value" for="'+id+'"></output>'+
      '<input type="range" min="'+min+'" max="'+max+'" aria-label="'+name+'" id="'+id+'">';
    el(group).append(label);
    el(id).oninput=()=>onChange(+el(id).value);
  }
  function value(id,n,unit='',scale=1){
    const s=(scale===1?n:(n/scale).toFixed(2))+unit;
    el(id).value=n;
    el(id+'Value').value=s;
    el(id).setAttribute('aria-valuetext',s);
  }
  function update(recenter=true){
    const data=simulate(p),{arrival:r,execution,target,totals,copies,recorded}=data;
    if(recenter) start=windowStart(p.t,1000*execution.frame/p.hz);
    mark('cases',Controls.events[p.id][0]===p.t&&Controls.events[p.id][1]===p.t+p.duration?p.id:null);
    mark('rates',p.hz);
    const {low,high,end}=bounds(p);
    el('t').min=low;
    el('t').max=high;
    el('duration').max=end-p.t;
    value('t',p.t,' ms');
    value('duration',p.duration,' ms');
    value('hz',p.hz,' Hz');
    el('step').value=p.step;
    el('timeArt').innerHTML=ControlArt.timeline(data,start);
    el('pin').style.left=tx(p.t,start)/4.4+'%';
    el('pin').style.top=94/3.15+'%';
    const endMs=target*p.step;
    const text=p.t+' ms 属于 ('+(endMs-p.step)+', '+endMs+']，第 '+target+' 步。'+
      '第 '+r.frame+' 次更新收到 '+r.pressed.length+' 次按下，帧末'+(r.held?'按住':'松开')+'，上升沿 '+r.rise+' 次。'+
      (copies.length?'按帧复制到第 '+copies.join('、')+' 步。':'没有逻辑步可复制。')+
      '按时间排队在第 '+execution.frame+' 次更新消费这次按下。';
    el('result').textContent=text;
    el('timeArt').setAttribute('aria-label',text);
    ['rise','copies','assigned'].forEach((id,j)=>el(id).textContent=totals[j]);
    el('note').textContent=(recorded?'有对应的 Unity 留档。':'自调参数，只有模型推算。')+
      '收到时已推进到第 '+r.until+' 步，截止 '+r.until*p.step+' ms，队中剩 '+r.pending+' 条。';
    const hz=recorded?p.hz:30;
    const f=recorded?r.frame:Math.ceil(Controls.events[p.id][0]*hz/1000);
    el('archive').href='index.html?hz='+hz+'&frame='+f+'&id='+p.id;
    el('archive').textContent=(recorded?'对照同次更新':'另看原按键')+' · '+hz+' Hz 第 '+f+' 次 →';
  }
  function direction(){
    const result=walk(q),{out,r,power,distance,name}=result;
    mark('samples',name);
    mark('modes',q.mode);
    value('x',q.x,'',100);
    value('y',q.y,'',100);
    value('dead',q.dead,'',100);
    el('dead').disabled=!['radial','twice'].includes(q.mode);
    el('stickArt').innerHTML=ControlArt.pad(q,result);
    el('knob').style.left=sx(q.x/100)/4.4+'%';
    el('knob').style.top=sy(q.y/100)/3.56+'%';
    const text='原始长度 '+r.toFixed(3)+'，输出 ('+out.map(n=>n.toFixed(3)).join(', ')+
      ')。按 '+power.toFixed(3)+' 倍速度走 1 秒，位移 '+distance.toFixed(3)+' 米。';
    el('movement').textContent=text;
    el('stickArt').setAttribute('aria-label',text);
    el('match').textContent=name?'Unity 对照项为 '+name+'，可在设备记录中按名称查距离。':'只有模型推算。选上方样本恢复对应的留档条件。';
  }
  function drag(id,move,done){
    const handle=el(id);
    let active;
    handle.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
    handle.onpointerdown=e=>{
      if(!e.isPrimary) return;
      active=e.pointerId;
      handle.setPointerCapture(active);
    };
    handle.onpointermove=e=>{
      if(e.pointerId!==active) return;
      const box=handle.parentNode.getBoundingClientRect();
      move((e.clientX-box.left)*440/box.width,(e.clientY-box.top)*356/box.height);
    };
    handle.onlostpointercapture=()=>{active=null;done();};
  }
  buttons('cases',{0:'40 ms',1:'短按',2:'提前',3:'双击',4:'413 ms',5:'627 ms',6:'压线',7:'911 ms'},key=>{p=trial(+key,p.hz,p.step);update();});
  buttons('rates',{30:'30 Hz',47:'47 Hz',60:'60 Hz',120:'120 Hz'},key=>{p.hz=+key;update();});
  for(const args of [['t','按下时刻',1,999],['duration','按住时长',1,999],['hz','输入更新频率',20,144]]){
    range('times',...args,n=>{p[args[0]]=n;update();});
  }
  el('step').onchange=()=>{p.step=+el('step').value;update();};
  drag('pin',x=>{
    const {low,high}=bounds(p);
    p.t=clamp(Math.round(start+(x-89)/2.3),Math.max(low,start),Math.min(high,start+140));
    update(false);
  },()=>update());
  buttons('samples',{Drift:'漂移',Half:'半推',Full:'满推',Diagonal:'斜走',Clamped:'限幅后'},key=>{q=stick(key);direction();});
  buttons('modes',{raw:'原样',unit:'归一化',cap:'限幅',radial:'死区一次',twice:'死区两次'},key=>{q.mode=key;direction();});
  for(const args of [['x','水平分量',-100,100],['y','竖直分量',-100,100],['dead','内死区',0,80]]){
    range('axes',...args,n=>{q[args[0]]=n;direction();});
  }
  drag('knob',(x,y)=>{
    q.x=clamp(Math.round((x-220)*100/136),-100,100);
    q.y=clamp(Math.round((175-y)*100/136),-100,100);
    direction();
  },direction);
  el('reset').onclick=()=>{p=trial(2);q=stick('Half');update();direction();};
  update();
  direction();
})();
