// Times are integer milliseconds. Compare products instead of rounded frame times.
const Controls=(()=>{
  const events=[[40,82],[105,114],[233,264],[404,409],[413,419],[627,680],[800,810],[911,962]];
  const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
  function trial(id=2,hz=30,step=20){
    const [t,end]=events[id];
    return {id,hz,step,t,duration:end-t};
  }
  function bounds({id,duration}){
    const low=id?events[id-1][1]+1:1;
    const end=id+1<events.length?events[id+1][0]-1:1000;
    return {low,high:end-duration,end};
  }
  function simulate(p){
    const {id,t,hz,step,duration}=p;
    const {low,high}=bounds(p);
    if(![id,t,hz,step,duration].every(Number.isInteger)||t<low||t>high||duration<1||
      hz<20||hz>144||![10,20,25,40,50].includes(step)) throw Error('invalid trial');
    const pairs=events.map((v,i)=>i===id?[t,t+duration]:v);
    const edges=pairs.flat();
    const queue=[],rows=[];
    let cursor=0,tick=0,held=0;
    for(let frame=1;frame<=hz;frame++){
      const pressed=[],assigned=[],last=held,previous=tick;
      while(cursor<edges.length && edges[cursor]*hz<=frame*1000){
        const ms=edges[cursor++];
        held=cursor%2;
        if(held){ pressed.push(ms); queue.push(ms); }
      }
      while((tick+1)*step*hz<=frame*1000){
        tick++;
        while(queue.length && queue[0]<=tick*step) assigned.push([queue.shift(),tick]);
      }
      rows.push({frame,held,rise:held&&!last?1:0,previous,until:tick,
        copies:pressed.length?tick-previous:0,pressed,assigned,pending:queue.length});
    }
    const arrival=rows.find(r=>r.pressed.includes(t));
    const execution=rows.find(r=>r.assigned.some(pair=>pair[0]===t));
    const target=Math.ceil(t/step);
    const copies=Array.from({length:arrival.copies},(_,i)=>i+arrival.previous+1);
    const recorded=[30,60,120].includes(hz)&&step===20&&t===events[id][0]&&t+duration===events[id][1];
    const totals=['rise','copies','assigned'].map(k=>rows.reduce((n,r)=>n+(k==='assigned'?r.assigned.length:r[k]),0));
    return {p,pairs,rows,arrival,execution,target,copies,totals,recorded};
  }
  const probes={Drift:[9,12,'radial'],Half:[36,48,'radial'],Full:[100,100,'radial'],
    Diagonal:[100,100,'raw'],Clamped:[100,100,'cap']};
  function stick(name){
    const [x,y,mode]=probes[name];
    return {x,y,mode,dead:20};
  }
  function walk({x,y,mode,dead}){
    const r=Math.hypot(x,y)/100;
    const radial=v=>clamp((v-dead/100)/(1-dead/100),0,1);
    const power={raw:r,unit:r?1:0,cap:Math.min(r,1),radial:radial(r),twice:radial(radial(r))}[mode];
    const out=r?[x/100/r*power,y/100/r*power]:[0,0];
    const name=Object.keys(probes).find(id=>{
      const [a,b,m]=probes[id];
      return x===a&&y===b&&m===mode&&(mode!=='radial'||dead===20);
    });
    return {r,power,out,distance:power*4,name};
  }
  return {events,clamp,trial,bounds,simulate,probes,stick,walk};
})();
if(typeof module!=='undefined') module.exports=Controls;
