const $=id=>document.getElementById(id);
const titles={open:'宽闸无遮挡',screen:'宽闸有帆布',narrow:'窄闸无遮挡',both:'窄闸有帆布'};

async function start(){
  const response=await fetch('level.json');
  if(!response.ok)throw Error('map');
  const data=await response.json();
  let state=Tide.query(data,new URLSearchParams(location.search))||{...Tide.defaults};
  let viaGate=true, verified=false;
  const pressed=(id,flag)=>$(id).setAttribute('aria-pressed',String(flag));
  function diagram(id,html,label){
    $(id).innerHTML=html;
    $(id).setAttribute('aria-label',label);
  }
  function update(){
    const d=Tide.replay(data,state);
    const {step,trail,here,firstLost,budget,profile,pass}=d;
    pressed('main',state.track==='main');
    pressed('south',state.track==='south');
    pressed('wide',pass);
    pressed('narrow',!pass);
    $('curtain').checked=profile.curtain;
    $('step').max=trail.length-1;
    $('step').value=step;
    $('progress').textContent=step+' / '+(trail.length-1)+' 步';
    $('prev').disabled=!step;
    $('next').disabled=step===trail.length-1;
    $('budget').value=budget;
    $('limit').textContent=budget+' 步';
    const margin=here.margin;
    const verdict=margin<0?'差 '+(-margin)+' 步':margin===0?'刚好够':'多 '+margin+' 步';
    const status=`已走 ${step} 步，还需 ${here.toLamp} + ${d.back} 步，${verdict}。`;
    diagram('map',TideArt.plan(d),`空船在第 ${Math.floor(here.p/d.width)+1} 行第 ${here.p%d.width+1} 列。`+status);
    $('result').classList.toggle('low',margin<0);
    $('result').textContent=status+(firstLost===0?'从起点就无法完成。':
      firstLost<0?'这条航迹走到港口仍能补取。':
      `第 ${firstLost} 步首次来不及，最晚在第 ${firstLost-1} 步后提醒。`);
    $('tip').textContent=`从起点最少 ${d.min} 步。从当前格有 ${d.options.length} 条最短取灯路线。`+
      (budget<d.min ? `开局差 ${d.min-budget} 步。` : margin<0 ? '开局可解，这艘船已经来不及了。' : '');
    const resume=$('resume');
    if(budget<d.min)resume.removeAttribute('href');
    else resume.href='index.html?'+Tide.encode(state);
    resume.setAttribute('aria-disabled',String(budget<d.min));

    if(!pass)viaGate=false;
    $('fork').disabled=!pass;
    pressed('fork',viaGate);
    pressed('east',!viaGate);
    const index=d.returns.findIndex(path=>(d.cells[path[1]]==='X')===viaGate);
    const path=d.returns[index];
    const arrows={[-d.width]:'↑',[d.width]:'↓',1:'→','-1':'←'};
    const moves=path.slice(1).map((p,i)=>arrows[p-path[i]]).join(' ');
    diagram('returnMap',TideArt.plan(d,index),'从灯位回港 '+moves);
    $('ways').textContent=`本局从起点有 ${d.routes} 条最短解。取灯后有 ${d.returns.length} 条最短返程，均为 ${d.back} 步。`;
    $('instructions').textContent=(viaGate?'从闸口向南':'向东沿北岸')+'　'+moves;
    for(const id of Object.keys(titles))pressed('preset-'+id,id===profile.id);
    const reading=`${pass?'能过闸':'不能过闸'}，${profile.curtain?'看不见灯':'看得见灯'}，开局最少 ${d.min} 步。`;
    diagram('section',TideArt.section(d),titles[profile.id]+'。'+reading);
    $('reading').classList.toggle('low',!verified);
    $('reading').textContent=(verified?'Unity 留档 '+profile.id+' · ':'留档不可用或与模型不符，仅作推演。')+reading;
  }

  function setProfile(wide,curtain){
    state.profile=data.profiles.find(p=>(p.gap>2*data.radius)===wide && p.curtain===curtain).id;
    update();
  }
  for(const [id,title] of Object.entries(titles)){
    const button=document.createElement('button');
    button.id='preset-'+id;
    button.textContent=title;
    button.onclick=()=>{state.profile=id;update();};
    $('presets').append(button);
  }
  for(const id of Object.keys(Tide.tracks))$(id).onclick=()=>{
    state.track=id;state.step=Tide.tracks[id].length-3;update();
  };
  $('step').oninput=()=>{state.step=$('step').valueAsNumber;update();};
  $('prev').onclick=()=>{state.step--;update();};
  $('next').onclick=()=>{state.step++;update();};
  $('budget').oninput=()=>{state.budget=$('budget').valueAsNumber;update();};
  $('wide').onclick=()=>setProfile(true,$('curtain').checked);
  $('narrow').onclick=()=>setProfile(false,$('curtain').checked);
  $('curtain').onchange=()=>setProfile(Tide.build(data,state.profile).pass,$('curtain').checked);
  $('fork').onclick=()=>{viaGate=true;update();};
  $('east').onclick=()=>{viaGate=false;update();};
  $('reset').onclick=()=>{state={...Tide.defaults};viaGate=true;update();};
  update();
  $('lab').hidden=false;
  $('loading').hidden=true;
  try{
    const csv=await fetch('results.csv');
    if(csv.ok)verified=Tide.verify(data,await csv.text());
  }catch{verified=false;}
  update();
}
start().catch(()=>{$('loading').textContent='无法载入航道。请通过 HTTP 打开并检查 level.json。';});
