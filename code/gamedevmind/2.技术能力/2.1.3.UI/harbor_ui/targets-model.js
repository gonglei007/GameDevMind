// Narrow .voyage branch of harbor.css. All horizontal distances are CSS px.
const Targets=(()=>{
  const defaults={width:390,font:16,left:0,right:0,fuel:3,fixed:false};
  function layout(p){
    const left=Math.max(p.font,p.left), right=Math.max(p.font,p.right);
    const edge=1+p.font;
    const available=p.width-left-right-2*edge;
    const minimum=9*p.font, gap=.75*p.font;
    const need=2*minimum+gap;
    const pair=p.fixed||available>=need;
    const size=pair?(available-gap)/2:available;
    const start=left+edge;
    return {left,right,edge,start,available,minimum,gap,need,pair,size,
      positions:[start,pair?start+size+gap:start],
      threshold:left+right+2*edge+need,short:Math.max(0,minimum-size)};
  }
  function route(fuel){
    const remaining=fuel-3;
    return {remaining,decision:remaining<0?'禁用点灯':remaining<1?'先问是否接受搁浅':'直接提交'};
  }

  // Show() explicitly sets focus. Probe() sends one click to hits[0] only.
  const stages={
    base:{name:'初始',active:false,alpha:100,block:true,cancel:true,launch:true,focus:'Launch'},
    open:{name:'开窗',active:true,alpha:100,block:true,cancel:true,launch:false,focus:'Cancel'},
    fading:{name:'透明',active:true,alpha:0,block:true,cancel:false,launch:false,focus:'Cancel'},
    returned:{name:'关窗后',active:false,alpha:0,block:true,cancel:false,launch:true,focus:'Launch'}
  };
  function probe(p){
    const hit=p.active&&p.block?'Cancel':'Launch';
    const enabled=hit==='Cancel'?p.cancel:p.launch;
    return {hit,focus:p.focus,action:enabled?hit:null};
  }
  function sequence(){
    let launches=0,cancels=0;
    return Object.entries(stages).map(([id,p])=>{
      const {hit,focus,action}=probe(p);
      if(action==='Launch') launches++;
      if(action==='Cancel') cancels++;
      return [id,hit,focus,launches,cancels].join(',');
    });
  }
  return {defaults,layout,route,stages,probe,sequence};
})();
if(typeof module!=='undefined') module.exports=Targets;
